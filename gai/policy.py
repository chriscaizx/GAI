import numpy as np
from sklearn.covariance import LedoitWolf
from gai.optimizer import allocation, _solve, _make_constraints, _class_sleeves


def estimate(R, estimator='shrink'):
    R = np.asarray(R, dtype=float)
    if R.ndim != 2 or R.shape[0] < 36:
        raise ValueError("need >=36 monthly rows")
    R = R[-36:]
    mask = np.isfinite(R).all(axis=1)
    R = R[mask]
    if R.shape[0] < 36:
        raise ValueError("need >=36 finite rows")
    n = R.shape[1]
    mu_ann = np.zeros(n)
    cov_ann = np.zeros((n, n))
    std = R.std(axis=0)
    nonconst = std > 1e-12
    if nonconst.any():
        lw = LedoitWolf().fit(R[:, nonconst])
        cov_sub = lw.covariance_ * 12.0
    else:
        cov_sub = np.zeros((0, 0))
    idx = np.where(nonconst)[0]
    cov_ann[np.ix_(idx, idx)] = cov_sub
    mu_hist = R.mean(axis=0) * 12.0
    if estimator == 'mean':
        mu_ann = mu_hist
    else:
        risky = np.arange(n - 1) if n > 1 else np.array([], dtype=int)
        cash = n - 1
        if risky.size:
            rmed = np.median(mu_hist[risky])
            mu_ann[risky] = 0.5 * mu_hist[risky] + 0.5 * rmed
            mu_ann[risky] = np.clip(mu_ann[risky], -0.2, 0.25)
        mu_ann[cash] = mu_hist[cash]
    return mu_ann, cov_ann


def select(p, R):
    mu, cov = estimate(R,p.get('estimator','shrink'))
    n = len(mu)
    strategic = allocation(p, mu, cov)
    method = p.get('method', 'strategic')
    if method != 'goal' and method != 'tactical':
        return strategic
    if method == 'goal':
        target = p['target']
        def fn(w):
            d = w - strategic
            shortfall = max(target - w @ mu, 0.0)
            return 0.5 * d @ d + 40.0 * shortfall * shortfall
        def jac(w):
            d = w - strategic
            shortfall = max(target - w @ mu, 0.0)
            return d + 40.0 * 2.0 * shortfall * (-mu)
        cons, bounds = _make_constraints(p, mu, cov, strategic,
                                          extra_var=_class_sleeves(p)['eq_sigma'] ** 2)
        return _solve(mu, cov, strategic, fn, jac, cons, bounds, p)
    return tactical(p,R,mu,cov,strategic)

def tactical(p, R, mu, cov, strategic):
    import numpy as np
    try:
        n = len(strategic)
        risky = n - 1
        if risky < 2 or R is None or len(R) < 7:
            return strategic.copy()
        held = np.array([strategic[i] > 0 for i in range(risky)])
        if held.sum() < 2:
            return strategic.copy()
        Rr = np.asarray(R)[-6:, :risky]
        mom = np.prod(1.0 + Rr, axis=0) - 1.0
        mom_held = mom[held]
        if max(mom_held)<=0: return strategic.copy()
        mom_center = mom_held - mom_held.mean()
        direction = np.zeros(n)
        direction[:risky][held] = mom_center
        if np.allclose(direction, 0):
            return strategic.copy()
        cons, bounds = _make_constraints(p, mu, cov, strategic, extra_var=_class_sleeves(p)['eq_sigma']**2)
        lo_s = strategic - 0.02
        hi_s = strategic + 0.02
        new_bounds = []
        for i in range(n):
            bl, bh = bounds[i]
            if i == risky or strategic[i] <= 0:
                new_bounds.append((strategic[i], strategic[i]))
            else:
                new_bounds.append((max(bl, lo_s[i]), min(bh, hi_s[i])))
        target = strategic + direction
        def fn(x):
            d = x - target
            return 0.5 * np.dot(d, d)
        def jac(x):
            return x - target
        return _solve(mu, cov, strategic, fn, jac, cons, new_bounds, p)
    except ValueError:
        return strategic.copy()
