import pandas as pd


class Backtester:
	"""Single-asset signal backtester with transaction cost support."""

	@staticmethod
	def run(price_series: pd.Series, signal_series: pd.Series, fee_bps: float = 5.0) -> pd.DataFrame:
		frame = pd.DataFrame({"price": price_series, "signal": signal_series}).dropna().copy()
		frame["returns"] = frame["price"].pct_change().fillna(0.0)
		frame["position"] = frame["signal"].shift(1).fillna(0.0)
		frame["turnover"] = frame["position"].diff().abs().fillna(0.0)
		frame["strategy_return"] = frame["position"] * frame["returns"] - frame["turnover"] * (fee_bps / 10000)
		frame["equity_curve"] = (1 + frame["strategy_return"]).cumprod()
		return frame
