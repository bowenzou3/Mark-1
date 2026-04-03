import time
from pathlib import Path

import requests
import pandas as pd
from typing import Dict, Optional

try:
    from kalshi_python import Configuration, KalshiClient
except ImportError:  # pragma: no cover - optional dependency
    Configuration = None
    KalshiClient = None

class KalshiDataCollector:
    """Kalshi market data access with public data fallback."""

    PUBLIC_BASE = "https://api.elections.kalshi.com/trade-api/v2"

    def __init__(self, config):
        self.config = config
        self.client = None
        self.session = requests.Session()
        self._init_authenticated_client()

    def _init_authenticated_client(self):
        """Initialize the authenticated client when credentials are present."""
        try:
            if not Configuration or not KalshiClient:
                return
            if not self.config.KALSHI_API_KEY_ID:
                return
            key_path = Path(self.config.KALSHI_PRIVATE_KEY_PATH)
            if not key_path.exists():
                return
            base = self.config.KALSHI_DEMO_URL if self.config.USE_KALSHI_DEMO else self.config.KALSHI_BASE_URL
            cfg = Configuration(host=base)
            with key_path.open("r", encoding="utf-8") as f:
                cfg.private_key_pem = f.read()
            cfg.api_key_id = self.config.KALSHI_API_KEY_ID
            self.client = KalshiClient(cfg)
        except Exception as e:
            print(f"[Kalshi] Auth failed (public endpoints still available): {e}")
            self.client = None

    def _get(self, path: str, params: Optional[dict] = None) -> dict:
        response = self.session.get(
            f"{self.PUBLIC_BASE}{path}",
            params=params,
            timeout=self.config.REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _to_float(value, default: float = 0.0) -> float:
        try:
            if value in (None, ""):
                return default
            return float(value)
        except (TypeError, ValueError):
            return default

    # ── PUBLIC DATA (No Auth Required) ──────────────────────────

    def get_series_info(self, series_ticker: str) -> dict:
        """Fetch metadata about a market series."""
        return self._get(f"/series/{series_ticker}").get("series", {})

    def get_all_open_markets(self, series_ticker: Optional[str] = None, status: str = "open") -> pd.DataFrame:
        """Fetch paginated market snapshots and derive tradable fields."""
        params = {"status": status, "limit": 200}
        if series_ticker:
            params["series_ticker"] = series_ticker

        all_markets = []
        cursor = None

        while True:
            if cursor:
                params["cursor"] = cursor
            data = self._get("/markets", params=params)
            markets = data.get("markets", [])
            if not markets:
                break
            all_markets.extend(markets)
            cursor = data.get("cursor", "")
            if not cursor:
                break

        df = pd.DataFrame(all_markets)
        if not df.empty:
            for column in [
                "yes_bid_dollars",
                "yes_ask_dollars",
                "no_bid_dollars",
                "no_ask_dollars",
                "volume",
                "open_interest",
            ]:
                if column in df.columns:
                    df[column] = pd.to_numeric(df[column], errors="coerce")
            df["yes_bid_dollars"] = df.get("yes_bid_dollars", pd.Series(dtype=float)).fillna(0.0)
            df["yes_ask_dollars"] = df.get("yes_ask_dollars", pd.Series(dtype=float)).fillna(0.0)
            df["volume"] = df.get("volume", pd.Series(dtype=float)).fillna(0.0)
            df["implied_prob_yes"] = df["yes_bid_dollars"]
            df["implied_prob_no"] = 1.0 - df["implied_prob_yes"]
            df["spread"] = df["yes_ask_dollars"] - df["yes_bid_dollars"]
            df["mid_price"] = (df["yes_bid_dollars"] + df["yes_ask_dollars"]) / 2.0
            df["liquidity_score"] = df["volume"] / df["spread"].clip(lower=0.01)
        return df

    def get_orderbook(self, market_ticker: str) -> dict:
        """Fetch orderbook depth summary for a single market."""
        data = self._get(f"/markets/{market_ticker}/orderbook")
        orderbook = data.get("orderbook_fp", {})

        yes_bids = [
            (self._to_float(price), self._to_float(quantity))
            for price, quantity in orderbook.get("yes_dollars", [])
        ]
        no_bids = [
            (self._to_float(price), self._to_float(quantity))
            for price, quantity in orderbook.get("no_dollars", [])
        ]
        return {
            "yes_bids": yes_bids,
            "no_bids": no_bids,
            "yes_depth": sum(quantity for _, quantity in yes_bids),
            "no_depth": sum(quantity for _, quantity in no_bids),
        }

    def get_trade_history(self, market_ticker: str, limit: int = 1000) -> pd.DataFrame:
        """Fetch recent trades for a market."""
        all_trades = []
        cursor = None
        remaining = limit

        while remaining > 0:
            params = {"ticker": market_ticker, "limit": min(remaining, 1000)}
            if cursor:
                params["cursor"] = cursor
            data = self._get("/markets/trades", params=params)
            trades = data.get("trades", [])
            if not trades:
                break
            all_trades.extend(trades)
            remaining -= len(trades)
            cursor = data.get("cursor", "")
            if not cursor:
                break

        return pd.DataFrame(all_trades)

    def get_market_candlesticks(self, series_ticker: str, market_ticker: str, period: int = 60) -> pd.DataFrame:
        """Fetch OHLCV candlestick data for a market."""
        params = {"series_ticker": series_ticker, "period_interval": period}
        candles = self._get(f"/markets/{market_ticker}/candlesticks", params=params).get("candlesticks", [])
        frame = pd.DataFrame(candles)
        if not frame.empty and "end_period_ts" in frame.columns:
            frame["end_period_ts"] = pd.to_datetime(frame["end_period_ts"], utc=True, errors="coerce")
        return frame

    # ── SNAPSHOT: Full Market State ─────────────────────────────

    def snapshot_all_watched_series(self) -> Dict[str, pd.DataFrame]:
        """Collect watched series and enrich each market with orderbook depth."""
        snapshots = {}
        for series in self.config.KALSHI_SERIES_WATCHLIST:
            try:
                df = self.get_all_open_markets(series_ticker=series)
                if not df.empty:
                    for idx, row in df.iterrows():
                        ob = self.get_orderbook(row["ticker"])
                        df.at[idx, "yes_depth"] = ob["yes_depth"]
                        df.at[idx, "no_depth"] = ob["no_depth"]
                        df.at[idx, "depth_ratio"] = (
                            ob["yes_depth"] / max(ob["no_depth"], 1)
                        )
                        time.sleep(0.05)
                snapshots[series] = df
            except Exception as e:
                print(f"  [Kalshi] Error on {series}: {e}")
                snapshots[series] = pd.DataFrame()
        return snapshots

    # ── AUTHENTICATED OPERATIONS ────────────────────────────────

    def get_portfolio(self) -> dict:
        """Get current positions and balance."""
        if not self.client:
            raise RuntimeError("Authenticated client not initialized")
        balance = self.client.get_balance()
        positions = self.client.get_positions()
        return {
            "balance_usd": balance.balance / 100,
            "positions": positions
        }

    def place_order(self, ticker: str, side: str, yes_price_cents: int,
                    count: int = 1) -> dict:
        """Place a limit order using the authenticated Kalshi client."""
        if not self.client:
            raise RuntimeError("Authenticated client not initialized")
        return self.client.create_order(
            ticker=ticker,
            side=side,
            type="limit",
            yes_price=yes_price_cents,
            count=count
        )
