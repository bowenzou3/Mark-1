from typing import Optional

import pandas as pd

try:
	from fredapi import Fred
except ImportError:  # pragma: no cover - optional dependency
	Fred = None


class MacroDataCollector:
	"""FRED macro collector with derived regime features."""

	SERIES_MAP = {
		"GDP": "GDP",
		"CPI": "CPIAUCSL",
		"Core_CPI": "CPILFESL",
		"Unemployment": "UNRATE",
		"Fed_Funds_Rate": "FEDFUNDS",
		"10Y_Treasury": "GS10",
		"2Y_Treasury": "GS2",
		"Yield_Curve": "T10Y2Y",
		"VIX": "VIXCLS",
		"Retail_Sales": "RSXFS",
		"Nonfarm_Payrolls": "PAYEMS",
	}

	def __init__(self, config):
		self.config = config
		self.fred: Optional[Fred] = None
		if Fred and config.FRED_API_KEY:
			self.fred = Fred(api_key=config.FRED_API_KEY)

	def get_all_macro_data(self, start: str = "2020-01-01") -> pd.DataFrame:
		if not self.fred:
			return pd.DataFrame()
		frames = {}
		for name, series_id in self.SERIES_MAP.items():
			try:
				frames[name] = self.fred.get_series(series_id, observation_start=start)
			except Exception as exc:
				print(f"[FRED] Error fetching {name}: {exc}")
		if not frames:
			return pd.DataFrame()
		frame = pd.DataFrame(frames).sort_index().ffill()
		if "Yield_Curve" in frame.columns:
			frame["Yield_Curve_Inverted"] = (frame["Yield_Curve"] < 0).astype(int)
		if "CPI" in frame.columns:
			frame["CPI_YoY"] = frame["CPI"].pct_change(12)
		if {"Fed_Funds_Rate", "CPI_YoY"}.issubset(frame.columns):
			frame["Real_Rate"] = frame["Fed_Funds_Rate"] - frame["CPI_YoY"] * 100
		return frame.dropna(how="all")

	def get_recession_probability(self) -> Optional[float]:
		if not self.fred:
			return None
		try:
			spread = self.fred.get_series("T10Y3M").dropna()
			latest = float(spread.iloc[-1])
			z_score = -0.5333 - 0.633 * latest
			return 0.5 * (1.0 + pd.Series([z_score]).apply(lambda value: __import__("math").erf(value / 2**0.5)).iloc[0])
		except Exception:
			return None
