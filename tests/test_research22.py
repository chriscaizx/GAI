import numpy as np

from gai.desk.evidence_registry import review_proposed_rating
from gai.desk.mapping import tilt
from gai.desk.official_evidence import REGISTRY
from gai.desk.research_hub22 import external_observations


ASOF = "2026-12-17"


def row(code, date=ASOF):
    spec = REGISTRY[code]
    return dict(id=code, status="observed", permission="public research", value=2.0, date=date,
        source=spec.provider, originalOwner=spec.owner, originalSeries=spec.series,
        licenseVersion=spec.license_version, rightsUrl=spec.rights_url,
        unit=spec.unit, frequency=spec.frequency, url=spec.source_url.format(year=date[:4]))


def review(asset, score, country, notes, contrary=()):
    view = dict(asset=asset, score=score, evidence=notes, contrary=contrary,
                quality={"confidence": "Low"})
    observations = [row(code) for code in [*notes, *contrary]]
    review_proposed_rating(view, observations, ASOF, country, scoped=True)
    return view


def test_scope_and_counterevidence_are_binding():
    assert review("UST", 1, "CN", ["DGS2", "DGS10"], ["DGS5"])["score"] == 1
    assert review("UST", 2, "CN", ["DGS2", "DGS10", "DGS5"])["score"] is None
    assert review("UST", 1, "US", ["DGS2", "DGS10"])["score"] is None
    assert review("Government", 1, "US", ["DGS2", "DGS10", "DGS5"])["score"] is None
    assert review("Cash", 0, "US", ["DGS3MO"], ["CPILFESL"])["score"] == 0
    assert review("Cash", 1, "CN", ["DGS3MO", "CPIAUCSL"])["score"] is None


def test_tactical_funding_respects_scope_and_abstention():
    w = np.array([.20, .30, .50])
    classes = ["Government", "Government", "Cash"]
    ids = ["UST", "GOV", "CASH"]
    assert np.allclose(tilt(w, classes, ids, {"UST": 1}, 1), [0, 0, 0])
    delta = tilt(w, classes, ids, {"UST": .65, "Cash": -.65}, 1)
    assert np.allclose(delta, [.00325, 0, -.00325])


def test_hub_supplies_unique_first_party_observations(monkeypatch):
    monkeypatch.setattr("gai.desk.research_hub22.read_reviewed", lambda: [])
    monkeypatch.setattr("gai.desk.research_hub22.collect_official", lambda keys: list(keys))
    result = external_observations(["DGS2", "DGS2", "UNRATE"])
    assert len(result) == len(set(result))
    assert {"DGS2", "UNRATE", "CPILFESL", "DFII10", "PAYEMS"} <= set(result)


def test_committee_requests_only_approved_codes():
    import pytest
    from gai.desk.research import validate

    limited = dict(status="PASS_WITH_LIMITATIONS", reason="Disclosure sufficient",
                   owner="assets", repair="none", evidence=["DGS2"],
                   scores={"UST": None}, cycle="balanced")
    assert validate("committee", limited, {"DGS2"}, ["UST"])["scores"] == {"UST": None}
    with pytest.raises(ValueError, match="first-party allowlist"):
        validate("committee", {**limited, "status": "REVISE",
                               "supplementalCodes": ["PRIVATE"]}, {"DGS2"}, ["UST"])
    revised = {**limited, "status": "REVISE", "supplementalCodes": ["PAYEMS"]}
    assert validate("committee", revised, {"DGS2"}, ["UST"])["supplementalCodes"] == ["PAYEMS"]


def test_reviewed_single_observations_reach_scope_and_committee():
    from datetime import date, datetime, timedelta, timezone
    import pytest
    from gai.desk.coverage_policy import split_coverage
    from gai.desk.guard import check_evidence, derived
    from gai.desk.research import validate
    from gai.desk.reviewed_evidence import SERIES

    now = datetime.now(timezone.utc)
    day = date.today().isoformat()

    def fixture(code):
        if code not in SERIES:
            obs = row(code, day)
        else:
            _, _, _, unit, cadence, _ = SERIES[code]
            obs = dict(id=code, status="observed", provenance="MANUAL_VERIFIED",
                       unit=unit, frequency=cadence, date=day, releaseDate=day,
                       expires=(date.today()+timedelta(days=1)).isoformat(),
                       url="https://fixture.invalid/series-test",
                       rightsUrl="https://fixture.invalid/rights-test",
                       source="Synthetic fixture", value=2.0, permission="public research")
        return dict(obs, retrieved=now.strftime("%Y-%m-%dT%H:%M:%SZ"))

    cases = {
        "US": ["VTI_PE", "UNRATE"], "UST": ["DGS2","DGS10","DGS5"],
        "Gold": ["GOLD_SPOT","DFII10"], "Commodities": ["COMMODITY_BROAD","CPIAUCSL"],
        "Cash": ["CGB_3M","CN_CPI"],
    }
    observations = [fixture(code) for code in dict.fromkeys(code for codes in cases.values() for code in codes)]
    ids = check_evidence(observations, now, external=True)
    assert derived(observations).get("VTI_PE") is None
    assert split_coverage(["US","CN","Gold"], observations)[0] == ["US","Gold"]
    for asset, evidence in cases.items():
        view = dict(asset=asset, evidence=evidence, score=0, ratingBasis="TACTICAL", quality={})
        review_proposed_rating(view, observations, day, "CN", scoped=True)
        assert view["score"] == 0, asset
    approved = dict(status="PASS", reason="Fixture reviewed", owner="assets", repair="none",
                    evidence=["VTI_PE"], scores=dict.fromkeys(cases, 0), cycle="balanced")
    assert validate("committee", approved, ids, list(cases))["scores"] == approved["scores"]
    with pytest.raises(ValueError, match="invalid source"):
        check_evidence([dict(fixture("VTI_PE"), permission="local only")], now, external=True)


def test_pink_sheet_bundle_preserves_release_and_broad_scope(monkeypatch):
    from datetime import date, datetime, timezone
    from gai.desk.guard import check_evidence
    from gai.desk import reviewed_evidence

    class FixtureDate:
        fromisoformat = staticmethod(date.fromisoformat)

        @staticmethod
        def today():
            return FixtureDate.fromisoformat("2026-12-17")

    monkeypatch.setattr(reviewed_evidence, "date", FixtureDate)
    monkeypatch.delenv("GAI_REVIEWED_EVIDENCE_FILE", raising=False)
    rows = reviewed_evidence.read_reviewed()
    expected = {"COMMODITY_BROAD", "COMMODITY_ENERGY", "COMMODITY_AGRICULTURE", "COMMODITY_METALS", "GOLD_SPOT"}
    assert {r["id"] for r in rows} == expected
    assert check_evidence(rows, datetime(2026, 12, 20, tzinfo=timezone.utc), external=True) == expected
    assert {r["releaseDate"] for r in rows} == {"2026-12-02"}
    assert {r["unit"] for r in rows if r["id"] == "GOLD_SPOT"} == {"USD/oz"}
    from gai.desk.evidence_registry import summarize_scope
    gold = summarize_scope("Gold", rows + [row("DFII10", ASOF)], ASOF, "US", scoped=True)
    assert gold["state"] == "direct"
    assert not any(key.endswith(":GOLD_SPOT") for key in gold["rejected"])
    components_only = [r for r in rows if r["id"] != "COMMODITY_BROAD"]
    scope = summarize_scope("Commodities", components_only + [row("CPIAUCSL", ASOF)], ASOF, "US", scoped=True)
    assert scope["state"] != "direct"
    monkeypatch.setattr(FixtureDate, "today", staticmethod(lambda: FixtureDate.fromisoformat("2027-01-05")))
    assert reviewed_evidence.read_reviewed() == []
