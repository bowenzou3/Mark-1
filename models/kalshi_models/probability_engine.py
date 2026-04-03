from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd


class KalshiProbabilityEngine:
	"""Estimate corrected probabilities, edge, and sizing for Kalshi markets."""

	def __init__(self, config):
		self.config = config

	def correct_for_fav_longshot(self, market_price: float) -> float:
		market_price = float(np.clip(market_price, 0.01, 0.99))
		if market_price < 0.10:
			return market_price * 0.40
		if market_price < 0.20:
			return market_price * 0.65
		if market_price < 0.30:
			return market_price * 0.80
		if market_price > 0.90:
			return min(market_price * 1.05, 0.99)
		if market_price > 0.80:
			return min(market_price * 1.03, 0.99)
		return market_price

	def fuse_probability_estimates(self, estimates: Dict[str, Tuple[float, float]]) -> float:
		if not estimates:
			return 0.5
		log_odds = []
		weights = []
		for probability, weight in estimates.values():
			probability = float(np.clip(probability, 0.01, 0.99))
			log_odds.append(np.log(probability / (1 - probability)))
			weights.append(float(weight))
		weights_array = np.array(weights)
		weights_array = weights_array / weights_array.sum()
		fused_log_odds = float(np.sum(np.array(log_odds) * weights_array))
		return float(1 / (1 + np.exp(-fused_log_odds)))

	def calculate_edge(self, model_prob: float, market_price: float, side: str = "yes") -> dict:
		model_prob = float(np.clip(model_prob, 0.01, 0.99))
		market_price = float(np.clip(market_price, 0.01, 0.99))
		if side == "yes":
			cost = market_price
			profit_if_win = 1.0 - cost
			prob_win = model_prob
		else:
			cost = 1.0 - market_price
			profit_if_win = market_price
			prob_win = 1.0 - model_prob
		expected_value = prob_win * profit_if_win - (1 - prob_win) * cost
		roi = expected_value / cost
		return {
			"side": side,
			"cost": cost,
			"expected_value": expected_value,
			"roi_pct": roi * 100,
			"has_edge": expected_value > 0,
			"model_prob": model_prob,
			"market_price": market_price,
			"edge_magnitude": abs(model_prob - market_price),
		}

	def kelly_size(
		self,
		model_prob: float,
		market_price: float,
		bankroll: float,
		side: str = "yes",
		fraction: Optional[float] = None,
	) -> dict:
		fraction = self.config.KELLY_FRACTION if fraction is None else fraction
		market_price = float(np.clip(market_price, 0.01, 0.99))
		if side == "yes":
			p_value = model_prob
			b_value = (1.0 - market_price) / market_price
			contract_cost = market_price
		else:
			p_value = 1.0 - model_prob
			b_value = market_price / (1.0 - market_price)
			contract_cost = 1.0 - market_price
		q_value = 1.0 - p_value
		kelly_full = max(0.0, ((b_value * p_value) - q_value) / b_value) if b_value > 0 else 0.0
		kelly_fractional = kelly_full * fraction
		max_position = bankroll * self.config.MAX_POSITION_PCT
		recommended_bet = min(bankroll * kelly_fractional, max_position)
		num_contracts = int(recommended_bet / contract_cost) if contract_cost > 0 else 0
		return {
			"kelly_full_pct": kelly_full * 100,
			"kelly_fractional_pct": kelly_fractional * 100,
			"recommended_bet": recommended_bet,
			"num_contracts": num_contracts,
			"is_positive_ev": kelly_full > 0,
		}

	def scan_for_opportunities(
		self,
		markets_df: pd.DataFrame,
		external_probs: Optional[Dict[str, float]] = None,
		bankroll: float = 1000,
	) -> pd.DataFrame:
		opportunities = []
		external_probs = external_probs or {}
		for _, market in markets_df.iterrows():
			ticker = market.get("ticker")
			market_price = market.get("yes_bid_dollars")
			if ticker is None or market_price is None or market_price <= 0:
				continue
			estimates = {
				"market_corrected": (self.correct_for_fav_longshot(market_price), 0.4),
			}
			if ticker in external_probs:
				estimates["external"] = (external_probs[ticker], 0.6)
			true_prob = self.fuse_probability_estimates(estimates)
			for side in ("yes", "no"):
				edge = self.calculate_edge(true_prob, market_price, side)
				if edge["has_edge"] and edge["edge_magnitude"] >= 0.05:
					sizing = self.kelly_size(true_prob, market_price, bankroll, side)
					opportunities.append({
						"ticker": ticker,
						"title": market.get("title", ""),
						**edge,
						**sizing,
					})
		opportunity_frame = pd.DataFrame(opportunities)
		if not opportunity_frame.empty:
			opportunity_frame = opportunity_frame.sort_values(["expected_value", "roi_pct"], ascending=False)
		return opportunity_frame
