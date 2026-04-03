import pandas as pd


class PortfolioSimulator:
	"""Portfolio-level return aggregation and drawdown metrics."""

	@staticmethod
	def simulate(returns: pd.DataFrame, weights: pd.Series) -> pd.DataFrame:
		aligned_weights = weights.reindex(returns.columns).fillna(0.0)
		portfolio_returns = returns.fillna(0.0).mul(aligned_weights, axis=1).sum(axis=1)
		frame = pd.DataFrame({"portfolio_return": portfolio_returns})
		frame["equity_curve"] = (1 + frame["portfolio_return"]).cumprod()
		frame["drawdown"] = frame["equity_curve"] / frame["equity_curve"].cummax() - 1
		return frame
