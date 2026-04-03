import json
import sqlite3
from pathlib import Path

import pandas as pd


class DBManager:
	"""Lightweight SQLite persistence for snapshots and analytics outputs."""

	def __init__(self, db_path):
		self.db_path = Path(db_path)
		self.db_path.parent.mkdir(parents=True, exist_ok=True)

	@staticmethod
	def _normalize_value(value):
		if isinstance(value, (list, dict, tuple, set)):
			return json.dumps(value, default=str)
		return value

	def _prepare_frame(self, frame: pd.DataFrame) -> pd.DataFrame:
		prepared = frame.copy()
		for column in prepared.columns:
			if prepared[column].dtype == "object":
				prepared[column] = prepared[column].map(self._normalize_value)
		return prepared

	def store_dataframe(self, table_name: str, frame: pd.DataFrame, if_exists: str = "replace") -> None:
		with sqlite3.connect(self.db_path) as connection:
			self._prepare_frame(frame).to_sql(table_name, connection, if_exists=if_exists, index=True)

	def load_table(self, table_name: str) -> pd.DataFrame:
		with sqlite3.connect(self.db_path) as connection:
			return pd.read_sql_query(f"SELECT * FROM {table_name}", connection)
