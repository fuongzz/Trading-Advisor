from __future__ import annotations

import pandas as pd


class VnstockDataClient:
    """Sponsored Vnstock Unified UI boundary.

    Imports are lazy so domain tests do not require credentials or network access.
    """

    def list_vn100(self) -> pd.DataFrame:
        from vnstock_data import Reference

        return Reference().equity.list_by_group("VN100")

    def equity_ohlcv(
        self,
        symbol: str,
        start: str,
        end: str,
        interval: str = "1D",
    ) -> pd.DataFrame:
        from vnstock_data import Market

        return Market().equity(symbol.upper()).ohlcv(
            start=start,
            end=end,
            interval=interval,
        )

