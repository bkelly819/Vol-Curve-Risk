"""Signals, position sizing and net returns. Row t of any weight frame uses data to close t only."""
import numpy as np
import pandas as pd
from . import data as D

TARGET = 0.10
ANN = 252


def ewma_vol(ret, span=60, min_periods=60):
    v = ret.ewm(span=span, min_periods=min_periods).std() * np.sqrt(ANN)
    return v.clip(lower=0.5 * v.expanding().median())  # do not lever up into quiet spells


def rank_signal(x):
    """Cross-sectional rank, demeaned, with gross exposure of 1."""
    x = x.where(x.notna().sum(axis=1) >= 4)
    r = x.rank(axis=1)
    r = r.sub(r.mean(axis=1), axis=0)
    return r.div(r.abs().sum(axis=1), axis=0)


def grouped_rank(x, groups):
    return pd.concat([rank_signal(x[m]) for m in groups.values()], axis=1)


def signals(d):
    ret, carry = d["ret"], d["carry"]
    c = carry.rolling(21, min_periods=10).mean()
    c[D.COMMODITIES] = carry[D.COMMODITIES].rolling(252, min_periods=126).mean()
    macro = D.BONDS + D.FX + D.COMMODITIES
    vol = ewma_vol(ret)
    mom = ret.fillna(0).rolling(252).sum().where(ret.notna().rolling(252).sum() > 200)
    mom_skip = mom - ret.fillna(0).rolling(21).sum()
    trend = np.sign(mom[macro])
    return {
        "Macro carry": grouped_rank((c / vol)[macro], D.MACRO_GROUPS),
        "Macro trend": trend.div(trend.notna().sum(axis=1), axis=0),
        "Equity RV": grouped_rank((mom_skip / vol)[D.INDICES + D.SECTORS], D.EQUITY_GROUPS),
        "Volatility": np.sign(carry[D.VOL]).div(carry[D.VOL].notna().sum(axis=1), axis=0),
    }


def weekly(w):
    """Hold Wednesday's weights until the next Wednesday."""
    return w[w.index.dayofweek == 2].reindex(w.index, method="ffill", limit=6)


def held(w):
    """Signal at t trades at close t+1, so the first return earned is t+1 -> t+2."""
    return w.shift(2).fillna(0)


def gross_return(w, ret):
    return (held(w) * ret.reindex(columns=w.columns).fillna(0)).sum(axis=1)


def net_return(w, d, cost_mult=1.0):
    h, cols = held(w), w.columns
    cost, roll = d["cost"][cols].ffill(), d["roll"][cols]
    trades = h.diff().abs().fillna(0) + 2 * h.abs() * roll
    return gross_return(w, d["ret"]) - cost_mult * (trades * cost.fillna(0)).sum(axis=1)


def scale_to_target(w, ret):
    v = ewma_vol(gross_return(w, ret).where(lambda r: r.ne(0).cumsum() > 0), 126, 63)
    return w.mul(TARGET / v, axis=0)


def build(d):
    ret, vol = d["ret"], ewma_vol(d["ret"])
    sleeves = {}
    for name, s in signals(d).items():
        w = weekly((s / vol[s.columns]).fillna(0))
        sleeves[name] = weekly(scale_to_target(w, ret))
    total = sum(w.reindex(columns=D.UNIVERSE).fillna(0) for w in sleeves.values()) / len(sleeves)
    return sleeves, weekly(scale_to_target(total, ret)).fillna(0)


def inverted(d):
    """True when the held VIX contract is below the nearer one."""
    return d["carry"]["VIX"].ffill() > 0


def apply_overlay(w, d, cut=0.5):
    """Daily overlay: multiply every position by `cut` while the VIX curve is inverted."""
    return w.mul(np.where(inverted(d), cut, 1.0), axis=0)
