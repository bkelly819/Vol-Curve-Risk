"""Load futures prices, curves and costs from the pysystemtrade archive."""
from pathlib import Path
import numpy as np
import pandas as pd

BONDS = "US2 US5 US10 US20 GILT BUND BOBL SHATZ JGB BTP CAD10".split()
FX = "AUD CAD CHF EUR GBP JPY MXP NOK NZD SEK".split()
COMMODITIES = ("CRUDE_W BRENT_W HEATOIL GASOILINE GAS_US GOLD SILVER PLAT COPPER CORN WHEAT "
               "SOYBEAN SOYMEAL SOYOIL SUGAR11 COFFEE COCOA COTTON2 LIVECOW LEANHOG").split()
INDICES = "SP500 NASDAQ SP400 FTSE100 DAX CAC IBEX_mini AEX SMI HANG NIKKEI SGX".split()
SECTORS = ("US-MATERIAL US-DISCRETE US-FINANCE US-STAPLES US-UTILS US-TECH US-HEALTH US-ENERGY "
           "US-INDUSTRY US-REALESTATE").split()
VOL = ["VIX", "V2X"]
MACRO_GROUPS = {"bonds": BONDS, "fx": FX, "commodities": COMMODITIES}
EQUITY_GROUPS = {"indices": INDICES, "sectors": SECTORS}
UNIVERSE = BONDS + FX + COMMODITIES + INDICES + SECTORS + VOL
SECTOR_START = "2012-07-01"  # earlier sector quotes contain bad prints
START, END = "2004-01-01", "2024-03-27"


def _months(contract: pd.Series) -> pd.Series:
    """YYYYMM00 contract code -> month count."""
    c = contract // 100
    return (c // 100) * 12 + c % 100


def annualised_carry(price, near_or_far, price_contract, carry_contract):
    """Roll yield per year. Positive when the curve slopes down (long earns the roll)."""
    years = (_months(carry_contract) - _months(price_contract)) / 12
    return (price - near_or_far) / price.abs() / years.where(years != 0)


def daily_rows(df):
    """Last row per column per day, preferring hourly snapshots to the 23:00 bar.

    The archive's 23:00 bar is a close in the early years but tracks the session open in later ones.
    """
    df = df.sort_index()
    bar = (df.index.hour == 23) & (df.index.minute == 0) & (df.index.second == 0)
    by_day = lambda x: x.groupby(x.index.normalize()).last()
    return by_day(df[~bar]).combine_first(by_day(df[bar]))


def contract_returns(m):
    """Point change of the contract held overnight, so no return is ever taken across two contracts.

    Returns (daily change, held price, held contract, days with no clean quote for the held contract).
    """
    long = []
    for rank, col in enumerate(("PRICE", "CARRY", "FORWARD")):
        x = m[[col, f"{col}_CONTRACT"]].dropna()
        for contract, g in x.groupby(f"{col}_CONTRACT"):
            q = daily_rows(g[[col]])[col]
            long.append(pd.DataFrame({"day": q.index, "contract": contract, "rank": rank, "p": q.values}))
    quotes = pd.concat(long).sort_values("rank").drop_duplicates(["day", "contract"])
    quotes = quotes.set_index(["day", "contract"])["p"]
    held = daily_rows(m.dropna(subset=["PRICE", "PRICE_CONTRACT"])[["PRICE_CONTRACT"]])["PRICE_CONTRACT"]
    at = lambda days, contracts: quotes.reindex(pd.MultiIndex.from_arrays([days, contracts])).to_numpy()
    days, prev, c = held.index[1:], held.index[:-1], held.to_numpy()
    old = at(days, c[:-1]) - at(prev, c[:-1])
    new = at(days, c[1:]) - at(prev, c[1:])
    change = pd.Series(np.where(np.isnan(old), new, old), days)
    return change, pd.Series(at(held.index, c), held.index), held, int(change.isna().sum())


def load(root):
    root = Path(root)
    cal = pd.bdate_range(START, END)
    cfg = pd.read_csv(root / "csvconfig/instrumentconfig.csv", index_col=0)
    spread = pd.read_csv(root / "csvconfig/spreadcosts.csv", index_col=0)["SpreadCost"]
    out = {k: {} for k in ("ret", "carry", "cost", "roll")}
    for name in UNIVERSE:
        m = pd.read_csv(root / f"multiple_prices_csv/{name}.csv", index_col=0, parse_dates=True)
        change, px, contract, _ = contract_returns(m)
        both = daily_rows(m.dropna(subset=["PRICE", "CARRY", "PRICE_CONTRACT", "CARRY_CONTRACT"]))
        carry = annualised_carry(both.PRICE, both.CARRY, both.PRICE_CONTRACT, both.CARRY_CONTRACT)
        fill = lambda s: s.reindex(cal, method="ffill", limit=5)
        ret = (change / px.shift(1).abs()).fillna(0)
        if name in SECTORS:
            ret = ret.loc[SECTOR_START:]
        px, contract = fill(px), fill(contract)
        # Weekend sessions fall on the next business day.
        ret = ret.groupby(cal[np.minimum(cal.searchsorted(ret.index), len(cal) - 1)]).sum()[lambda x: x.index < END]
        out["ret"][name] = ret.reindex(cal).fillna(0).where((cal >= ret.index[0]) & px.notna())
        out["carry"][name] = fill(carry)
        point_cost = spread[name] + cfg.PerBlock[name] / cfg.Pointsize[name]
        out["cost"][name] = point_cost / px.abs()
        out["roll"][name] = (contract.diff().fillna(0) != 0).astype(float)
    return {k: pd.DataFrame(v) for k, v in out.items()}
