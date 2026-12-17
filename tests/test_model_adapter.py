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

def test_transport_failure_spends_only_one_controller_call(monkeypatch):
    calls = []

    def fail(cmd, **kw):
        calls.append(cmd)
        return model.subprocess.CompletedProcess(cmd, 1, stdout='', stderr='private detail')

    monkeypatch.setenv('GAI_KIMI_EP', 'ep-kimi-test')
    monkeypatch.setattr(model.subprocess, 'run', fail)
    with pytest.raises(RuntimeError, match='^ark cli error$'):
        model.Ark().ask('sys', {}, 64)
    assert len(calls) == 1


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
