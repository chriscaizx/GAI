import numpy as np
import pytest
from gai.desk.mapping import tilt, scenarios


# ---------- helpers ----------
EQ, GOV, CASH = "Equity", "Government", "Cash"
CLASSES = [EQ, EQ, GOV, CASH]
IDS = ["US", "JP", "UST", "CASH"]
S = np.array([0.2, 0.2, 0.3, 0.3])


def zero_score(cls, ids):
    return {c: 0.0 for c in cls} | {i: 0.0 for i in ids}


# ---------- tilt tests ----------
def test_tilt_neutral():
    v = tilt(S, CLASSES, IDS, zero_score(set(CLASSES), set(IDS)), 1.0)
    assert np.allclose(v, 0.0)


def test_tilt_confidence_strength_paired_eq_gov():
    # Equity +2, Government -2 -> matched funding, direction +2% per unit class score
    sc = zero_score(set(CLASSES), set(IDS))
    sc[EQ] = 2.0
    sc[GOV] = -2.0
    v = tilt(S, CLASSES, IDS, sc, 1.0)
    # row sums to zero (matched funding)
    assert abs(v.sum()) < 1e-12
    # direction: Equity weights up, Government weights down
    eq_idx = [i for i, c in enumerate(CLASSES) if c == EQ]
    gov_idx = [i for i, c in enumerate(CLASSES) if c == GOV]
    assert v[eq_idx].sum() > 0
    assert v[gov_idx].sum() < 0
    # magnitude sign matches direction; not zero
    assert np.abs(v).sum() > 0


def test_tilt_doubling_score_doubles_delta():
    sc1 = zero_score(set(CLASSES), set(IDS)); sc1[EQ] = 1.0; sc1[GOV] = -1.0
    sc2 = zero_score(set(CLASSES), set(IDS)); sc2[EQ] = 2.0; sc2[GOV] = -2.0
    v1 = tilt(S, CLASSES, IDS, sc1, 1.0)
    v2 = tilt(S, CLASSES, IDS, sc2, 1.0)
    assert np.allclose(v2, 2 * v1, atol=1e-9)


def test_tilt_geographic_only():
    # geographic scores only, no class scores
    sc = zero_score(set(CLASSES), set(IDS))
    sc["US"] = 1.0
    sc["JP"] = -1.0
    v = tilt(S, CLASSES, IDS, sc, 1.0)
    # zero sum (matched funding) and JP down / US up
    assert abs(v.sum()) < 1e-12
    assert v[IDS.index("US")] > 0
    assert v[IDS.index("JP")] < 0


def test_tilt_asymmetric_zero_sum():
    # Equity +1 alone -> should still be zero-sum (funded from elsewhere)
    sc = zero_score(set(CLASSES), set(IDS))
    sc[EQ] = 1.0
    v = tilt(S, CLASSES, IDS, sc, 1.0)
    assert abs(v.sum()) < 1e-12
    assert np.abs(v).sum() > 0


def test_tilt_tiny_seller():
    # small positive Equity + big nothing -> seller side small, but zero-sum
    sc = zero_score(set(CLASSES), set(IDS))
    sc[EQ] = 0.01
    v = tilt(S, CLASSES, IDS, sc, 1.0)
    assert abs(v.sum()) < 1e-12


def test_tilt_zero_budget():
    sc = zero_score(set(CLASSES), set(IDS))
    sc[EQ] = 2.0
    sc[GOV] = -2.0
    v = tilt(S, CLASSES, IDS, sc, 0.0)
    assert np.allclose(v, 0.0)


# ---------- scenarios tests ----------
W = np.array([0.4, 0.3, 0.2, 0.1])
CAP = 10000.
def test_economic_paths():
    out=scenarios(W,CLASSES,CAP,'balanced')
    assert len(out)==4
    for x in out:
        rr=float(W @ x['shocks'])
        assert rr==pytest.approx(x['returnRate'])
        assert x['loss']==pytest.approx(max(0,-CAP*rr))
        assert x['value']==pytest.approx(CAP*(1+rr))
        assert sum(x['drivers'].values())==pytest.approx(CAP*rr)
    assert out[2]['shocks'][2]==pytest.approx(.03-6*.02)
