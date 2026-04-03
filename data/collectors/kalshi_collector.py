# data/collectors/kalshi_collector.py
import time
import json
import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from kalshi_python import Configuration, KalshiClient

class KalshiDataCollector:
    """
    Comprehensive Kalshi prediction market data pipeline.
    Collects orderbook data, trade history, market metadata,
    and candlestick series for all tracked markets.
    """

    PUBLIC_BASE = "https://api.elections.kalshi.com/trade-api/v2"

    def __init__(self, config):
        self.config = config
        self.client = None
        self._init_authenticated_client()

    def _init_authenticated_client(self):
        """Initialize authenticated Kalshi client for trading operations."""
        try:
            base = self.config.KALSHI_DEMO_URL if self.config.USE_KALSHI_DEMO else self.config.KALSHI_BASE_URL
            cfg = Configuration(host=base)
            with open(self.config.KALSHI_PRIVATE_KEY_PATH, "r") as f:
                cfg.private_key_pem = f.read()
            cfg.api_key_id = self.config.KALSHI_API_KEY_ID
            self.client = KalshiClient(cfg)
            print(f"[Kalshi] Authenticated. Balance: ${self.client.get_balance().balance / 100:.2f}")
        except Exception as e:
            print(f"[Kalshi] Auth failed (public endpoints still available): {e}")

    # ── PUBLIC DATA (No Auth Required) ──────────────────────────

    def get_series_info(self, series_ticker: str) -> dict:
        """Fetch metadata about a market series."""
        url = f"{self.PUBLIC_BASE}/series/{series_ticker}"
        resp = requests.get(url)
        resp.raise_for_status()
        return resp.json()["series"]

    def get_all_open_markets(self, series_ticker: str = None,
                              status: str = "open") -> pd.DataFrame:
        """
        Fetch all open markets, optionally filtered by series.
        Returns a DataFrame with ticker, title, yes_bid, volume, etc.
        """
        params = {"status": status, "limit": 200}
        if series_ticker:
            params["series_ticker"] = series_ticker

        all_markets = []
        cursor = None

        while True:
            if cursor:
                params["cursor"] = cursor
            resp = requests.get(f"{self.PUBLIC_BASE}/markets", params=params)
            data = resp.json()
            markets = data.get("markets", [])
            if not markets:
                break
            all_markets.extend(markets)
            cursor = data.get("cursor", "")
            if not cursor:
                break

        df = pd.DataFrame(all_markets)
        if not df.empty:
            df["implied_prob_yes"] = df["yes_bid_dollars"].apply(
                lambda x: x if x is None else x
            )
            df["spread"] = df.apply(
                lambda r: (r.get("yes_ask_dollars", 0) or 0) - (r.get("yes_bid_dollars", 0) or 0), axis=1
            )
        return df

    def get_orderbook(self, market_ticker: str) -> dict:
        """
        Fetch full orderbook for a specific market.
        Returns yes bids, no bids with price levels and quantities.
        """
        url = f"{self.PUBLIC_BASE}/markets/{market_ticker}/orderbook"
        resp = requests.get(url)
        data = resp.json()

        orderbook = data.get("orderbook_fp", {})
        return {
            "yes_bids": orderbook.get("yes_dollars", []),
            "no_bids": orderbook.get("no_dollars", []),
            "yes_depth": sum(q for _, q in orderbook.get("yes_dollars", [])),
            "no_depth": sum(q for _, q in orderbook.get("no_dollars", [])),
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
            resp = requests.get(f"{self.PUBLIC_BASE}/markets/trades", params=params)
            data = resp.json()
            trades = data.get("trades", [])
            if not trades:
                break
            all_trades.extend(trades)
            remaining -= len(trades)
            cursor = data.get("cursor", "")
            if not cursor:
                break

        return pd.DataFrame(all_trades)

    def get_market_candlesticks(self, series_ticker: str,
                                  market_ticker: str,
                                  period: int = 60) -> pd.DataFrame:
        """Fetch OHLCV candlestick data for a market."""
        params = {
            "series_ticker": series_ticker,
            "period_interval": period  # minutes
        }
        url = f"{self.PUBLIC_BASE}/markets/{market_ticker}/candlesticks"
        resp = requests.get(url, params=params)
        candles = resp.json().get("candlesticks", [])
        return pd.DataFrame(candles)

    # ── SNAPSHOT: Full Market State ─────────────────────────────

    def snapshot_all_watched_series(self) -> Dict[str, pd.DataFrame]:
        """
        Take a complete snapshot of all watched Kalshi series.
        Returns dict mapping series_ticker -> DataFrame of markets.
        """
        snapshots = {}
        for series in self.config.KALSHI_SERIES_WATCHLIST:
            try:
                df = self.get_all_open_markets(series_ticker=series)
                if not df.empty:
                    # Enrich with orderbook data
                    for idx, row in df.iterrows():
                        ob = self.get_orderbook(row["ticker"])
                        df.at[idx, "yes_depth"] = ob["yes_depth"]
                        df.at[idx, "no_depth"] = ob["no_depth"]
                        df.at[idx, "depth_ratio"] = (
                            ob["yes_depth"] / max(ob["no_depth"], 1)
                        )
                        time.sleep(0.1)  # Rate limit respect
                snapshots[series] = df
                print(f"  [Kalshi] {series}: {len(df)} active markets")
            except Exception as e:
                print(f"  [Kalshi] Error on {series}: {e}")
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
        """
        Place an order on Kalshi.
        side: 'yes' or 'no'
        yes_price_cents: price in cents (1-99)
        """
        if not self.client:
            raise RuntimeError("Authenticated client not initialized")
        order = self.client.create_order(
            ticker=ticker,
            side=side,
            type="limit",
            yes_price=yes_price_cents,
            count=count
        )
        return order
