"""Run the full study: python run.py [path to pysystemtrade/data/futures]"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from volcurve import data as D, stats, strategy as S

PERIODS = {"development": ("2007-01-01", "2015-12-31"), "holdout": ("2016-01-01", D.END),
           "full": ("2007-01-01", D.END)}


def main(root="data/pysystemtrade/data/futures", out="results"):
    d = D.load(root)
    sleeves, total = S.build(d)
    overlay = S.apply_overlay(total, d)
    r = pd.DataFrame({k: S.net_return(w, d) for k, w in sleeves.items()})
    r["Combined"] = S.net_return(total, d)
    r["Combined + overlay"] = S.net_return(overlay, d)
    r = r.loc["2007":]
    market = d["ret"]["SP500"].fillna(0)
    inv = S.held(S.inverted(d).astype(float).to_frame())["VIX"]
    mult = 1 - 0.5 * inv

    res = {"performance": {}, "h3": {}, "costs": {}, "state": {}}
    for p, (a, b) in PERIODS.items():
        x = r.loc[a:b]
        res["performance"][p] = {k: stats.summary(x[k], market.loc[a:b]) for k in x}
        diff = stats.bootstrap(x["Combined + overlay"], x["Combined"])
        true, fake, pval = stats.placebo(x["Combined"], mult.loc[a:b])
        res["h3"][p] = {
            "sharpe_change": stats.sharpe(x["Combined + overlay"]) - stats.sharpe(x["Combined"]),
            "ci90": np.quantile(diff, [.05, .95]).tolist(), "p_bootstrap": float((diff <= 0).mean()),
            "placebo_hist": [x.tolist() for x in np.histogram(fake, bins=24)], "p_placebo": pval, "placebo_change": true, "n_placebo": len(fake)}
        res["performance"][p]["Combined"]["sharpe_ci90"] = np.quantile(
            stats.bootstrap(x["Combined"]), [.05, .95]).tolist()
        s = inv.loc[a:b] > 0
        res["state"][p] = {"share_inverted": float(s.mean()), "by_sleeve": {
            k: {"normal": stats.sharpe(x[k][~s]), "inverted": stats.sharpe(x[k][s]),
                "vol_normal": float(x[k][~s].std() * 252 ** .5), "vol_inverted": float(x[k][s].std() * 252 ** .5)}
            for k in x if k != "Combined + overlay"}}
        res["costs"][p] = {str(m): stats.sharpe(S.net_return(total, d, m).loc[a:b]) for m in (0, 1, 2, 3)}
    g = {k: S.gross_return(w, d["ret"]).loc["2007":] for k, w in (("Combined", total), ("Combined + overlay", overlay))}
    res["gross_vs_net"] = {k: {"gross_sharpe": stats.sharpe(v), "net_sharpe": stats.sharpe(r[k]),
                               "cost_per_year": float((v - r[k]).mean() * 252)} for k, v in g.items()}
    res["correlation"] = r[list(sleeves)].corr().round(4).to_dict()
    res["turnover_per_year"] = float(S.held(total).diff().abs().sum(axis=1).loc["2007":].mean() * 252)
    res["cost_per_year"] = float((S.gross_return(total, d["ret"]) - r["Combined"]).loc["2007":].mean() * 252)
    Path(out).mkdir(exist_ok=True)
    Path(out, "results.json").write_text(json.dumps(res, indent=1))
    r.round(8).to_csv(Path(out, "daily_returns.csv"), index_label="date")
    for p in res["performance"]:
        print(f"\n{p}\n", pd.DataFrame(res["performance"][p]).T.drop(columns="sharpe_ci90").astype(float).round(3).to_string())
        print({k: v for k, v in res["h3"][p].items() if k != "placebo_hist"})
    return res


if __name__ == "__main__":
    main(*sys.argv[1:2])
