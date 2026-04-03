import pandas as pd


class KalshiFeatureEngineer:
	"""Feature builder for market-level Kalshi snapshots."""

	@staticmethod
	def build_features(markets: pd.DataFrame) -> pd.DataFrame:
		if markets.empty:
			return markets.copy()
		frame = markets.copy()
		frame["spread_bps"] = frame["spread"].fillna(0) * 10000
		frame["depth_imbalance"] = (
			frame.get("yes_depth", 0).fillna(0) - frame.get("no_depth", 0).fillna(0)
		) / (
			frame.get("yes_depth", 0).fillna(0) + frame.get("no_depth", 0).fillna(0) + 1
		)
		frame["volume_rank_pct"] = frame.get("volume", 0).fillna(0).rank(pct=True)
		frame["cheap_contract"] = (frame["implied_prob_yes"] < 0.15).astype(int)
		frame["favorite_contract"] = (frame["implied_prob_yes"] > 0.85).astype(int)
		return frame
