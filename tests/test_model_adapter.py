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

def test_doubao_endpoint_preferred(monkeypatch):
    captured = []
    monkeypatch.setenv("GAI_DOUBAO_EP", "ep-doubao-test")
    monkeypatch.setenv("GAI_DEEPSEEK_EP", "ep-deepseek-test")
    fake_run(monkeypatch, captured, {"model": "doubao-seed-evolving-latest-version", "status": "completed",
                                      "content": '{"ok":true}', "usage": {"total_tokens": 12}})
    parsed, receipt = model.Ark().ask("sys", {"task": "x"}, 64)
    assert parsed == {"ok": True} and receipt["model"].startswith("doubao-")
    assert "ep-doubao-test" in captured[0]

def test_deepseek_fallback_still_accepted(monkeypatch):
    captured = []
    monkeypatch.delenv("GAI_DOUBAO_EP", raising=False)
    monkeypatch.setenv("GAI_DEEPSEEK_EP", "ep-deepseek-test")
    fake_run(monkeypatch, captured, {"model": "deepseek-v4-1-flash-1214", "status": "completed",
                                      "content": '{"ok":true}', "usage": {"total_tokens": 12}})
    assert model.Ark().ask("sys", {"task": "x"}, 64)[0] == {"ok": True}

def test_unknown_model_and_bad_endpoint_rejected(monkeypatch):
    captured = []
    monkeypatch.setenv("GAI_DOUBAO_EP", "not-an-endpoint")
    with pytest.raises(RuntimeError, match="invalid endpoint"):
        model.Ark().ask("sys", {"task": "x"}, 64)
    monkeypatch.setenv("GAI_DOUBAO_EP", "ep-doubao-test")
    fake_run(monkeypatch, captured, {"model": "other-model", "status": "completed",
                                      "content": '{"ok":true}', "usage": {"total_tokens": 12}})
    with pytest.raises(RuntimeError, match="bad ark response"):
        model.Ark().ask("sys", {"task": "x"}, 64)