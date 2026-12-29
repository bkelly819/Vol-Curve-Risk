# Research plan

Written before any strategy return was computed. Later departures go under "Amendments".

## Question
Does the slope of the VIX futures curve say when to cut risk in a diversified futures book, beyond what ordinary volatility targeting already does?

## Hypotheses
- **H1** Four simple sleeves each earn a positive net Sharpe ratio.
- **H2** The equal-risk combination has a higher Sharpe ratio than the average sleeve.
- **H3** (main test) Halving risk when the VIX curve is inverted raises the combined book's net Sharpe ratio.

## Sleeves
| Sleeve | Universe | Signal |
|---|---|---|
| Macro carry | 11 bond, 10 FX, 20 commodity futures | Rank on annualised roll yield within each group, long/short |
| Macro trend | Same | Sign of trailing 252-day return |
| Equity RV | 12 country/index and 10 US sector futures | Rank on 12-1 month momentum within each group, long/short |
| Volatility | VIX and V2X futures | Short when the held contract is above the nearer one, long when below |

Carry is smoothed over 21 days, and over 252 days for commodities, to remove seasonality.

## Construction
- Inverse-volatility position sizes (60-day EWMA), weekly rebalance on Wednesday.
- Each sleeve is scaled to 10% volatility, combined at equal risk, and rescaled to 10%.
- A signal seen at close *t* trades at close *t+1* and first earns the return to *t+2*.
- Costs: half-spread plus commission on every trade, and two trades at each roll.

## Evaluation
- Development: 2007-01 to 2015-12. Holdout: 2016-01 to 2024-03.
- No parameter is tuned on either period. Values above are conventional ones.
- H3 is judged on the holdout by (a) a paired block bootstrap of the Sharpe difference and (b) a placebo that shifts the curve signal in time. H3 is supported only if both one-sided p-values are below 0.05.

## Amendments (data only, made before any strategy result was seen)
1. Returns are rebuilt contract by contract from the raw quotes. The archive's back-adjusted series has false jumps where a roll used a stale quote (for example US-DISCRETE on 2022-06-10).
2. Hourly snapshots are preferred to the archive's 23:00 daily bar, which tracks the session open rather than the close in later years.
3. US sector futures enter in July 2012, because earlier quotes contain bad prints.
