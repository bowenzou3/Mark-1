import numpy as np
import pandas as pd


class FeatureEngineer:
	"""Feature builder for OHLCV time series using only pandas and numpy."""

	@staticmethod
	def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
		delta = series.diff()
		gains = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
		losses = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
		rs = gains / losses.replace(0, np.nan)
		return 100 - (100 / (1 + rs))

	@staticmethod
	def build_all_features(df: pd.DataFrame) -> pd.DataFrame:
		frame = df.copy().sort_index()
		close = frame["Close"]
		high = frame["High"]
		low = frame["Low"]
		volume = frame["Volume"]
		returns = close.pct_change()

		frame["SMA_10"] = close.rolling(10).mean()
		frame["SMA_20"] = close.rolling(20).mean()
		frame["SMA_50"] = close.rolling(50).mean()
		frame["EMA_12"] = close.ewm(span=12, adjust=False).mean()
		frame["EMA_26"] = close.ewm(span=26, adjust=False).mean()
		frame["MACD"] = frame["EMA_12"] - frame["EMA_26"]
		frame["MACD_SIGNAL"] = frame["MACD"].ewm(span=9, adjust=False).mean()
		frame["RSI_14"] = FeatureEngineer._rsi(close, 14)
		frame["Momentum_5"] = close.pct_change(5)
		frame["Momentum_20"] = close.pct_change(20)

		rolling_std_20 = close.rolling(20).std()
		frame["BB_MID"] = frame["SMA_20"]
		frame["BB_UPPER"] = frame["BB_MID"] + 2 * rolling_std_20
		frame["BB_LOWER"] = frame["BB_MID"] - 2 * rolling_std_20
		frame["BB_WIDTH"] = (frame["BB_UPPER"] - frame["BB_LOWER"]) / frame["BB_MID"]

		true_range = pd.concat([
			high - low,
			(high - close.shift(1)).abs(),
			(low - close.shift(1)).abs(),
		], axis=1).max(axis=1)
		frame["ATR_14"] = true_range.rolling(14).mean()
		frame["ATR_PCT"] = frame["ATR_14"] / close
		frame["HV_20"] = returns.rolling(20).std() * np.sqrt(252)
		frame["HV_60"] = returns.rolling(60).std() * np.sqrt(252)
		frame["VOL_REGIME"] = (frame["HV_20"] > frame["HV_60"]).astype(int)

		frame["VOL_SMA_20"] = volume.rolling(20).mean()
		frame["VOL_RATIO"] = volume / frame["VOL_SMA_20"]
		frame["OBV"] = (np.sign(returns.fillna(0)) * volume).cumsum()

		frame["SKEW_20"] = returns.rolling(20).skew()
		frame["KURT_20"] = returns.rolling(20).kurt()
		frame["ZSCORE_20"] = (close - frame["SMA_20"]) / rolling_std_20
		frame["AUTOCORR_1"] = returns.rolling(30).apply(lambda values: pd.Series(values).autocorr(lag=1), raw=False)
		frame["RETURN_1D"] = returns
		frame["RETURN_5D"] = close.pct_change(5)
		frame["RETURN_20D"] = close.pct_change(20)
		frame["DRAWDOWN_60"] = close / close.rolling(60).max() - 1
		frame["GAP"] = (frame["Open"] - close.shift(1)) / close.shift(1)

		if isinstance(frame.index, pd.DatetimeIndex):
			frame["DAY_OF_WEEK"] = frame.index.dayofweek
			frame["MONTH"] = frame.index.month

		return frame.dropna().copy()
