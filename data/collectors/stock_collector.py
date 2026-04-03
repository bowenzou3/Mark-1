from typing import Dict, List, Optional

import numpy as np
import pandas as pd

try:
	import yfinance as yf
except ImportError:  # pragma: no cover - optional dependency
	yf = None


class StockDataCollector:
	"""Free-first stock market collector with light caching."""

	def __init__(self, config):
		self.config = config
		self.cache: Dict[str, pd.DataFrame] = {}

	def _require_yfinance(self) -> None:
		if yf is None:
			raise ImportError("yfinance is required for stock collection")

	def get_historical_ohlcv(
		self,
		symbols: Optional[List[str]] = None,
		period: str = "2y",
		interval: str = "1d",
	) -> Dict[str, pd.DataFrame]:
		self._require_yfinance()
		symbols = symbols or self.config.STOCK_UNIVERSE
		data: Dict[str, pd.DataFrame] = {}
		for symbol in symbols:
			try:
				ticker = yf.Ticker(symbol)
				frame = ticker.history(period=period, interval=interval, auto_adjust=False)
				if frame.empty:
					continue
				frame.index = pd.to_datetime(frame.index).tz_localize(None)
				frame["Returns"] = frame["Close"].pct_change()
				frame["Log_Returns"] = np.log(frame["Close"] / frame["Close"].shift(1))
				data[symbol] = frame.dropna().copy()
			except Exception as exc:
				print(f"[Stock] Error fetching {symbol}: {exc}")
		self.cache.update(data)
		return data

	def get_fundamental_data(self, symbol: str) -> dict:
		self._require_yfinance()
		info = yf.Ticker(symbol).info
		return {
			"symbol": symbol,
			"market_cap": info.get("marketCap"),
			"pe_ratio": info.get("trailingPE"),
			"forward_pe": info.get("forwardPE"),
			"pb_ratio": info.get("priceToBook"),
			"dividend_yield": info.get("dividendYield"),
			"beta": info.get("beta"),
			"avg_volume": info.get("averageVolume"),
			"earnings_growth": info.get("earningsGrowth"),
			"revenue_growth": info.get("revenueGrowth"),
			"sector": info.get("sector"),
			"industry": info.get("industry"),
		}

	def get_correlation_matrix(self, symbols: Optional[List[str]] = None) -> pd.DataFrame:
		symbols = symbols or self.config.STOCK_UNIVERSE
		missing = [symbol for symbol in symbols if symbol not in self.cache]
		if missing:
			self.get_historical_ohlcv(missing)
		returns = pd.DataFrame({
			symbol: self.cache[symbol]["Returns"]
			for symbol in symbols
			if symbol in self.cache and "Returns" in self.cache[symbol]
		})
		return returns.corr() if not returns.empty else pd.DataFrame()
