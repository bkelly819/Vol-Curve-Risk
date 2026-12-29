"""Performance statistics and the two tests used for H3."""
import numpy as np
import pandas as pd
import statsmodels.api as sm


def sharpe(r):
    return float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(252))


def summary(r, market=None):
    eq = (1 + r).cumprod()
    out = {"ann_return": r.mean() * 252, "ann_vol": r.std() * 252 ** .5, "sharpe": sharpe(r),
           "max_drawdown": (eq / eq.cummax().clip(lower=1) - 1).min(), "monthly_skew": r.resample("ME").sum().skew(),
           "worst_day": r.min()}
    out["t_stat"] = sm.OLS(r, np.ones(len(r))).fit(cov_type="HAC", cov_kwds={"maxlags": 21}).tvalues.iloc[0]
    if market is not None:
        f = sm.OLS(r, sm.add_constant(market)).fit(cov_type="HAC", cov_kwds={"maxlags": 21})
        out |= {"spx_beta": f.params.iloc[1], "alpha": f.params.iloc[0] * 252, "alpha_t": f.tvalues.iloc[0]}
    return {k: float(v) for k, v in out.items()}


def block_index(n, rng, mean_block=21):
    """Stationary bootstrap index (Politis and Romano, 1994)."""
    new = rng.random(n) < 1 / mean_block
    new[0] = True
    start = np.flatnonzero(new)
    base = rng.integers(0, n, len(start))
    grp = np.cumsum(new) - 1
    return (base[grp] + np.arange(n) - start[grp]) % n


def bootstrap(a, b=None, n=5000, seed=7):
    """Draws of Sharpe(a), or of Sharpe(a) - Sharpe(b) with the pairing kept."""
    rng, a = np.random.default_rng(seed), np.asarray(a)
    b = None if b is None else np.asarray(b)
    draws = np.empty(n)
    for i in range(n):
        j = block_index(len(a), rng)
        draws[i] = sharpe(a[j]) - (0 if b is None else sharpe(b[j]))
    return draws


def placebo(r, multiplier, min_shift=63):
    """Sharpe change from the true overlay against every circular time shift of it.

    Applied to returns, so the true and shifted overlays are treated alike.
    """
    r, m = np.asarray(r), np.asarray(multiplier)
    base = sharpe(r)
    fake = np.array([sharpe(r * np.roll(m, k)) - base for k in range(min_shift, len(r) - min_shift)])
    true = sharpe(r * m) - base
    return true, fake, float((1 + (fake >= true).sum()) / (1 + len(fake)))
