import json
from pathlib import Path

import pytest

from gai.desk import byok
from gai.desk.controller import Service
from gai.desk.store import Store


def settings():
    return {
        "default": {
            "provider": "compatible", "baseUrl": "https://example.com/v1",
            "apiKey": "fixture-only-key", "model": "default-model",
        },
        "roles": {"cio": {"model": "cio-model"}, "assets": {"model": "asset-model"}},
    }


def test_inheritance_and_independent_requests(monkeypatch):
    requested = []

    def fake(config, body, timeout):
        requested.append((config.model, body))
        assert config.api_key == "fixture-only-key"
        assert config.api_key not in json.dumps(body)
        result = {"model": config.model, "choices": [{"finish_reason": "stop",
                    "message": {"content": '{"ok": true}'}}], "usage": {"total_tokens": 8}}
        return 200, json.dumps(result).encode()

    monkeypatch.setattr(byok, "post_json", fake)
    model = byok.parse_settings(settings())
    for stage in ("plan", "macro", "assets", "strategist", "risk", "report"):
        result, receipt = model.for_stage(stage).ask("Fixture", {}, 32)
        assert result["ok"] and receipt["provider"] == "Custom API"
    assert [x[0] for x in requested] == ["cio-model", "default-model", "asset-model",
                                       "default-model", "default-model", "cio-model"]


@pytest.mark.parametrize("url",["http://example.com/v1","https://127.0.0.1/v1",
                               "https://" + "user:password@" + "example.com/v1","https://example.com/v1?token=x",
                               "https://example.com/v1/../x","https://example.com:8080/v1"])
def test_reject_unsafe_base_url(url):
    data = settings()
    data["default"]["baseUrl"] = url
    with pytest.raises(ValueError):
        byok.parse_settings(data)


def test_new_host_requires_its_own_key():
    data = settings()
    data["roles"]["cio"]["baseUrl"] = "https://example.org/v1"
    with pytest.raises(ValueError, match="API key"):
        byok.parse_settings(data)


def test_dns_private_address_is_rejected_before_connection(monkeypatch):
    model = byok.parse_settings(settings())
    monkeypatch.setattr(byok.socket, "getaddrinfo", lambda *a, **k: [(0,0,0,"",("127.0.0.1",443))])
    monkeypatch.setattr(byok.http.client, "HTTPSConnection", lambda *a, **k: pytest.fail("Connected to private address"))
    with pytest.raises(byok.ArkUnavailable, match="public IP"):
        model.default.ask("Fixture", {}, 32)


def test_no_secret_echo_or_fallback(monkeypatch):
    model = byok.parse_settings(settings())
    monkeypatch.setattr(byok, "post_json", lambda *args: (401,b'{}'))
    with pytest.raises(byok.ArkUnavailable, match="permission rejected"):
        model.default.ask("Fixture", {}, 32)
    assert not model.default.routes() == []  # Routing remains custom even while unavailable.


def test_local_settings_and_resume_guard(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from gai.api import app
    from gai.desk import settings_routes, controller
    svc=Service(Store(tmp_path), model=byok.DisabledModel())
    monkeypatch.setattr(settings_routes,"service",svc)
    monkeypatch.setattr(controller,"service",svc)
    client=TestClient(app)
    data=settings()
    def fake(config, body, timeout):
        return 200,json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps({"ok":True})}}]}).encode()
    monkeypatch.setattr(byok,"post_json",fake)
    # Save does not call the model. Test is an explicit request.
    result=client.post("/api/model-settings",json=data)
    assert result.status_code==200 and result.json()["configured"]
    assert data["default"]["apiKey"] not in result.text
    test=client.post("/api/model-settings/test",json=data)
    assert test.status_code==200 and test.json()["connected"]
    assert client.get("/api/config").json()["researchProvider"]=="Custom API"
    assert not list(tmp_path.iterdir())
    invalid=client.post("/api/model-settings",json={"default":{"apiKey":"fixture-only-key"}})
    assert invalid.status_code==422 and "fixture-only-key" not in invalid.text
    assert client.post("/api/model-settings/clear",json={}).json()["research"] is False
    assert client.get("/api/config").json()["researchProvider"]=="No model configured"
    with pytest.raises(ValueError,match="Configure"):
        svc.launch({"id":"fixture","customAPI":True})


def test_custom_api_complete_research_and_no_persisted_key(tmp_path, monkeypatch):
    import time
    from gai.desk import autonomous30
    from gai.desk.contracts import Macro

    monkeypatch.setenv("GAI_RESEARCH_VERSION","3.0-autonomous")
    monkeypatch.setattr(autonomous30,"web_search",lambda *args:[dict(
        title="Test source",summary="Synthetic fixture, not market evidence",
        publisher="Fixture",date=autonomous30.now().date().isoformat(),url="https://example.invalid")])
    calls=[]
    def fake(config, request, timeout):
        data=json.loads(request["messages"][-1]["content"])
        assert config.api_key not in json.dumps(request)
        assert "capital" not in data["publicMandate"]
        calls.append(config.model)
        instr=data["instruction"]
        if "task assignments" in instr:
            result=dict(focus="Fixture plan",macro="Fixture macro",assets="Fixture assets")
        elif "search queries" in instr:
            result={"queries":["fixture query"]}
        elif "Analyze China" in instr:
            result={k:"Synthetic test assumption." for k in Macro.model_fields}
            result.update(cycle="balanced",evidence=[data["sources"][0]["id"]])
        elif "assetKeys" in instr:
            result={"views":{k:dict(score=0,confidence="Low",thesis="Fixture thesis",risk="Fixture risk",
                                     scope="Fixture only",limits="Test only",evidence=[data["sources"][0]["id"]])
                             for k in data["assetKeys"]}}
        elif "weights" in instr and "client report" not in instr:
            result=dict(weights=dict(Equity=.25,Government=.35,Gold=.1,Commodities=.05,Cash=.25),
                        rationale="Fixture allocation",scenarioAssumptions="Fixture scenario")
        elif "Identify 3 to 6" in instr:
            result=dict(factors=[dict(title=f"Fixture risk {i}",description="Fixture description",
                                      impact="Fixture impact",monitor="Fixture monitor") for i in range(3)],
                        downside="Fixture downside",limitations="Fixture only")
        elif "client report" in instr:
            result=dict(summary="Fixture summary",risks="Fixture risks",monitor="Fixture monitor",
                        evidence=data["macro"]["evidence"])
        else:pytest.fail(instr)
        return 200,json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps(result)}}]}).encode()
    monkeypatch.setattr(byok,"post_json",fake)
    svc=Service(Store(tmp_path),model=byok.parse_settings(settings()))
    profile=dict(country="CN",capital=100000,target=.05,horizon=3,estimator="shrink",method="strategic",
                 risk="Moderate",classes=["Equity","Government","Gold","Commodities","Cash"],exclude=[],
                 mode="demo",reserve=.10,liquidity=.05,loss=None)
    rid=svc.start(profile)["id"]
    for _ in range(500):
        run=svc.get(rid)
        if run["status"]!="RUNNING":break
        time.sleep(.02)
    assert run["status"]=="VERIFIED",run.get("error")
    assert calls[0]==calls[-1]=="cio-model" and "asset-model" in calls
    assert all(run["result"]["portfolio"]["checks"].values()) and len(run["result"]["ratings"])==5
    assert run["customAPI"] and "fixture-only-key" not in (tmp_path/(rid+".json")).read_text()


def test_openai_schema_format_can_fall_back_to_validated_json(tmp_path, monkeypatch):
    data=settings()
    data["default"].update(provider="openai",baseUrl="https://api.openai.com/v1")
    schema=tmp_path/"schema.json"
    schema.write_text('{"type":"object","additionalProperties":false,"properties":{"ok":{"type":"boolean"}},"required":["ok"]}')
    attempts=[]
    def fake(config, body, timeout):
        attempts.append(body)
        if len(attempts)==1:
            assert body["response_format"]["type"]=="json_schema"
            return 400,b'{}'
        assert "response_format" not in body
        return 200,json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps({"ok":True})}}]}).encode()
    monkeypatch.setattr(byok,"post_json",fake)
    model=byok.parse_settings(data)
    def validate(result):
        assert result=={"ok":True}
        return result
    result, receipt=model.default.ask("Fixture",{},32,schema=schema,validator=validate)
    assert result=={"ok":True}
    assert receipt["attemptsUsed"]==2 and receipt["fallbackAttempts"][0]["errorCode"]=="FORMAT_UNSUPPORTED"
