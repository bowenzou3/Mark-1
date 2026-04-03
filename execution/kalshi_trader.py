import pandas as pd

from execution.risk_manager import RiskManager


class KalshiTrader:
	"""Paper-trading planner around Kalshi opportunities."""

	def __init__(self, config, collector, probability_engine):
		self.config = config
		self.collector = collector
		self.probability_engine = probability_engine
		self.risk = RiskManager(config)

	def build_trade_plan(self, markets: pd.DataFrame, external_probs=None) -> pd.DataFrame:
		opportunities = self.probability_engine.scan_for_opportunities(
			markets,
			external_probs=external_probs,
			bankroll=self.config.DEFAULT_BANKROLL,
		)
		if opportunities.empty:
			return opportunities
		filtered = opportunities[
			opportunities.apply(
				lambda row: self.risk.score_trade(row["model_prob"], row["expected_value"]),
				axis=1,
			)
		].copy()
		filtered["approved_notional"] = filtered["recommended_bet"].apply(
			lambda value: self.risk.cap_position_notional(self.config.DEFAULT_BANKROLL, value)
		)
		return filtered
