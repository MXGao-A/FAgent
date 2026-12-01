"""Point-in-time A-share data from Tushare Pro, stored as Parquet files on the user's machine.

    python -m fagent.tsdata.download basics          # trade calendar, stock list (incl. delisted), name changes (ST)

Data live under $FAGENT_DATA (default ~/fagent_data). The Tushare token is read from the environment variable
TUSHARE_TOKEN and is never written to disk or printed.
"""
