import json, os, re, hashlib, subprocess

KIMI_MODEL = "kimi-k3-1-pro-261024"

COZE_MODEL = "coze-2-2-turbo-261215"


def candidates():
    models = [(KIMI_MODEL, os.getenv("GAI_KIMI_EP", "")),
              (COZE_MODEL, os.getenv("GAI_COZE_EP", ""))]
    if os.getenv("GAI_ARK_PRIMARY") == "coze":
        models.reverse()
    return [(model, ep) for model, ep in models if re.fullmatch(r"ep-[a-z0-9-]+", ep)]


def endpoint():
    return next((ep for _, ep in candidates()), "")


class Ark:
    def __init__(self):
        self.unavailable = {}

    def ask(self, system, payload, limit, tool=None):
        attempts = []
        configured = candidates()
        if not configured:
            raise RuntimeError("invalid endpoint")
        for model, ep in configured:
            if ep in self.unavailable:
                attempts.append({"model": model, "reason": self.unavailable[ep], "skipped": True})
                continue
            try:
                result, receipt = self._ask(model, ep, system, payload, limit, tool)
            except ArkUnavailable as exc:
                if exc.permanent:
                    self.unavailable[ep] = str(exc)
                attempts.append({"model": model, "reason": str(exc)})
                continue
            return result, dict(receipt, fallbackAttempts=attempts)
        raise ArkUnavailable("Configured Ark routes unavailable", attempts=attempts)

    def _ask(self, expected_model, ep, system, payload, limit, tool):
        env = {k: os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG") if k in os.environ}
        env.update(VE_CALLER_TYPE="ai_agent", VE_CALLER_NAME="codex", VE_SKILL_NAME="volcengine-ark")
        cmd = ["arkcli","+chat","--model",ep,
               "--instructions",system,"--thinking","disabled","--max-output-tokens",str(limit),
               "--format","json","--no-progress","--",json.dumps(payload,ensure_ascii=False)]
        if tool:
            cmd[cmd.index("--"):cmd.index("--")] = ["--tools-file",str(tool),"--tool-choice","required"]
        else:
            cmd[cmd.index("--"):cmd.index("--")] = ["--text-format","json_object"]
        # The workflow owns retries so each billed invocation has its own receipt.
        try:
            p = subprocess.run(["ve"]+cmd, capture_output=True, text=True,
                               timeout=90, env=env, shell=False)
        except OSError:
            raise ArkUnavailable("CLI unavailable") from None
        except subprocess.TimeoutExpired:
            raise ArkUnavailable("timeout") from None
        if p.returncode != 0:
            error = p.stderr + p.stdout
            if re.search(r"quota|balance|exhaust|arrears", error, re.I):
                raise ArkUnavailable("quota or balance", permanent=True)
            if re.search(r"permission|accessdenied|forbidden|not.?found|\b403\b|\b404\b", error, re.I):
                raise ArkUnavailable("endpoint or permission", permanent=True)
            if re.search(r"rate.?limit|\b429\b|\b50[0234]\b|connection|network", error, re.I):
                raise ArkUnavailable("rate limit or service unavailable")
            raise RuntimeError("ark cli error")
        try:
            out = json.loads(p.stdout)
        except (TypeError, ValueError):
            raise RuntimeError("invalid ark output") from None
        if not isinstance(out, dict):
            raise RuntimeError("invalid ark output")
        model = out.get("model","")
        if model != expected_model or out.get("status") != "completed":
            raise RuntimeError("bad ark response")
        usage = out.get("usage") or {}
        tokens = usage.get("total_tokens")
        if tokens is None:
            raise RuntimeError("missing tokens")
        if tool:
            calls=out.get('function_calls',[])
            if not calls or any(c['name']!='lookup' for c in calls):raise RuntimeError('Missing lookup')
            content={'codes':list(dict.fromkeys(k for call in calls for k in json.loads(call['arguments'])['codes']))}
        else:content = out.get("content")
        if isinstance(content, str):
            s = content.strip()
            if s.startswith("```"):
                s = re.sub(r"^```[a-zA-Z]*\n?","",s)
                s = re.sub(r"\n?```$","",s).strip()
            try:
                parsed = json.loads(s)
            except Exception:
                raise RuntimeError("content not json") from None
        elif isinstance(content, dict):
            parsed = content
        else:
            raise RuntimeError("bad content")
        if not isinstance(parsed, dict):
            raise RuntimeError("content not object")
        receipt = {"model": model, "tokens": tokens,
                   "sha256": hashlib.sha256(json.dumps(parsed,sort_keys=True).encode()).hexdigest()}
        return parsed, receipt


class ArkUnavailable(RuntimeError):
    def __init__(self, message, *, permanent=False, attempts=()):
        super().__init__(message)
        self.permanent = permanent
        self.attempts = list(attempts)
