import json
import pytest
from gai.desk import model

def fake_run(monkeypatch, captured, response):
    def run(cmd, **kw):
        captured.append(cmd)
        class P:
            returncode = 0
            stdout = json.dumps(response)
            stderr = ""
        return P()
    monkeypatch.setattr(model.subprocess, "run", run)

def test_kimi_endpoint_used(monkeypatch):
    captured = []
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    fake_run(monkeypatch, captured, {"model": "kimi-k3-1-pro-261024", "status": "completed",
                                      "content": '{"ok":true}', "usage": {"total_tokens": 12}})
    parsed, receipt = model.Ark().ask("sys", {"task": "x"}, 64)
    assert parsed == {"ok": True} and receipt["model"].startswith("kimi-")
    assert "ep-kimi-test" in captured[0]

def test_old_env_ignored(monkeypatch):
    monkeypatch.delenv("GAI_KIMI_EP", raising=False)
    monkeypatch.setenv("GAI_DOUBAO_EP", "ep-doubao-test")
    monkeypatch.setenv("GAI_DEEPSEEK_EP", "ep-deepseek-test")
    with pytest.raises(RuntimeError, match="invalid endpoint"):
        model.Ark().ask("sys", {"task": "x"}, 64)

@pytest.mark.parametrize("rejected_model", ["deepseek-v4-1-flash-1214", "doubao-seed-evolving-latest-version"])
def test_deepseek_and_doubao_responses_rejected(monkeypatch, rejected_model):
    captured = []
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    fake_run(monkeypatch, captured, {"model": rejected_model, "status": "completed",
                                      "content": '{"ok":true}', "usage": {"total_tokens": 12}})
    with pytest.raises(RuntimeError, match="bad ark response"):
        model.Ark().ask("sys", {"task": "x"}, 64)

def test_unknown_model_and_bad_endpoint_rejected(monkeypatch):
    captured = []
    monkeypatch.setenv("GAI_KIMI_EP", "not-an-endpoint")
    with pytest.raises(RuntimeError, match="invalid endpoint"):
        model.Ark().ask("sys", {"task": "x"}, 64)
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    fake_run(monkeypatch, captured, {"model": "other-model", "status": "completed",
                                      "content": '{"ok":true}', "usage": {"total_tokens": 12}})
    with pytest.raises(RuntimeError, match="bad ark response"):
        model.Ark().ask("sys", {"task": "x"}, 64)

def test_unknown_transport_failure_retries_bounded_and_redacts(monkeypatch):
    calls = []

    def fail(cmd, **kw):
        calls.append(cmd)
        return model.subprocess.CompletedProcess(cmd, 1, stdout='', stderr='private detail')

    monkeypatch.setenv('GAI_KIMI_EP', 'ep-kimi-test')
    monkeypatch.setattr(model.subprocess, 'run', fail)
    monkeypatch.delenv('GAI_COZE_EP', raising=False)
    monkeypatch.setattr(model.time, 'sleep', lambda _: None)
    with pytest.raises(model.ArkUnavailable, match='exit 1') as exc:
        model.Ark().ask('sys', {}, 64)
    assert len(calls) == 2
    assert exc.value.code == 'TRANSPORT_ERROR'
    assert 'private detail' not in str(exc.value.attempts)
    assert len(exc.value.attempts) == 2


def test_coze_fallback_skips_exhausted_kimi(monkeypatch):
    calls = []
    def respond(cmd, **kwargs):
        endpoint = cmd[cmd.index("--model") + 1]
        calls.append(endpoint)
        if endpoint == "ep-kimi-test":
            return model.subprocess.CompletedProcess(cmd, 1, "", "Quota exhausted")
        return model.subprocess.CompletedProcess(cmd, 0, '{"model":"coze-2-2-turbo-261215","status":"completed","usage":{"total_tokens":8},"content":"{}"}', "")
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.setenv("GAI_COZE_EP", "ep-coze-test")
    monkeypatch.delenv("GAI_ARK_PRIMARY", raising=False)
    monkeypatch.setattr(model.subprocess, "run", respond)
    adapter = model.Ark()
    _, receipt = adapter.ask("system", {}, 64)
    assert receipt["model"] == model.COZE_MODEL
    failure, = receipt["fallbackAttempts"]
    assert failure["model"] == model.KIMI_MODEL
    assert failure["errorCode"] == "QUOTA_EXCEEDED"
    assert failure["durationSeconds"] >= 0
    adapter.ask("system", {}, 64)
    assert calls == ["ep-kimi-test", "ep-coze-test", "ep-coze-test"]


def test_risk_timeout_and_invalid_json_fall_back_with_recorded_attempts(monkeypatch):
    attempts = []
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.setenv("GAI_COZE_EP", "ep-coze-test")
    monkeypatch.setenv("GAI_ARK_PRIMARY", "kimi")
    monkeypatch.setenv("GAI_ARK_TIMEOUT_RISK", "177")
    monkeypatch.setattr(model.time, "sleep", lambda _: None)

    def respond(cmd, **kwargs):
        endpoint = cmd[cmd.index("--model") + 1]
        attempts.append((endpoint, kwargs["timeout"]))
        if len(attempts) == 1:
            raise model.subprocess.TimeoutExpired(cmd, kwargs["timeout"])
        response = {
            "model": model.KIMI_MODEL if endpoint == "ep-kimi-test" else model.COZE_MODEL,
            "status": "completed",
            "content": "{" if endpoint == "ep-kimi-test" else '{"status":"PASS"}',
            "usage": {"total_tokens": 12},
        }
        return model.subprocess.CompletedProcess(cmd, 0, json.dumps(response), "")

    monkeypatch.setattr(model.subprocess, "run", respond)
    result, receipt = model.Ark().ask("system", {}, 64, stage="risk", max_attempts=3)
    assert attempts == [("ep-kimi-test", 177), ("ep-kimi-test", 177), ("ep-coze-test", 177)]
    assert result == {"status": "PASS"}
    assert receipt["attemptsUsed"] == 3
    assert [entry["errorCode"] for entry in receipt["fallbackAttempts"]] == ["TIMEOUT", "INVALID_JSON"]

def test_unknown_transport_error_recovers_on_backup(monkeypatch):
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.setenv("GAI_COZE_EP", "ep-coze-test")
    monkeypatch.setenv("GAI_ARK_PRIMARY", "kimi")
    monkeypatch.setattr(model.time, "sleep", lambda _: None)
    calls = []
    def respond(cmd, **kw):
        ep = cmd[cmd.index("--model")+1]
        calls.append(ep)
        if ep == "ep-kimi-test":
            return model.subprocess.CompletedProcess(cmd, 1, "", "unclassified failure")
        return model.subprocess.CompletedProcess(cmd, 0, json.dumps({
            "model":model.COZE_MODEL,"status":"completed","usage":{"total_tokens":8},
            "content":'{"ok":true}'}), "")
    monkeypatch.setattr(model.subprocess, "run", respond)
    result, receipt = model.Ark().ask("sys", {}, 2400, stage="assets")
    assert result == {"ok":True}
    assert calls == ["ep-kimi-test", "ep-kimi-test", "ep-coze-test"]
    assert receipt["attemptsUsed"] == 3

def test_limit_rejected_then_reduced(monkeypatch):
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.delenv("GAI_COZE_EP", raising=False)
    limits = []
    def respond(cmd, **kw):
        limits.append(int(cmd[cmd.index("--max-output-tokens")+1]))
        if len(limits)==1:
            return model.subprocess.CompletedProcess(cmd, 2, "", "max-output-tokens must be in range")
        return model.subprocess.CompletedProcess(cmd, 0, json.dumps({
            "model":model.KIMI_MODEL,"status":"completed","usage":{"total_tokens":8},
            "content":'{"ok":true}'}), "")
    monkeypatch.setattr(model.subprocess, "run", respond)
    result, receipt = model.Ark().ask("sys", {}, 2400, stage="assets")
    assert result == {"ok":True}
    assert limits == [2400,1200]
    assert receipt["fallbackAttempts"][0]["errorCode"] == "OUTPUT_LIMIT"

def test_schema_format_fallback_keeps_local_validator(monkeypatch):
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.delenv("GAI_COZE_EP", raising=False)
    formats = []
    def respond(cmd, **kw):
        formats.append(cmd[cmd.index("--text-format")+1])
        if len(formats)==1:
            return model.subprocess.CompletedProcess(cmd, 2, "", "json_schema unsupported")
        return model.subprocess.CompletedProcess(cmd, 0, json.dumps({
            "model":model.KIMI_MODEL,"status":"completed","usage":{"total_tokens":8},
            "content":'{"status":"PASS"}'}), "")
    monkeypatch.setattr(model.subprocess, "run", respond)
    checked = []
    def validator(result):
        checked.append(result)
        assert result == {"status":"PASS"}
        return result
    model.Ark().ask("sys", {}, 1800, stage="risk", schema="risk.json", validator=validator)
    assert formats == ["json_schema", "json_object"]
    assert len(checked) == 1

def test_explicit_resume_can_recheck_totally_exhausted_routes(monkeypatch):
    monkeypatch.setenv("GAI_KIMI_EP", "ep-kimi-test")
    monkeypatch.delenv("GAI_COZE_EP", raising=False)
    adapter = model.Ark()
    fake_run(monkeypatch, [], {"model":model.KIMI_MODEL,"status":"completed",
                              "usage":{"total_tokens":3},"content":"{}"})
    adapter.unavailable["ep-kimi-test"] = {"reason":"quota", "errorCode":"QUOTA_EXCEEDED"}
    adapter.reset_exhausted_routes()
    _, receipt = adapter.ask("sys", {}, 64)
    assert receipt["model"] == model.KIMI_MODEL


def test_ark_safe_experience_usage_cap_is_permanent():
    failure = model.cli_failure(
        "Your account has reached the set usage limit for the model, and the "
        'model service has been paused. Adjust "Safe Experience Mode".',
        returncode=1,
    )
    assert failure.code == "QUOTA_EXCEEDED"
    assert failure.permanent
    assert str(failure) == "model usage cap reached"


def test_codex_research_uses_local_login_and_validates_json(monkeypatch):
    from gai.desk import codex_model

    monkeypatch.setenv("GAI_RESEARCH_PROVIDER", "codex")
    monkeypatch.setenv("IFIND_REFRESH_TOKEN", "test-token")
    monkeypatch.setattr(codex_model.shutil, "which", lambda _: "/bin/codex")

    def respond(command, **kwargs):
        assert "read-only" in command and "--ephemeral" in command
        assert "shell_tool" in command and "--ignore-user-config" in command
        assert "IFIND_REFRESH_TOKEN" not in kwargs["env"]
        assert "public evidence" in kwargs["input"]
        events = [
            {"type": "item.completed", "item": {"type": "agent_message", "text": '{"ok":true}'}},
            {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 3}},
        ]
        return model.subprocess.CompletedProcess(command, 0, "\n".join(map(json.dumps, events)), "")

    monkeypatch.setattr(model.subprocess, "run", respond)
    result, receipt = codex_model.configured_model().ask("Check evidence", {"context": "public evidence"}, 64)
    assert result == {"ok": True}
    assert receipt["provider"] == "OpenAI Codex"
    assert receipt["tokens"] == 13 and receipt["attemptsUsed"] == 1
