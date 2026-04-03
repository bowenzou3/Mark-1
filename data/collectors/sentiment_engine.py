from typing import Optional

import numpy as np
import pandas as pd

try:
	import torch
	from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline
except ImportError:  # pragma: no cover - optional dependency
	torch = None
	AutoModelForSequenceClassification = None
	AutoTokenizer = None
	pipeline = None

try:
	from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
except ImportError:  # pragma: no cover - optional dependency
	SentimentIntensityAnalyzer = None

from data.collectors.news_collector import NewsCollector


class SentimentEngine:
	"""Weighted VADER and optional FinBERT sentiment engine."""

	def __init__(self, config):
		self.config = config
		self.news = NewsCollector(config)
		self.vader = SentimentIntensityAnalyzer() if SentimentIntensityAnalyzer else None
		self.finbert_pipeline = self._load_finbert_pipeline()

	def _load_finbert_pipeline(self):
		if not (AutoTokenizer and AutoModelForSequenceClassification and pipeline):
			return None
		try:
			tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
			model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert")
			return pipeline(
				"sentiment-analysis",
				model=model,
				tokenizer=tokenizer,
				top_k=None,
				device=0 if torch and torch.cuda.is_available() else -1,
			)
		except Exception as exc:
			print(f"[Sentiment] FinBERT unavailable: {exc}")
			return None

	def fetch_news_headlines(self, query: str, days_back: int = 7) -> pd.DataFrame:
		return self.news.fetch_headlines(query, days_back=days_back)

	def analyze_finbert(self, text: str) -> dict:
		if not self.finbert_pipeline:
			return {
				"finbert_positive": 0.0,
				"finbert_negative": 0.0,
				"finbert_neutral": 1.0,
				"finbert_score": 0.0,
			}
		result = self.finbert_pipeline(text[:512])[0]
		scores = {item["label"].lower(): item["score"] for item in result}
		return {
			"finbert_positive": scores.get("positive", 0.0),
			"finbert_negative": scores.get("negative", 0.0),
			"finbert_neutral": scores.get("neutral", 0.0),
			"finbert_score": scores.get("positive", 0.0) - scores.get("negative", 0.0),
		}

	def analyze_vader(self, text: str) -> dict:
		if not self.vader:
			return {"vader_compound": 0.0, "vader_pos": 0.0, "vader_neg": 0.0, "vader_neu": 1.0}
		scores = self.vader.polarity_scores(text)
		return {
			"vader_compound": scores["compound"],
			"vader_pos": scores["pos"],
			"vader_neg": scores["neg"],
			"vader_neu": scores["neu"],
		}

	def analyze_text(self, text: str) -> dict:
		finbert = self.analyze_finbert(text)
		vader = self.analyze_vader(text)
		ensemble_score = 0.7 * finbert["finbert_score"] + 0.3 * vader["vader_compound"]
		return {
			**finbert,
			**vader,
			"ensemble_score": ensemble_score,
			"signal": "BULLISH" if ensemble_score > 0.15 else "BEARISH" if ensemble_score < -0.15 else "NEUTRAL",
		}

	def get_market_sentiment(self, symbol: str) -> dict:
		headlines = self.fetch_news_headlines(symbol)
		if headlines.empty:
			return {"symbol": symbol, "sentiment": "NO_DATA", "score": 0.0}
		scores = []
		for _, row in headlines.iterrows():
			text = f"{row['title']}. {row.get('description', '')}".strip()
			scores.append(self.analyze_text(text)["ensemble_score"])
		mean_sentiment = float(np.mean(scores))
		return {
			"symbol": symbol,
			"num_articles": len(scores),
			"mean_sentiment": mean_sentiment,
			"median_sentiment": float(np.median(scores)),
			"std_sentiment": float(np.std(scores)),
			"pct_bullish": float(sum(score > 0.15 for score in scores) / len(scores)),
			"pct_bearish": float(sum(score < -0.15 for score in scores) / len(scores)),
			"signal": "BULLISH" if mean_sentiment > 0.10 else "BEARISH" if mean_sentiment < -0.10 else "NEUTRAL",
		}
