import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

KIMI_MODEL = "kimi-k3-1-pro-261024"
COZE_MODEL = "coze-2-2-turbo-261215"

TIMEOUTS = dict(plan=60, search=60, macro=120, assets=180, strategist=120, risk=180, report=120)


def stage_timeout(stage):
    default = TIMEOUTS.get(stage, 90)
    value = os.getenv(f"GAI_ARK_TIMEOUT_{stage.upper()}", str(default))
    return min(300, max(5, int(value))) if value.isdecimal() else default


def candidates():
    models = [(KIMI_MODEL, os.getenv("GAI_KIMI_EP", "")),
              (COZE_MODEL, os.getenv("GAI_COZE_EP", ""))]
    if os.getenv("GAI_ARK_PRIMARY") == "coze":
        models.reverse()
    return [(model, ep) for model, ep in models if re.fullmatch(r"ep-[a-z0-9-]+", ep)]


def endpoint():
    return next((ep for _, ep in candidates()), "")


class ArkUnavailable(RuntimeError):
    def __init__(self, message, *, code="MODEL_UNAVAILABLE", permanent=False, attempts=(), retry=True):
        super().__init__(message)
        self.code = code
        self.permanent = permanent
        self.attempts = list(attempts)
        self.retry = retry


def cli_failure(detail, returncode=None):
    tests = (
        (r"reached the set usage limit|safe experience mode", "QUOTA_EXCEEDED", "model usage cap reached", True),
        (r"quota|balance|arrears|resource.?exhaust", "QUOTA_EXCEEDED", "quota or balance", True),
        (r"permission|accessdenied|forbidden|not.?found|\b403\b|\b404\b|\b401\b", "MODEL_UNAVAILABLE", "endpoint or permission", True),
        (r"rate.?limit|\b429\b", "RATE_LIMIT", "rate limit", False),
        (r"(?:max.output.tokens|output.token.limit).*(?:invalid|range|exceed|must|maximum)|(?:invalid|range|exceed|must).*max.output.tokens", "OUTPUT_LIMIT", "endpoint rejected output-token limit", False),
        (r"(?:json.schema|text.strict|text.format).*(?:unsupported|not support|unknown)|(?:unsupported|unknown).*?(?:json.schema|text.strict|text.format)", "FORMAT_UNSUPPORTED", "endpoint rejected structured output format", False),
        (r"incomplete|max.output.tokens|truncated|length limit", "TRUNCATED_RESPONSE", "response truncated", False),
        (r"schema|invalid tool arguments", "SCHEMA_ERROR", "invalid response schema", False),
        (r"invalid.?json|json.decode", "INVALID_JSON", "invalid JSON", False),
        (r"\b50[0234]\b|service.?unavailable", "MODEL_UNAVAILABLE", "service unavailable", False),
        (r"connection|network|timeout|broken pipe", "TRANSPORT_ERROR", "network or CLI transport failure", False),
    )
    for pattern, code, reason, permanent in tests:
        if re.search(pattern, detail, re.I):
            return ArkUnavailable(reason, code=code, permanent=permanent)
    return ArkUnavailable(f"Ark CLI exited unsuccessfully (exit {returncode})" if returncode is not None else "Ark CLI transport failure", code="TRANSPORT_ERROR")


class Ark:
    provider = "Volcengine Ark"
    routes = staticmethod(candidates)

    def __init__(self):
        self.unavailable = {}

    def for_stage(self, stage):
        return self

    def reset_exhausted_routes(self):
        # Explicit Resume after every configured route was rejected should recheck
        # access. Do not re-probe depleted routes while a healthy route remains.
        configured = self.routes()
        if configured and all(ep in self.unavailable for _, ep in configured):
            self.unavailable.clear()

    def ask(self, system, payload, limit, tool=None, *, stage="research", deadline=None,
            max_attempts=4, schema=None, validator=None):
        attempts = []
        configured = self.routes()
        if not configured:
            raise ArkUnavailable("invalid endpoint")
        count = 0
        last = ArkUnavailable("Configured Ark routes unavailable")
        for model, ep in configured:
            if ep in self.unavailable:
                attempts.append(dict(model=model, **self.unavailable[ep], skipped=True))
                continue
            correction = ""
            endpoint_limit = limit
            endpoint_schema = schema
            for retry in range(2):
                remaining = deadline - time.time() if deadline is not None else float("inf")
                if remaining <= 1:
                    raise ArkUnavailable("Time budget reached", code="TIMEOUT", attempts=attempts)
                if count >= max_attempts:
                    raise ArkUnavailable(str(last), code=last.code, attempts=attempts)
                timeout = min(stage_timeout(stage), remaining)
                started = time.monotonic()
                count += 1
                try:
                    result, receipt = self._ask(model, ep, system + correction, payload, endpoint_limit,
                                                tool, timeout, endpoint_schema)
                    if validator is not None:
                        try:
                            result = validator(result)
                        except (ValueError, TypeError, AttributeError, KeyError):
                            raise ArkUnavailable("Response failed local schema validation", code="SCHEMA_ERROR") from None
                except ArkUnavailable as exc:
                    last = exc
                    cause = {"reason":str(exc), "errorCode":exc.code}
                    attempts.append(dict(model=model, **cause, durationSeconds=round(time.monotonic()-started,3),
                                         timeoutSeconds=round(timeout,3)))
                    if exc.permanent:
                        self.unavailable[ep] = cause
                        break
                    if not exc.retry or retry:
                        break
                    correction = " Return one complete JSON response matching the requested structure. Keep text concise."
                    if exc.code == "TRUNCATED_RESPONSE":
                        endpoint_limit = min(8000, limit + 512)
                    elif exc.code == "OUTPUT_LIMIT":
                        endpoint_limit = max(128, min(limit // 2, 2048))
                    elif exc.code == "TRANSPORT_ERROR" and limit > 2000:
                        endpoint_limit = 1800
                    elif exc.code == "FORMAT_UNSUPPORTED" and schema and validator:
                        # A locally validated JSON object is equivalent for application safety.
                        endpoint_schema = None
                    if exc.code in ("TIMEOUT","RATE_LIMIT","TRANSPORT_ERROR"):
                        if deadline is None or deadline - time.time() > 2:
                            time.sleep(.5)
                    continue
                return result, dict(receipt, fallbackAttempts=attempts, attemptsUsed=count,
                                    durationSeconds=round(time.monotonic()-started,3))
        raise ArkUnavailable(str(last), code=last.code, attempts=attempts)

    def _ask(self, expected_model, ep, system, payload, limit, tool, timeout, schema):
        env = {k: os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG") if k in os.environ}
        env.update(VE_CALLER_TYPE="ai_agent", VE_CALLER_NAME="codex", VE_SKILL_NAME="volcengine-ark")
        cmd = ["ve","arkcli","+chat","--model",ep,"--instructions",system,
               "--thinking","disabled","--max-output-tokens",str(limit),"--format","json","--no-progress"]
        if tool:
            cmd.extend(["--tools-file",str(tool),"--tool-choice","required"])
        elif schema:
            cmd.extend(["--text-format","json_schema","--text-schema",str(Path(schema).resolve()),"--text-strict"])
        else:
            cmd.extend(["--text-format","json_object"])
        cmd.extend(["--",json.dumps(payload,ensure_ascii=False)])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, shell=False)
        except OSError:
            raise ArkUnavailable("CLI unavailable", code="TRANSPORT_ERROR", retry=False) from None
        except subprocess.TimeoutExpired:
            raise ArkUnavailable("timed out", code="TIMEOUT") from None
        if proc.returncode:
            raise cli_failure((proc.stderr or "") + (proc.stdout or ""), proc.returncode)
        try:
            output = json.loads(proc.stdout)
        except ValueError:
            raise ArkUnavailable("invalid Ark JSON envelope", code="INVALID_JSON") from None
        if not isinstance(output, dict) or output.get("model") != expected_model:
            raise ArkUnavailable("bad ark response", code="MODEL_UNAVAILABLE", retry=False)
        status = output.get("status")
        if status == "incomplete":
            raise ArkUnavailable("response truncated", code="TRUNCATED_RESPONSE")
        if status != "completed":
            detail = output.get("error")
            if detail:
                raise cli_failure(json.dumps(detail, ensure_ascii=False))
            raise ArkUnavailable("model response did not complete")
        usage = output.get("usage")
        tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
        if type(tokens) is not int:
            raise ArkUnavailable("missing usage metadata", code="SCHEMA_ERROR")
        try:
            if tool:
                calls = output.get("function_calls", [])
                if not calls or any(c["name"] != "lookup" for c in calls):
                    raise ValueError
                codes = [code for call in calls for code in json.loads(call["arguments"])["codes"]]
                if not all(isinstance(code, str) for code in codes):
                    raise ValueError
                parsed = {"codes": list(dict.fromkeys(codes))}
            else:
                body = output.get("content")
                if isinstance(body,str):
                    body = re.sub(r"^\s*```[a-zA-Z]*\n?|\n?```\s*$", "", body).strip()
                    parsed = json.loads(body)
                else:
                    parsed = body
        except (TypeError, ValueError, KeyError):
            raise ArkUnavailable("invalid research JSON", code="INVALID_JSON") from None
        if not isinstance(parsed, dict):
            raise ArkUnavailable("response must be a JSON object", code="SCHEMA_ERROR")
        return parsed, dict(model=expected_model,tokens=tokens,responseStatus=status,
                            sha256=hashlib.sha256(json.dumps(parsed,sort_keys=True).encode()).hexdigest())
