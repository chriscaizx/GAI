from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


_CLASSES = ["Equity", "Government", "Credit", "Gold", "Commodities", "REITs", "Cash"]
_EQUITY_IDS = {"US", "CN", "GB", "EU", "JP", "DM", "EM"}
_REGION_OF = {
    "Equity": {"US", "CN", "GB", "EU", "JP", "DM", "EM"},
    "Government": {"UST", "GOV"},
}


def _class_of(i: int) -> str:
    if i < 7:
        return "Equity"
    if i < 9:
        return "Government"
    if i == 9:
        return "Credit"
    if i == 10:
        return "Gold"
    if i == 11:
        return "Commodities"
    if i == 12:
        return "REITs"
    return "Cash"


def _class_sleeves(p: dict) -> dict:
    classes = list(p.get("classes") or _CLASSES)
    risk = p.get("risk") or "Moderate"
    if risk == "Conservative":
        base = {"Equity": 0.15, "Government": 0.40, "Credit": 0.15, "Gold": 0.10,
                "Commodities": 0.0, "REITs": 0.05, "Cash": 0.15}
        eqs = 8.0 / 100.0; gcap = 0.20; crcap = 0.30
    elif risk == "Aggressive":
        base = {"Equity": 0.65, "Government": 0.10, "Credit": 0.05, "Gold": 0.05,
                "Commodities": 0.0, "REITs": 0.10, "Cash": 0.05}
        eqs = 0.22; gcap = 0.20; crcap = 0.30
    else:
        base = {"Equity": 0.40, "Government": 0.25, "Credit": 0.10, "Gold": 0.10,
                "Commodities": 0.0, "REITs": 0.05, "Cash": 0.10}
        eqs = 0.14; gcap = 0.20; crcap = 0.30
    if "Commodities" in classes:
        shift = 0.05
        src = base["Equity"] + base["Gold"]
        if src > 0:
            base["Equity"] -= shift * (base["Equity"] / src)
            base["Gold"] -= shift * (base["Gold"] / src)
        base["Commodities"] += shift
    weights = {c: base.get(c, 0.0) for c in classes}
    total = sum(weights.values())
    if total > 0:
        weights = {k: v / total for k, v in weights.items()}
    return {"weights": weights, "eq_sigma": eqs, "gold_cap": 0.20,
            "credit_cap": crcap, "single_risky": 0.55 if risk == "Aggressive"
            else (0.45 if risk == "Moderate" else 0.35),
            "eq_reit_cap": 0.85 if risk == "Aggressive" else
            (0.60 if risk == "Moderate" else 0.30),
            "gov_cap": gcap}


def _build_anchor(p: dict) -> np.ndarray:
    cls = _class_sleeves(p)
    w = np.zeros(14)
    eq_total = cls["weights"].get("Equity", 0.0)
    eq_split = {"US": 0.50, "CN": 0.10, "GB": 0.05, "EU": 0.15, "JP": 0.08,
                "DM": 0.05, "EM": 0.07}
    for k, v in eq_split.items():
        i = ["US", "CN", "GB", "EU", "JP", "DM", "EM"].index(k)
        w[i] = eq_total * v
    w[7] = cls["weights"].get("Government", 0.0) * 0.5
    w[8] = cls["weights"].get("Government", 0.0) * 0.5
    w[9] = cls["weights"].get("Credit", 0.0)
    w[10] = cls["weights"].get("Gold", 0.0)
    w[11] = cls["weights"].get("Commodities", 0.0)
    w[12] = cls["weights"].get("REITs", 0.0)
    w[13] = cls["weights"].get("Cash", 0.0)
    excluded = set(p.get("exclude") or [])
    if excluded:
        mask = np.ones(14)
        for i, cid in enumerate(["US", "CN", "GB", "EU", "JP", "DM", "EM"]):
            if cid in excluded:
                mask[i] = 0.0
        w[:7] *= mask[:7]
        if w[:7].sum():
            w[:7] *= eq_total/w[:7].sum()
    total = w.sum()
    if total > 0:
        w = w / total
    return w


def _bounds(p: dict) -> list:
    cls = _class_sleeves(p)
    excluded = set(p.get("exclude") or [])
    single = cls["single_risky"]
    b = []
    for i in range(14):
        lo = 0.0
        hi = 1.0
        cname = _class_of(i)
        if i < 7:
            cid = ["US", "CN", "GB", "EU", "JP", "DM", "EM"][i]
            if cid in excluded:
                hi = 0.0
            else:
                hi = min(1.0, single)
        elif cname == "Government":
            hi = 1.0
        elif cname == "REITs":
            hi = single
        elif cname == "Credit":
            hi = cls["credit_cap"]
        elif cname == "Gold":
            hi = cls["gold_cap"]
        elif cname == "Commodities":
            hi = 0.05
        b.append((lo, hi))
    return b


def _bounds_zero_non_classes(p: dict) -> list:
    b = _bounds(p)
    classes = set(p.get("classes") or _CLASSES)
    for i in range(14):
        cname = _class_of(i)
        if cname not in classes:
            b[i] = (0.0, 0.0)
    return b


def _group_matrix() -> np.ndarray:
    g = np.zeros((2, 14))
    g[0, :7] = 1.0
    g[0, 12] = 1.0
    g[1, 7] = 1.0
    g[1, 8] = 1.0
    return g


def _make_constraints(p, mu, cov, w_anchor, extra_return=None, extra_var=None):
    cls = _class_sleeves(p)
    bounds = _bounds_zero_non_classes(p)
    eq_reit_cap = cls["eq_reit_cap"]
    cons = []

    cons.append({"type": "eq", "fun": lambda w: w.sum() - 1.0,
                 "jac": lambda w: np.ones(14)})

    def eq_reit(w):
        return eq_reit_cap - w[:7].sum() - w[12]

    def eq_reit_j(w):
        j = np.zeros(14); j[:7] = -1.0; j[12] = -1.0; return j

    cons.append({"type": "ineq", "fun": eq_reit, "jac": eq_reit_j})

    if extra_return is not None:
        def ret_c(w):
            return float(w @ mu) - extra_return
        def ret_j(w):
            return mu
        cons.append({"type": "ineq", "fun": ret_c, "jac": ret_j})

    if extra_var is not None:
        def v_c(w):
            return extra_var - float(w @ cov @ w)
        def v_j(w):
            return -2.0 * (cov @ w)
        cons.append({"type": "ineq", "fun": v_c, "jac": v_j})

    return cons, bounds


def _feasible_basket(p, bounds):
    cls = _class_sleeves(p)
    classes = set(p.get("classes") or _CLASSES)
    # Sum of caps for non-equity classes
    non_equity_cap = 0.0
    for i in range(7, 14):
        if i != 12 and _class_of(i) in classes:
            non_equity_cap += bounds[i][1]
    # Equity group with eq+REIT cap
    eq_reit_cap = cls["eq_reit_cap"]
    eq_bounds_sum = sum(bounds[i][1] for i in range(7))
    reit_bound = bounds[12][1] if "REITs" in classes else 0.0
    group_sum = eq_bounds_sum + reit_bound
    equity_cap = min(eq_reit_cap, group_sum)
    return non_equity_cap + equity_cap >= 1.0 - 1e-12


def _solve(mu, cov, w0, objective, jac, cons, bounds, p):
    try:
        res = minimize(objective, w0, jac=jac, method="SLSQP",
                       bounds=bounds, constraints=cons,
                       options={"maxiter": 1000, "ftol": 1e-12})
    except Exception as e:
        raise ValueError(f"solver raised: {e}")
    if not res.success:
        raise ValueError(f"SLSQP failed: {res.message}")
    w = np.asarray(res.x, dtype=float)
    w = np.maximum(w,0)
    w /= w.sum()
    _verify(w, cov, bounds, mu, cons, p)
    return w


def _verify(w, cov, bounds, mu, cons, p):
    if not np.isfinite(w).all() or np.sqrt(max(0,w@cov@w)) > _class_sleeves(p)["eq_sigma"] + 1e-8:
        raise ValueError("Volatility cap")
    if abs(w.sum() - 1.0) > 1e-8:
        raise ValueError("verification: weights do not sum to 1")
    if (w < -1e-9).any():
        raise ValueError("verification: negative weight")
    for i in range(14):
        lo, hi = bounds[i]
        if w[i] < lo - 1e-8 or w[i] > hi + 1e-8:
            raise ValueError(f"verification: bound violated at {i}")
    for c in cons:
        if c["type"] == "eq":
            if abs(c["fun"](w)) > 1e-8:
                raise ValueError("verification: eq constraint violated")
        else:
            if c["fun"](w) < -1e-8:
                raise ValueError("verification: ineq constraint violated")


def _normalize(v):
    s = v.sum()
    if s <= 0:
        return np.full_like(v, 1.0 / len(v))
    return v / s


def _obj_to_anchor(w, anchor):
    return float(np.sum((w - anchor) ** 2))


def _jac_to_anchor(anchor):
    return lambda w: 2.0 * (w - anchor)


def _obj_var(cov):
    return lambda w: float(w @ cov @ w)


def _jac_var(cov):
    return lambda w: 2.0 * (cov @ w)


def _obj_neg_ret(mu):
    return lambda w: -float(w @ mu)


def _jac_neg_ret(mu):
    return lambda w: -mu


def allocation(p, mu, cov):
    mu = np.asarray(mu, dtype=float).reshape(-1)
    cov = np.asarray(cov, dtype=float)
    if mu.shape[0] != 14 or cov.shape != (14, 14):
        raise ValueError("mu/cov shape mismatch (need 14)")
    p = dict(p or {})
    if not p.get("classes") or not np.isfinite(cov).all() or not np.isfinite(mu).all() or not np.allclose(cov,cov.T) or np.linalg.eigvalsh(cov).min() < -1e-10:
        raise ValueError("Invalid inputs or covariance")
    anchor = _build_anchor(p)

    bounds = _bounds_zero_non_classes(p)
    if not _feasible_basket(p, bounds):
        raise ValueError("infeasible basket: caps cannot reach sum=1")

    cls = _class_sleeves(p)
    single = cls["single_risky"]

    cons, bounds = _make_constraints(p, mu, cov, anchor,
                                     extra_var=cls["eq_sigma"] ** 2)
    try:
        _verify(anchor, cov, bounds, mu, cons, p)
        return anchor
    except ValueError:
        pass
    w1 = _solve(mu, cov, anchor.copy(), lambda w: _obj_to_anchor(w, anchor),
                _jac_to_anchor(anchor), cons, bounds, p)
    return w1


def boundary(p, mu, cov, w, frontier=True):
    mu = np.asarray(mu, dtype=float).reshape(-1)
    cov = np.asarray(cov, dtype=float)
    if mu.shape[0] != 14 or cov.shape != (14, 14):
        raise ValueError("mu/cov shape mismatch (need 14)")
    p = dict(p or {})
    w = np.asarray(w, dtype=float).reshape(-1)
    if w.shape != (14,):
        raise ValueError("w shape mismatch")
    cls = _class_sleeves(p)
    single = cls["single_risky"]

    bounds = _bounds_zero_non_classes(p)
    if not _feasible_basket(p, bounds):
        raise ValueError("infeasible basket: caps cannot reach sum=1")

    anchor = w.copy()
    cons, bounds = _make_constraints(p, mu, cov, anchor,
                                     extra_var=cls["eq_sigma"] ** 2)

    if np.count_nonzero([b[1] for b in bounds]) == 1:
        return float(w@mu), [dict(vol=float(np.sqrt(w@cov@w)),ret=float(w@mu))]
    wmv = _solve(mu, cov, anchor, _obj_var(cov), _jac_var(cov), cons, bounds, p)
    r_minvar = float(wmv @ mu)

    w_max = _solve(mu, cov, wmv, _obj_neg_ret(mu), _jac_neg_ret(mu), cons, bounds, p)
    r_max = float(w_max @ mu)

    if r_max <= r_minvar + 1e-9 or not frontier:
        points = [{"vol": float(np.sqrt(max(wmv @ cov @ wmv, 0.0))),
                   "ret": r_minvar}]
        return float(r_max), points

    grid = np.linspace(r_minvar, r_max, 10)
    vol_minvar = float(np.sqrt(max(wmv @ cov @ wmv, 0.0)))
    points = [{"vol": vol_minvar, "ret": float(r_minvar)}]
    for r_target in grid[1:-1]:
        c2, b2 = _make_constraints(p, mu, cov, anchor,
                                   extra_return=float(r_target),
                                   extra_var=cls["eq_sigma"] ** 2)
        try:
            wi = _solve(mu, cov, wmv, _obj_var(cov), _jac_var(cov), c2, b2, p)
        except ValueError:
            continue
        vi = float(np.sqrt(max(wi @ cov @ wi, 0.0)))
        ri = float(wi @ mu)
        if ri >= r_minvar - 1e-9:
            points.append({"vol": vi, "ret": ri})
    vol_max = float(np.sqrt(max(w_max @ cov @ w_max, 0.0)))
    points.append({"vol": vol_max, "ret": r_max})
    return float(r_max), points
