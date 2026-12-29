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
START, END = "2004-01-01", "2024-03-27"


def _months(contract: pd.Series) -> pd.Series:
    """YYYYMM00 contract code -> month count."""
    c = contract // 100
    return (c // 100) * 12 + c % 100


def annualised_carry(price, near_or_far, price_contract, carry_contract):
    """Roll yield per year. Positive when the curve slopes down (long earns the roll)."""
    years = (_months(carry_contract) - _months(price_contract)) / 12
    return (price - near_or_far) / price.abs() / years.where(years != 0)


def load(root):
    root = Path(root)
    cal = pd.bdate_range(START, END)
    cfg = pd.read_csv(root / "csvconfig/instrumentconfig.csv", index_col=0)
    spread = pd.read_csv(root / "csvconfig/spreadcosts.csv", index_col=0)["SpreadCost"]
    out = {k: {} for k in ("ret", "carry", "cost", "roll")}
    for name in UNIVERSE:
        adj = pd.read_csv(root / f"adjusted_prices_csv/{name}.csv", index_col=0, parse_dates=True)["price"]
        m = pd.read_csv(root / f"multiple_prices_csv/{name}.csv", index_col=0, parse_dates=True)
        day = lambda s: s.dropna().groupby(s.dropna().index.normalize()).last()
        adj, px, contract = day(adj), day(m.PRICE), day(m.PRICE_CONTRACT)
        both = m.dropna(subset=["PRICE", "CARRY", "PRICE_CONTRACT", "CARRY_CONTRACT"])
        both = both.groupby(both.index.normalize()).last()
        carry = annualised_carry(both.PRICE, both.CARRY, both.PRICE_CONTRACT, both.CARRY_CONTRACT)
        fill = lambda s: s.reindex(cal, method="ffill", limit=5)
        adj, px, contract = fill(adj), fill(px), fill(contract)
        out["ret"][name] = adj.diff() / px.shift(1).abs()
        out["carry"][name] = fill(carry)
        point_cost = spread[name] + cfg.PerBlock[name] / cfg.Pointsize[name]
        out["cost"][name] = point_cost / px.abs()
        out["roll"][name] = (contract.diff().fillna(0) != 0).astype(float)
    return {k: pd.DataFrame(v) for k, v in out.items()}
