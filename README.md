# Does the VIX curve tell you when to cut risk?

A test of one popular risk rule on a diversified futures book: 65 contracts across rates, FX, commodities, equity indices, US sectors and volatility, 2007 to March 2024.

**Answer: not after costs.** Halving risk while the VIX futures curve is inverted lifted the full-period Sharpe ratio from 0.67 to 0.71 before costs. The extra trading took it from 0.39 to 0.36 after costs. In the holdout period the rule failed both pre-set tests.

## Results (net of costs)

| | Sharpe 2007-15 | Sharpe 2016-24 (holdout) | Sharpe, full | Max drawdown, full |
|---|---|---|---|---|
| Macro carry | 0.26 | -0.20 | 0.04 | -43% |
| Macro trend | 1.24 | 0.15 | 0.73 | -34% |
| Equity RV | -0.23 | 0.10 | -0.07 | -43% |
| Volatility | 0.46 | -0.05 | 0.20 | -44% |
| Combined | 0.78 | -0.03 | 0.39 | -37% |
| Combined + overlay | 0.76 | -0.05 | 0.36 | -37% |

| Hypothesis | Verdict |
|---|---|
| H1: every sleeve earns a positive net Sharpe | Not supported. Equity RV lost money in development; carry and volatility lost money in the holdout |
| H2: the combination beats the average sleeve | Mixed. 0.78 against 0.43 in development, -0.03 against 0.00 in the holdout |
| H3: the VIX curve overlay improves the book | Not supported. Holdout Sharpe change -0.02, 90% interval -0.14 to +0.10, p = 0.59 (bootstrap) and 0.29 (placebo) |

## What the study shows

- **The signal points the right way, but not reliably.** The book's Sharpe was 0.48 with a normal curve and 0.01 with an inverted one. That gap is not significant against time-shifted copies of the signal (full-period placebo p = 0.19).
- **Costs decide it.** The overlay switches about 14 times a year, which raised costs from 3.0% to 3.3% a year.
- **The base strategies faded.** The book's net Sharpe fell from 0.78 to -0.03. Nothing was re-tuned in response.
- **The book is sensitive to costs.** The full-period Sharpe is 0.67 with no costs, 0.39 as modelled and 0.10 if costs double.

## Method

The hypotheses, signals, parameters and pass marks were written in [RESEARCH_PLAN.md](RESEARCH_PLAN.md) before any strategy return was computed. The data fixes made afterwards, before results were seen, are listed there as amendments.

- Four sleeves: macro carry, macro trend, equity index and sector relative value, and VIX/V2X curve carry.
- Inverse-volatility sizing, weekly rebalancing, 10% volatility target.
- A signal at close *t* trades at close *t+1* and first earns the *t+2* return.
- Costs cover half-spread and commission on each trade, plus two trades at every roll.
- Significance comes from a paired stationary bootstrap, and a placebo that slides the signal through time.

## Data problems found and fixed

- The archive's back-adjusted prices contain false jumps where a roll used a stale quote. US-DISCRETE appears to fall 16% on 2022-06-10; the held contract fell 3.6%. Returns are rebuilt contract by contract.
- The 23:00 daily bar is a close in early years but tracks the session open later. Hourly snapshots are used where they exist.
- US sector quotes before July 2012 contain bad prints and are excluded.

## Limitations

- Spreads are recent estimates applied to the whole history, so early costs are probably understated.
- The contract list was chosen from an archive of markets that still trade, which favours survivors.
- Equity relative value uses index and sector futures, not single stocks. The volatility sleeve uses futures, not options.
- Closing times differ by market, and currency effects on foreign P&L are ignored.
- The curve is inverted on only about 19% of days, in a limited number of episodes, so the tests have modest power.

**Next step:** test a slower overlay (a switching band, or a weekly check) as a new hypothesis on data after March 2024. Tuning it on this sample would use up the holdout.

## Run it

```bash
pip install -r requirements.txt
./get_data.sh        # about 700 MB
python run.py        # writes results/
pytest
```

| File | Purpose |
|---|---|
| `volcurve/data.py` | Loading, contract-level returns, carry, costs |
| `volcurve/strategy.py` | Signals, sizing, overlay, net returns |
| `volcurve/stats.py` | Performance, bootstrap, placebo |
| `tests/` | Look-ahead, execution lag, carry sign, costs, planted signal |

## Credits

Prices come from [pysystemtrade](https://github.com/robcarver17/pysystemtrade) by Rob Carver (GPL-3.0) and are downloaded, not redistributed. The code and write-up were developed with AI assistance (Claude).

This is a research exercise with hypothetical, backtested results. It is not investment advice or an offer of any product.
