import numpy as np
import pandas as pd


class MonteCarloSimulator:
	"""Monte Carlo tools for stock-path and risk simulation."""

	def __init__(self, config):
		self.config = config
		self.n_sims = config.MONTE_CARLO_SIMS

	def simulate_stock_paths(
		self,
		current_price: float,
		mu: float,
		sigma: float,
		days: int = 30,
		jump_intensity: float = 0.05,
		jump_mean: float = 0.0,
		jump_std: float = 0.03,
	) -> np.ndarray:
		dt = 1 / 252
		paths = np.zeros((self.n_sims, days + 1))
		paths[:, 0] = current_price
		for step in range(1, days + 1):
			shocks = np.random.normal(0, 1, self.n_sims)
			jumps = np.random.poisson(jump_intensity * dt, self.n_sims)
			jump_sizes = jumps * np.random.normal(jump_mean, jump_std, self.n_sims)
			returns = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * shocks + jump_sizes
			paths[:, step] = paths[:, step - 1] * np.exp(returns)
		return paths

	def summarize_paths(self, paths: np.ndarray) -> dict:
		terminal = paths[:, -1]
		return {
			"terminal_mean": float(np.mean(terminal)),
			"terminal_median": float(np.median(terminal)),
			"terminal_p05": float(np.percentile(terminal, 5)),
			"terminal_p95": float(np.percentile(terminal, 95)),
			"probability_up": float(np.mean(terminal > paths[:, 0])),
		}

	def estimate_var(self, returns: pd.Series, confidence: float = 0.95) -> dict:
		clean = returns.dropna()
		if clean.empty:
			return {"var": None, "cvar": None}
		percentile = (1 - confidence) * 100
		var = float(np.percentile(clean, percentile))
		cvar = float(clean[clean <= var].mean())
		return {"var": var, "cvar": cvar}
