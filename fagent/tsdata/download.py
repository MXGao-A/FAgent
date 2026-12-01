"""Download Tushare tables into the Parquet store.

    python -m fagent.tsdata.download basics      # step 1: calendar, stock list, name changes
"""
from __future__ import annotations

import argparse

import pandas as pd

from . import store
from .client import TushareClient

START, END = "20100101", "20251231"


def basics(c: TushareClient) -> None:
    # 1. trading calendar of the Shanghai exchange (the same days for Shenzhen)
    cal = c.query("trade_cal", exchange="SSE", start_date=START, end_date=END,
                  fields="cal_date,is_open,pretrade_date")
    store.write(cal, "trade_cal")
    print(f"trade_cal: {len(cal)} days, {int(cal['is_open'].sum())} open")

    # 2. every stock ever listed: L = listed, D = delisted, P = paused listing. Without D the backtest only sees
    #    survivors and looks better than reality (survivorship bias).
    fields = "ts_code,symbol,name,market,exchange,list_status,list_date,delist_date"
    sb = pd.concat([c.query("stock_basic", list_status=s, fields=fields) for s in ("L", "D", "P")], ignore_index=True)
    store.write(sb, "stock_basic")
    print(f"stock_basic: {len(sb)} stocks ({sb['list_status'].value_counts().to_dict()})")

    # 3. name history: names starting with ST / *ST mark special treatment; we exclude those days from trading.
    nc = c.query_all("namechange", fields="ts_code,name,start_date,end_date,ann_date,change_reason")
    store.write(nc, "namechange")
    print(f"namechange: {len(nc)} rows")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent.tsdata.download")
    ap.add_argument("step", choices=["basics"])
    args = ap.parse_args(argv)
    c = TushareClient()
    {"basics": basics}[args.step](c)


if __name__ == "__main__":
    main()
