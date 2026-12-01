"""A thin Tushare Pro client: token from the environment, a rate limit, retries, and paging."""
from __future__ import annotations

import os
import time
from collections import deque

import pandas as pd


class TushareClient:
    def __init__(self, calls_per_minute: int = 450, retries: int = 5):
        token = os.environ.get("TUSHARE_TOKEN")
        if not token:
            raise SystemExit("set the environment variable TUSHARE_TOKEN first (never put the token in code or git)")
        import tushare as ts
        self.pro = ts.pro_api(token)
        self.calls_per_minute = calls_per_minute
        self.retries = retries
        self._calls: deque[float] = deque()          # times of the calls in the last 60 seconds

    def _wait(self) -> None:
        """Sleep just long enough to stay under ``calls_per_minute``."""
        now = time.monotonic()
        while self._calls and now - self._calls[0] > 60:
            self._calls.popleft()
        if len(self._calls) >= self.calls_per_minute:
            time.sleep(60 - (now - self._calls[0]) + 0.05)
        self._calls.append(time.monotonic())

    def query(self, api: str, **params) -> pd.DataFrame:
        """One call with retries (network errors and Tushare's rate-limit replies are retried with back-off)."""
        for attempt in range(self.retries):
            self._wait()
            try:
                df = self.pro.query(api, **params)
                return df if df is not None else pd.DataFrame()
            except Exception as e:                    # noqa: BLE001  (tushare raises plain Exceptions)
                if attempt == self.retries - 1:
                    raise RuntimeError(f"{api}({params}) failed: {e}") from e
                time.sleep(2 ** attempt)
        return pd.DataFrame()

    def query_all(self, api: str, page: int = 5000, **params) -> pd.DataFrame:
        """Page through an API that caps rows per call (``limit``/``offset``) until a short page comes back."""
        parts, offset = [], 0
        while True:
            df = self.query(api, limit=page, offset=offset, **params)
            parts.append(df)
            if len(df) < page:
                break
            offset += page
        return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
