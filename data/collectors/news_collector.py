from datetime import datetime, timedelta

import pandas as pd
import requests


class NewsCollector:
	"""Simple NewsAPI collector for equity and macro headlines."""

	BASE_URL = "https://newsapi.org/v2/everything"

	def __init__(self, config):
		self.config = config
		self.session = requests.Session()

	def fetch_headlines(self, query: str, days_back: int = 7, page_size: int = 50) -> pd.DataFrame:
		if not self.config.NEWS_API_KEY:
			return pd.DataFrame()
		params = {
			"q": query,
			"from": (datetime.utcnow() - timedelta(days=days_back)).strftime("%Y-%m-%d"),
			"language": "en",
			"sortBy": "publishedAt",
			"pageSize": page_size,
			"apiKey": self.config.NEWS_API_KEY,
		}
		response = self.session.get(self.BASE_URL, params=params, timeout=self.config.REQUEST_TIMEOUT)
		response.raise_for_status()
		payload = response.json()
		articles = payload.get("articles", [])
		return pd.DataFrame(
			{
				"title": article.get("title", ""),
				"description": article.get("description", ""),
				"source": article.get("source", {}).get("name", ""),
				"published_at": article.get("publishedAt"),
				"url": article.get("url", ""),
			}
			for article in articles
		)
