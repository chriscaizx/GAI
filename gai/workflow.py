"""gai.workflow — synchronous run controller, sqlite persistence, agent orchestration."""
from __future__ import annotations
import json, os, sqlite3, threading, time, hashlib, re
from typing import Any
from pathlib import Path

from gai.data import snapshot
from gai.engine import solve
from gai.publishing import publish

DB = "runtime/runs.sqlite"
PROMPT_DIR = Path("prompts")
ROLES = ("market", "strategy", "risk", "report")
Z_KEYS = ("p", "meta", "result", "peers", "benchmark", "unrestricted",
          "corr", "frontier", "maxReturn", "warnings", "scenarios", "recent")

_lock = threading.RLock()
_known_good_z: dict[str, str] = {}  # run id -> z hash
_TIMEOUT = 600
_MAX_ATTEMPTS_STAGE = 2
_MAX_ATTEMPTS_TOTAL = 12

# Private fields that must never be sent to the model / local agent.
_PRIVATE_P_KEYS = ("capital",)
_PRIVATE_RESULT_KEYS = ("amounts", "nav", "draw", "drawdown_amount", "capital")
_PRIVATE_PATTERNS = re.compile(r"(capital|amount|nav|drawdown|\bdraw\b)", re.I)


# ---------- db ----------
def _conn() -> sqlite3.Connection:
    os.makedirs("runtime", exist_ok=True)
    c = sqlite3.connect(DB, timeout=30, isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("""CREATE TABLE IF NOT EXISTS runs(
        id TEXT PRIMARY KEY, status TEXT, z TEXT, events TEXT,
        reports TEXT, error TEXT, zhash TEXT, created REAL, updated REAL)""")
    c.execute("CREATE INDEX IF NOT EXISTS ri ON runs(created)")
    return c


def _load(c: sqlite3.Connection, rid: str) -> dict[str, Any] | None:
    row = c.execute("SELECT id,status,z,events,reports,error,zhash,created FROM runs WHERE id=?", (rid,)).fetchone()
    if not row:
        return None
    return {
        "id": row[0], "status": row[1], "z": json.loads(row[2]),
        "events": json.loads(row[3]), "reports": json.loads(row[4]),
        "error": row[5], "_zhash": row[6], "_created": row[7],
    }


def _save(c: sqlite3.Connection, run: dict[str, Any], audit_marker: str | None = None) -> None:
    if audit_marker:
        run["events"].append(audit_marker)
    c.execute("""UPDATE runs SET status=?,z=?,events=?,reports=?,error=?,zhash=?,updated=?
                 WHERE id=?""",
              (run["status"], json.dumps(run["z"]), json.dumps(run["events"]),
               json.dumps(run["reports"]), run["error"],
               run.get("_zhash") or _hash_z(run["z"]), time.time(), run["id"]))


def _hash_z(z: dict) -> str:
    return hashlib.sha256(json.dumps(z, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _public(run: dict[str, Any]) -> dict[str, Any]:
    return {"id": run["id"], "status": run["status"], "events": run["events"],
            "reports": {k:publish(k,v,run["z"]) for k,v in run["reports"].items()}, "z": run["z"], "error": run["error"]}


# ---------- create / get / list ----------
def create(z: dict) -> dict[str, Any]:
    """Persist an ALREADY computed z. Never recalcs."""
    missing = [k for k in Z_KEYS if k not in z]
    if missing:
        raise ValueError(f"z missing keys: {missing}")
    rid = _new_id()
    zhash = _hash_z(z)
    _known_good_z[rid] = zhash
    _math_checks(z)
    run = {"id": rid, "status": "RUNNING", "z": z, "events": [f"created {rid}", "snapshot "+z["meta"]["hash"], "weights, bounds and amounts checked", "DeepSeek synthetic study" if z["p"].get("ai") and z["meta"]["mode"]=="demo" else "deterministic local templates"],
           "reports": {}, "error": None, "_zhash": zhash, "_created": time.time()}
    with _lock, _conn() as c:
        c.execute("""INSERT INTO runs(id,status,z,events,reports,error,zhash,created,updated)
                     VALUES(?,?,?,?,?,?,?,?,?)""",
                  (rid, run["status"], json.dumps(z), json.dumps(run["events"]),
                   "{}", None, zhash, run["_created"], time.time()))
    return _public(run)


def get(rid: str) -> dict[str, Any]:
    with _lock, _conn() as c:
        run = _load(c, rid)
    if not run:
        raise KeyError(rid)
    _verify(run)
    return _public(run)


def listing() -> list[dict[str, Any]]:
    with _lock, _conn() as c:
        rows = c.execute("SELECT id,status,z,created FROM runs ORDER BY created DESC").fetchall()
    out = []
    for rid, status, zs, created in rows:
        z = json.loads(zs)
        p = z.get("p", {})
        out.append({"id": rid, "status": status, "country": p.get("country"),
                    "risk": p.get("risk"), "created": created})
    return out


def _new_id() -> str:
    return "run_" + hashlib.sha1(f"{time.time_ns()}".encode()).hexdigest()[:12]


def _verify(run: dict) -> None:
    h = _hash_z(run["z"])
    prev = _known_good_z.get(run["id"]) or run.get("_zhash")
    if prev and h != prev:
        raise RuntimeError(f"z integrity failed for {run['id']}")


# ---------- agents ----------
def _prompt(role: str) -> str:
    p = PROMPT_DIR / f"{role}.txt"
    return p.read_text(encoding="utf-8") if p.exists() else f"You are the {role} agent. Facts only, no digits."


def _scrub_private(obj: Any) -> Any:
    """Recursively drop private keys (capital, amounts, nav, draw, etc.)."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(k, str) and _PRIVATE_PATTERNS.search(k):
                continue
            out[k] = _scrub_private(v)
        return out
    if isinstance(obj, list):
        return [_scrub_private(v) for v in obj]
    return obj


def _scoped_facts(z: dict, role: str, prior: dict[str, str]) -> dict[str, Any]:
    """Build per-role facts tree. Never includes capital/amounts/nav/draw.

    Marketplace text is only handed to the strategy agent (as market context);
    other roles get structured market fields but never the raw market text.
    """
    p, meta, res = z["p"], z["meta"], z["result"]
    base = {"country": p["country"], "risk": p["risk"], "target": p["target"],
            "ids": meta["ids"], "names": meta["names"], "currency": meta["currency"],
            "asof": meta["asof"], "source": meta["source"]}

    # Strategy-relevant result fields (never amounts/nav/draw).
    res_safe = {k: v for k, v in res.items() if k not in _PRIVATE_RESULT_KEYS}

    if role == "market":
        base.update({"recent": z["recent"], "scenarios": z["scenarios"], "corr": z["corr"]})
    elif role == "strategy":
        base.update({"result": res_safe, "peers": z["peers"], "benchmark": z["benchmark"],
                     "unrestricted": z["unrestricted"], "frontier": z["frontier"]})
        # Hand market text to strategy explicitly.
        if prior.get("market"):
            base["market_text"] = prior["market"]
    elif role == "risk":
        base["policy_verdict"]=next(v for v in ("BLOCK","CAUTION","CLEAR") if _risk_verdict_consistent(v,res))
        # INDEPENDENT: no prior handoff, only raw facts. No capital/amounts.
        base.update({"result": {"weights": res["weights"], "rc": res["rc"],
                                "hhi": res["hhi"], "dr": res["dr"], "dd": res["dd"],
                                "vol": res["vol"]}, "scenarios": z["scenarios"]})
    elif role == "report":
        # Report sees handoffs (strategy + risk text) but not raw private numbers.
        base.update({"result": res_safe, "peers": z["peers"],
                     "handoffs": dict(prior), "warnings": z["warnings"]})

    base.pop("target",None)
    if role=="report":
        base["return_goal_check"]="above estimated maximum" if p["target"]>z["maxReturn"] else ("above portfolio estimate" if p["target"]>res["ret"] else "at or below estimate")
    if 'strategic' in z:
        from gai.research import focus
        base=focus(base,role,z)
        if role=='strategy':
            for key in ('peers','unrestricted','frontier'):base.pop(key,None)
    return _scrub_private(base)


def _ask_agent(role: str, facts: dict[str, Any], z: dict) -> dict[str, Any]:
    if z["p"].get("ai") and z["meta"].get("mode") == "demo":
        try:
            from gai.ark import ask
            prompt = _prompt(role) + "\nFACTS:\n" + json.dumps(facts, sort_keys=True)
            raw = ask(prompt+"\nThere is NO drawdown tolerance. Avoid claims about any tolerance or investor suitability. Never quote field names in prose. Only the report may discuss the return goal, per return_goal_check. Use plain language.")
        except Exception as e:
            # Transport failed — surface as transport, not schema.
            raise _Transport(f"{role} transport: {e}")
        try:
            data = json.loads(raw) if isinstance(raw, str) else raw
        except Exception as e:
            # We got the response but it wasn't JSON — that's a schema error.
            raise _SchemaError(f"{role} schema: non-JSON response: {e}")
        return _validate_agent(role, data)
    return _local_agent(role, facts, z)


class _Transport(Exception):
    """A transport failure (network, provider 5xx). Pause and retry later."""


class _SchemaError(Exception):
    """A schema/validation failure. Retry locally, do not pause as transport."""


def _validate_agent(role: str, data: dict) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise _SchemaError(f"{role} bad schema: not object")
    if "text" not in data:
        raise _SchemaError(f"{role} bad schema: missing text")
    text=data["text"]
    if not isinstance(text,str) or not 10<=len(text.strip())<=1200:
        raise _SchemaError("invalid text")
    if set(data)-({"text","evidence","verdict"} if role=="risk" else {"text","evidence"}):
        raise _SchemaError("unknown fields")
    ev = data.get("evidence")
    if ev is None:
        raise _SchemaError(f"{role} bad schema: missing evidence")
    if not isinstance(ev, list) or not 1<=len(ev)<=8 or not all(isinstance(k,str) for k in ev):
        raise _SchemaError(f"{role} evidence must be list")
    if re.search(r"\d", text):
        raise _SchemaError(f"{role} text contains digits")
    if re.search(r"tolerance|loss limit|drawdown (?:cap|limit|target)|target drawdown|certain profit|assured|will (?:earn|gain|return)",text,re.I):
        raise _SchemaError("unsupported tolerance or assurance")
    for bad in ("guarantee", "promise", "guaranteed", "risk-free", "certain return"):
        if bad in text.lower():
            raise _SchemaError(f"{role} promise word {bad}")
    out: dict[str, Any] = {"text": text.strip(),
                           "evidence": [str(x) for x in ev][:8]}
    if role == "risk":
        v = data.get("verdict")
        if v not in ("CLEAR", "CAUTION", "BLOCK"):
            raise _SchemaError("risk verdict schema")
        out["verdict"] = v
    return out


def _local_agent(role: str, facts: dict[str, Any], z: dict) -> dict[str, Any]:
    p, res = z["p"], z["result"]
    if role == "market":
        names = facts["names"]
        recent = facts["recent"]
        top = sorted(zip(names, recent), key=lambda t: t[1])[:3]
        txt = (f"[Local analysis] Market environment for {p['country']} in {facts['asof']}. "
               f"Source {facts['source']}. Laggards last month: "
               + ", ".join(n for n, _ in top) + ". Scenario shocks are illustrative only.")
        ev = ["asof", "source", "recent"]
    elif role == "strategy":
        w = res["weights"]
        top = sorted(zip(facts["names"], w), key=lambda t: -t[1])[:4]
        txt = (f"[Local analysis] Strategy for a {p['risk']} investor targeting {p['target']:.1%}. "
               f"Largest allocations: " + ", ".join(f"{n}" for n, _ in top)
               + ". Compare against the benchmark and unrestricted peers shown in the peer table.")
        ev = ["result.weights", "result.ret", "top_deviations_pp" if "top_deviations_pp" in facts else "peers", "benchmark"]
    elif role == "risk":
        rc = res["rc"]; names = facts["names"]
        top = sorted(zip(names, rc), key=lambda t: -t[1])[:3]
        dd = res["dd"]; vol = res["vol"]
        verdict = "CLEAR"
        if dd < -0.25 or vol > 0.18:
            verdict = "CAUTION"
        if dd < -0.40:
            verdict = "BLOCK"
        txt = (f"[Local analysis] Independent risk view. Verdict {verdict}. "
               f"Monthly drawdowns may miss intramonth losses. "
               f"Concentration drivers: " + ", ".join(n for n, _ in top) + ".")
        ev = ["result.dd", "result.vol", "result.rc", "result.hhi"]
        return {"text": txt, "evidence": ev, "verdict": verdict}
    else:  # report
        w = res["weights"]; names = facts["names"]
        top = sorted(zip(names, w), key=lambda t: -t[1])[:5]
        txt = (f"[Local analysis] Portfolio summary for {p['country']} ({p['risk']}). "
               f"Annualized return estimate and volatility are in the metrics table. "
               f"Top holdings: " + ", ".join(n for n, _ in top)
               + ". Risk context and strategy handoff are summarized above.")
        ev = ["result.ret", "result.vol", "result.weights", "handoffs"]
    return {"text": txt, "evidence": ev}


def _evidence_ok(role: str, ev: list[str], facts: dict) -> bool:
    """Evidence keys must reference the top-level fields available to THIS role."""
    allowed = set(facts.keys())
    if not ev:
        return False
    for e in ev:
        if not isinstance(e, str) or not e:
            return False
        if " " in e or e.startswith("."):
            return False
        value=facts
        for part in e.split("."):
            if not isinstance(value,dict) or part not in value:return False
            value=value[part]
    return True


def _math_checks(z: dict) -> None:
    res = z["result"]
    w = res["weights"]
    from gai.optimizer import _bounds_zero_non_classes, _class_sleeves
    policy=_class_sleeves(z["p"])
    if any(a>b+1e-8 for a,(_,b) in zip(w,_bounds_zero_non_classes(z["p"]))) or sum(w[:7])+w[12]>policy["eq_reit_cap"]+1e-8 or res["vol"]>policy["eq_sigma"]+1e-8:
        raise ValueError("policy breach")
    if abs(sum(w) - 1.0) > 1e-8:
        raise ValueError(f"weights sum {sum(w)}")
    if len(w) != len(z["meta"]["ids"]):
        raise ValueError("weights length")
    if any(x < -1e-9 for x in w):
        raise ValueError("negative weight")
    amt = res["amounts"]
    cap = z["p"]["capital"]
    if abs(sum(amt) - cap) > 1e-3:
        raise ValueError("amounts do not sum to capital")
    if res["dd"] > 0:
        raise ValueError("dd must be <=0")
    if not (0.0 <= res["hhi"] <= 1.0 + 1e-9):
        raise ValueError("hhi range")


# ---------- execute ----------
def execute(rid: str, fail_at: str | None = None) -> None:
    """Synchronous orchestrator, called via BackgroundTask."""
    t0 = time.time()
    with _lock:
        with _conn() as c:
            run = _load(c, rid)
            if not run:
                raise KeyError(rid)
            if run["status"] not in ("RUNNING",):
                return
            run["events"].append("execute start")
            _save(c, run)

    try:
        _verify(run)
        z = run["z"]
        _math_checks(z)

        # Resume-safe: reuse prior reports, don't recompute completed roles.
        reports = run["reports"]
        prior: dict[str, str] = {}
        for r in ROLES:
            if r in reports and "text" in reports[r]:
                prior[r] = reports[r]["text"]

        attempts = sum(x.startswith("attempt ") for x in run["events"])
        total_reused = 0
        for role in ROLES:
            if role in reports and "text" in reports[role]:
                total_reused += 1
                run["events"].append(f"skip saved role {role}")
                continue

            if time.time() - run["_created"] > _TIMEOUT:
                _finish(rid, "EXHAUSTED",run)
                return
            if fail_at == role:
                _pause(rid, f"fail_at={role}", run=run)
                return

            stage_attempts = sum(x.startswith("attempt "+role+" ") for x in run["events"])
            ok = False
            while True:
                if attempts >= _MAX_ATTEMPTS_TOTAL:
                    _finish(rid,"EXHAUSTED",run)
                    return
                if stage_attempts >= _MAX_ATTEMPTS_STAGE:
                    _block(rid, f"{role} schema retries exhausted", run=run)
                    return
                if time.time() - run["_created"] > _TIMEOUT:
                    _finish(rid, "EXHAUSTED",run)
                    return

                attempts += 1
                stage_attempts += 1

                # Persist attempt marker BEFORE the call (so a crash is auditable).
                _checkpoint(run, f"attempt {role} #{stage_attempts}")

                try:
                    facts = _scoped_facts(z, role, prior)
                    out = _ask_agent(role, facts, z)
                    if z["p"].get("ai") and z["meta"]["mode"]=="demo":
                        from gai.ark import receipt
                        if receipt.get():run["events"].append(role+" • "+receipt.get())
                    if not _evidence_ok(role, out["evidence"], facts):
                        raise _SchemaError(f"{role} evidence keys invalid")
                    if role == "risk":
                        v = out.get("verdict")
                        if v not in ("CLEAR", "CAUTION", "BLOCK"):
                            raise _SchemaError("risk verdict schema")
                        # Verify risk verdict locally against metrics too.
                        if not _risk_verdict_consistent(v, z["result"]):
                            raise _SchemaError("risk verdict inconsistent with metrics")
                        if v == "BLOCK":
                            run["reports"][role] = {
                                "text": out["text"],
                                "evidence": out["evidence"],
                                "verdict": v,
                            }
                            _block(rid, "risk BLOCK", run=run)
                            return
                        run["reports"][role] = {
                            "text": out["text"],
                            "evidence": out["evidence"],
                            "verdict": v,
                        }
                    else:
                        run["reports"][role] = {
                            "text": out["text"],
                            "evidence": out["evidence"],
                        }
                    prior[role] = out["text"]
                    ok = True
                    break
                except _Transport as e:
                    _checkpoint(run, f"transport {role}: {e}")
                    _pause(rid, str(e), run=run)
                    return
                except _SchemaError as e:
                    _checkpoint(run, f"schema retry {role}: {e}")
                    continue
                except Exception as e:
                    _checkpoint(run, f"retry {role}: {e}")
                    continue

            if ok:
                _checkpoint(run, f"role {role} ok")

        if total_reused >= len(ROLES):
            _checkpoint(run, "all roles already saved")
        _finish(rid, "COMPLETED", run)
    except _Transport as e:
        _pause(rid, f"transport: {e}")
    except Exception as e:
        _pause(rid, f"error: {e}")


def _risk_verdict_consistent(verdict: str, res: dict) -> bool:
    """Local check: verdict must match numeric bounds the local agent uses."""
    dd = res.get("dd", 0)
    vol = res.get("vol", 0)
    if verdict == "BLOCK":
        return dd < -0.40
    if verdict == "CAUTION":
        return dd >= -0.40 and (dd < -0.25 or vol > 0.18)
    # CLEAR
    return dd >= -0.25 and vol <= 0.18


def _checkpoint(run: dict, marker: str) -> None:
    with _lock, _conn() as c:
        run["events"].append(marker)
        _save(c, run)


def _pause(rid: str, reason: str, run: dict | None = None) -> None:
    with _lock, _conn() as c:
        r = run or _load(c, rid)
        if not r: return
        r["status"] = "PAUSED"
        r["error"] = reason
        r["events"].append(f"paused: {reason}")
        _save(c, r)


def _block(rid: str, reason: str, run: dict | None = None) -> None:
    with _lock, _conn() as c:
        r = run or _load(c, rid)
        if not r: return
        r["status"] = "BLOCKED"
        r["error"] = reason
        r["events"].append(f"blocked: {reason}")
        _save(c, r)


def _finish(rid: str, status: str, run: dict | None = None) -> None:
    with _lock, _conn() as c:
        r = run or _load(c, rid)
        if not r: return
        r["status"] = status
        r["events"].append(f"{status.lower()}")
        _save(c, r)


# ---------- resume / recover ----------
def resume(rid: str) -> dict[str, Any]:
    """ONLY sets RUNNING and returns Run. Caller schedules execute."""
    with _lock, _conn() as c:
        run = _load(c, rid)
        if not run:
            raise KeyError(rid)
        if run["status"]!="PAUSED":
            raise ValueError("Only paused runs can resume")
        _verify(run)
        run["status"] = "RUNNING"
        run["error"] = None
        run["events"].append("resume")
        _save(c, run)
        return _public(run)


def recover() -> None:
    """Called once by api on startup. Marks RUNNING -> PAUSED without recalc."""
    with _lock, _conn() as c:
        rows = c.execute("SELECT id FROM runs WHERE status='RUNNING'").fetchall()
        for (rid,) in rows:
            run = _load(c, rid)
            if not run: continue
            run["status"] = "PAUSED"
            run["error"] = run["error"] or "recovered"
            run["events"].append("recovered from RUNNING")
            _save(c, run)
