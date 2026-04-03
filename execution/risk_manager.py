from typing import Dict

import pandas as pd


class RiskManager:
	"""Basic risk constraints for position sizing and exposure monitoring."""

	def __init__(self, config):
		self.config = config

	def cap_position_notional(self, bankroll: float, desired_notional: float) -> float:
		return min(desired_notional, bankroll * self.config.MAX_POSITION_PCT)

	def score_trade(self, confidence: float, expected_value: float) -> bool:
		return confidence >= self.config.CONFIDENCE_THRESHOLD and expected_value > 0

	def summarize_positions(self, positions: pd.DataFrame) -> Dict[str, float]:
		if positions.empty:
			return {"gross_exposure": 0.0, "net_exposure": 0.0, "num_positions": 0}
		notional = positions.get("notional", pd.Series(dtype=float)).fillna(0.0)
		side = positions.get("side", pd.Series(dtype=object)).fillna("flat")
		signed = notional.where(side.eq("long"), -notional.where(side.eq("short"), 0.0))
		return {
			"gross_exposure": float(notional.abs().sum()),
			"net_exposure": float(signed.sum()),
			"num_positions": int(len(positions)),
		}
