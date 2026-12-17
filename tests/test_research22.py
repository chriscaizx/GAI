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
