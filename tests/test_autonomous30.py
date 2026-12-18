from datetime import date

import pytest

from gai.desk.autonomous30 import validate_proposal
from gai.desk.public_search30 import rank_releases


def test_search_prefers_matching_recent_publisher_releases():
    def record(title, released):
        return dict(title=title, summary="Policy research", publisher="Fed",
                    url="https://www.federalreserve.gov/" + released, date=released)

    rows = [record("Gold prices", "2026-12-15"),
            record("China GDP estimates", "2026-12-10"),
            record("China GDP future release", "2026-12-20"),
            record("China GDP prior year", "2025-12-10")]
    matches = rank_releases(rows, "China GDP", date(2026, 12, 17))
    assert [row["title"] for row in matches] == ["China GDP estimates"]


def test_model_proposal_invalid_weights_are_rejected():
    assert validate_proposal({"weights": {"Cash": 1.0}, "rationale": "Preserve liquidity.", "scenarioAssumptions": "Cash returns vary."}, ["Cash"])["weights"] == {"Cash": 1}
    for weights in ({"Cash": .8}, {"Cash": float("nan")}, {"Equity": 1}, {"Cash": True}):
        with pytest.raises(ValueError):
            validate_proposal({"weights": weights, "rationale": "Preserve liquidity.", "scenarioAssumptions": "Cash returns vary."}, ["Cash"])


def test_policy_projection_keeps_sleeve_limits_and_cash_floor():
    from gai.daily import daily
    from gai.desk.finance import construct

    profile = dict(country="CN", capital=100000, target=.04, horizon=5,
                   estimator="shrink", method="strategic", risk="Conservative",
                   classes=["Equity", "Government", "Gold", "Commodities", "Cash"],
                   exclude=["US"], mode="demo", reserve=.15, liquidity=.05, loss=None)
    snapshot, _ = daily.case("CN", "demo")
    research = {"macro": {"cycle":"balanced"}}
    proposal = dict(Equity=.85, Government=.06, Gold=.04, Commodities=.03, Cash=.02)
    result = construct(profile, snapshot, research, proposal=proposal)
    rows = {r["id"]:r for r in result["rows"]}
    assert rows["CASH"]["weight"] >= .15 - 1e-8
    assert rows["US"]["weight"] <= 1e-8 and rows["IG"]["weight"] <= 1e-8
    assert sum(r["weight"] for r in rows.values()) == pytest.approx(1)
    assert sum(r["implementationAmount"] for r in rows.values()) == pytest.approx(100000)
    assert all(result["checks"].values())


@pytest.mark.parametrize("numbers_valid", [True, False])
def test_legacy_risk_verdict_is_replaced_but_financial_failures_block(numbers_valid, monkeypatch):
    from gai.desk import autonomous30

    def check_portfolio(*_):
        if not numbers_valid:
            raise ValueError("Financial checks failed")

    monkeypatch.setattr(autonomous30, "require_portfolio", check_portfolio)
    saved = ["plan", "macro", "assets", "strategist", "portfolio"]
    run = {"artifacts": {stage: {"saved": True} for stage in saved}
           | {"risk": {"status": "REVISE"}, "report": {}},
           "completed": saved + ["risk", "report"]}
    calls = []

    class ResumeSession(autonomous30.AutonomousSession):
        def __init__(self):
            self.r = run
            self.a = run["artifacts"]
            self.p = {}

        def check(self):
            pass

        def event(self, text):
            pass

        def risk(self):
            calls.append("risk")
            return {"mode": "ai"}

        def report(self):
            calls.append("report")
            return {"summary": "Based on constructed allocation"}

    session = ResumeSession()
    if numbers_valid:
        session.run_workflow()
        assert calls == ["risk", "report"]
        assert run["completed"] == saved + calls
        assert run["artifacts"]["risk"] == {"mode": "ai"}
    else:
        with pytest.raises(ValueError, match="Financial checks failed"):
            session.run_workflow()
        assert not calls


@pytest.mark.parametrize("risk_unavailable", [False, True])
def test_asset_batch_transport_pause_and_resume_to_verified(tmp_path, monkeypatch, risk_unavailable):
    """No live service, no licensed inputs: exercise real controller and adapter."""
    import json
    import time
    from gai.desk import model, autonomous30
    from gai.desk.controller import Service
    from gai.desk.store import Store
    from gai.desk.contracts import Macro
    from gai.registry import ACTIVE_CLASSES

    monkeypatch.setenv("GAI_RESEARCH_VERSION", "3.0-autonomous")
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.delenv("GAI_COZE_EP", raising=False)
    monkeypatch.setenv("GAI_MAX_CALLS", "24")
    monkeypatch.setenv("GAI_SECONDS", "1800")
    source = dict(title="Synthetic fixture", summary="Synthetic public evidence for testing only",
                  publisher="Fixture", date=autonomous30.now().date().isoformat(),
                  url="https://example.invalid/test")
    monkeypatch.setattr(autonomous30, "web_search", lambda *a: [source])
    asset_calls = []
    can_finish = False

    def fake_cli(cmd, **kw):
        data = json.loads(cmd[-1])
        instr = data["instruction"]
        if "task assignments" in instr:
            body = dict(focus="Research mandate", macro="Macro task", assets="Asset task")
        elif "search queries" in instr:
            body = dict(queries=["fixture query"])
        elif "Analyze China" in instr:
            body = {k:"Synthetic test assumption." for k in Macro.model_fields}
            body.update(cycle="balanced", evidence=[data["sources"][0]["id"]])
        elif "assetKeys" in instr:
            keys = data["assetKeys"]
            asset_calls.append(keys)
            if keys[0]=="Gold" and not can_finish:
                return model.subprocess.CompletedProcess(cmd, 1, "", "unknown provider failure")
            body = {"views": {k:dict(score=0,confidence="Low",thesis="Synthetic test view.",
                        risk="Synthetic test risk.",scope="Fixture only.",limits="Test only.",
                        evidence=[data["sources"][0]["id"]]) for k in keys}}
        elif "weights" in instr and "client report" not in instr:
            body = dict(weights=dict(Equity=.25,Government=.35,Gold=.1,Commodities=.05,Cash=.25),
                        rationale="Fixture allocation.",scenarioAssumptions="Fixture scenarios.")
        elif "Identify 3 to 6" in instr:
            if risk_unavailable:
                return model.subprocess.CompletedProcess(cmd, 1, "", "unknown provider failure")
            assert "holdings" in data["actualPortfolio"]
            body = dict(factors=[
                dict(title=k, description="Fixture tests only.", impact="Synthetic loss.", monitor="Fixture index.")
                for k in ("Risk factor A", "Risk factor B", "Risk factor C")],
                downside="Synthetic test downside.", limitations="Fixture tests only.")
        elif "client report" in instr:
            assert data["risk"]["mode"] == ("rules" if risk_unavailable else "ai")
            assert "strategy" not in data and "holdings" in data["actualPortfolio"]
            body = dict(summary="Synthetic test output.",risks="Synthetic test risk.",monitor="Test monitor.",
                        evidence=data["macro"]["evidence"])
        else:
            raise AssertionError(instr)
        return model.subprocess.CompletedProcess(cmd, 0, json.dumps(dict(
            model=model.KIMI_MODEL,status="completed",usage={"total_tokens":12},
            content=json.dumps(body))), "")

    monkeypatch.setattr(model.subprocess, "run", fake_cli)
    profile = dict(country="CN", capital=100000, target=.05, horizon=3,
                   estimator="shrink", method="strategic", risk="Moderate",
                   classes=list(ACTIVE_CLASSES), exclude=[], mode="demo",
                   reserve=.10, liquidity=.05, loss=None)
    service = Service(Store(tmp_path))
    rid = service.start(profile)["id"]
    def wait():
        for _ in range(800):
            record = service.get(rid)
            if record["status"] != "RUNNING":
                return record
            time.sleep(.01)
        pytest.fail("Worker hung")
    paused = wait()
    assert paused["status"] == "PAUSED", paused
    assert paused["stage"] == "assets"
    saved = service.db.get(rid)["artifacts"]
    assert list(saved["assetBatches"]) == ["Equity|Government"]
    assert "result" not in paused
    can_finish = True
    service = Service(Store(tmp_path))
    service.resume(rid)
    done = wait()
    assert done["status"] == "VERIFIED", done.get("error")
    assert asset_calls.count(["Equity","Government"]) == 1
    assert len(done["result"]["ratings"]) == 5
    assert done["result"]["risk"]["mode"] == ("rules" if risk_unavailable else "ai")
    assert "status" not in done["result"]["risk"]
    assert sum(done["result"]["allocationFacts"]["classWeights"].values()) == pytest.approx(1)
    assert all(done["result"]["portfolio"]["checks"].values())


def test_bad_asset_view_is_validation_error():
    from gai.desk.autonomous30 import validate_asset_views
    for invalid in (None, [], {}, {"score": 0, "evidence": []}):
        with pytest.raises(ValueError):
            validate_asset_views({"views":{"Equity":invalid}}, ["Equity"], [])
