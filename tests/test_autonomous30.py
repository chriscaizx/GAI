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


@pytest.mark.parametrize("verdict", ["PASS", "BLOCKED"])
def test_saved_risk_checkpoint_reuses_research_and_gates_final_report(verdict):
    from gai.desk.autonomous30 import AutonomousSession

    saved = ["plan", "macro", "assets", "strategist", "portfolio"]
    run = {"artifacts": {stage: {"saved": True} for stage in saved} | {"report": {}},
           "completed": saved + ["report"], "repairs": []}
    calls = []

    class ResumeSession(AutonomousSession):
        def __init__(self):
            self.r = run
            self.a = run["artifacts"]

        def check(self):
            pass

        def event(self, text):
            pass

        def risk(self):
            calls.append("risk")
            return {"status": verdict}

        def report(self):
            calls.append("report")
            return {"summary": "After approval"}

    session = ResumeSession()
    if verdict == "PASS":
        session.run_workflow()
        assert calls == ["risk", "report"]
        assert run["completed"] == saved + calls
    else:
        with pytest.raises(ValueError, match="did not approve"):
            session.run_workflow()
        assert calls == ["risk"]
        assert "report" not in run["completed"] and "report" not in run["artifacts"]
