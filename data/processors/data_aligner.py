from typing import Dict

import pandas as pd


class DataAligner:
	"""Utilities for joining heterogeneous market data on time index."""

	@staticmethod
	def align_frames(frames: Dict[str, pd.DataFrame], frequency: str = "1D") -> pd.DataFrame:
		normalized = []
		for name, frame in frames.items():
			if frame is None or frame.empty:
				continue
			current = frame.copy()
			if not isinstance(current.index, pd.DatetimeIndex):
				if "date" in current.columns:
					current = current.set_index("date")
				elif "published_at" in current.columns:
					current = current.set_index("published_at")
			current.index = pd.to_datetime(current.index, errors="coerce")
			current = current[~current.index.isna()].sort_index()
			current = current.resample(frequency).last().ffill()
			normalized.append(current.add_prefix(f"{name}_"))
		if not normalized:
			return pd.DataFrame()
		return pd.concat(normalized, axis=1).sort_index().ffill()
