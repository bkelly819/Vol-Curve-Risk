import numpy as np
import pandas as pd
import pytest
from volcurve import data as D, stats, strategy as S


@pytest.fixture(scope="module")
def fake():
    """Random market with the same layout as the real data."""
    rng, cal = np.random.default_rng(0), pd.bdate_range("2004-01-01", periods=1100)
    frame = lambda x: pd.DataFrame(x, cal, D.UNIVERSE)
    shape = (len(cal), len(D.UNIVERSE))
    return {"ret": frame(rng.normal(0, .01, shape)), "carry": frame(rng.normal(0, .1, shape)),
            "cost": frame(np.full(shape, 1e-4)), "roll": frame(np.zeros(shape))}


def test_carry_sign_does_not_depend_on_which_contract_is_nearer():
    s = lambda x: pd.Series([float(x)])
    # Upward-sloping curve: 100 in March, 102 in June. A long position loses the roll.
    assert D.annualised_carry(s(102), s(100), s(20200600), s(20200300))[0] < 0
    assert D.annualised_carry(s(100), s(102), s(20200300), s(20200600))[0] < 0


def test_no_lookahead(fake):
    """Changing the future must not change past weights."""
    cut = 900
    _, w = S.build(fake)
    shocked = {k: v.copy() for k, v in fake.items()}
    shocked["ret"].iloc[cut + 1:] *= -5
    shocked["carry"].iloc[cut + 1:] *= -5
    _, w2 = S.build(shocked)
    pd.testing.assert_frame_equal(w.iloc[:cut + 1], w2.iloc[:cut + 1])
    assert not np.allclose(w.iloc[cut + 10:], w2.iloc[cut + 10:])


def test_execution_lag():
    i = pd.bdate_range("2020-01-01", periods=5)
    w = pd.DataFrame({"A": [1, 0, 0, 0, 0.]}, i)
    r = pd.DataFrame({"A": [1, 2, 3, 4, 5.]}, i)
    assert S.gross_return(w, r).tolist() == [0, 0, 3, 0, 0]


def test_costs_only_reduce_returns(fake):
    _, w = S.build(fake)
    assert (S.net_return(w, fake) <= S.gross_return(w, fake["ret"]) + 1e-15).all()


def test_rank_signal_is_dollar_neutral():
    s = S.rank_signal(pd.DataFrame(np.random.default_rng(1).normal(size=(5, 8))))
    assert np.allclose(s.sum(axis=1), 0) and np.allclose(s.abs().sum(axis=1), 1)


def test_placebo_finds_a_planted_signal():
    rng = np.random.default_rng(2)
    bad = np.repeat(rng.random(150) < .2, 10)
    r = rng.normal(np.where(bad, -.004, .001), .01)
    assert stats.placebo(r, np.where(bad, .5, 1))[2] < .05
