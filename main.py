import argparse
import json
from pathlib import Path


def build_stock_prediction_rows(stock_data: dict, sentiment_engine) -> list:
	from data.processors.feature_engineer import FeatureEngineer

	rows = []
	for symbol, frame in stock_data.items():
		features = FeatureEngineer.build_all_features(frame)
		if features.empty:
			continue
		latest = features.iloc[-1]
		sentiment = sentiment_engine.get_market_sentiment(symbol)
		expected_return = float(
			0.35 * latest["Momentum_5"]
			+ 0.25 * latest["Momentum_20"]
			- 0.10 * latest["ATR_PCT"]
			+ 0.30 * sentiment.get("mean_sentiment", 0.0)
		)
		signal = "BULLISH" if expected_return > 0.02 else "BEARISH" if expected_return < -0.02 else "NEUTRAL"
		rows.append(
			{
				"symbol": symbol,
				"close": float(frame["Close"].iloc[-1]),
				"expected_return": expected_return,
				"signal": signal,
				"rsi_14": float(latest["RSI_14"]),
				"hv_20": float(latest["HV_20"]),
				"sentiment": sentiment.get("signal", "NO_DATA"),
			}
		)
	return rows


def run_pipeline(symbol_limit: int = 5) -> dict:
	import numpy as np
	import pandas as pd

	from config.settings import Config
	from data.collectors.kalshi_collector import KalshiDataCollector
	from data.collectors.macro_collector import MacroDataCollector
	from data.collectors.sentiment_engine import SentimentEngine
	from data.collectors.stock_collector import StockDataCollector
	from data.processors.kalshi_features import KalshiFeatureEngineer
	from data.storage.db_manager import DBManager
	from execution.alert_system import AlertSystem
	from execution.kalshi_trader import KalshiTrader
	from models.kalshi_models.probability_engine import KalshiProbabilityEngine
	from simulation.monte_carlo import MonteCarloSimulator

	config = Config()
	config.ensure_directories()

	db = DBManager(config.DB_PATH)
	stock_collector = StockDataCollector(config)
	kalshi_collector = KalshiDataCollector(config)
	macro_collector = MacroDataCollector(config)
	sentiment_engine = SentimentEngine(config)
	probability_engine = KalshiProbabilityEngine(config)
	trader = KalshiTrader(config, kalshi_collector, probability_engine)
	alerts = AlertSystem(config)
	simulator = MonteCarloSimulator(config)

	symbols = config.STOCK_UNIVERSE[:symbol_limit]
	stock_data = stock_collector.get_historical_ohlcv(symbols=symbols, period="1y")
	stock_predictions = build_stock_prediction_rows(stock_data, sentiment_engine)

	stock_returns = pd.DataFrame(
		{symbol: frame["Returns"] for symbol, frame in stock_data.items() if "Returns" in frame.columns}
	)
	correlation = stock_returns.corr() if not stock_returns.empty else pd.DataFrame()
	macro_data = macro_collector.get_all_macro_data(start="2022-01-01")

	kalshi_snapshots = kalshi_collector.snapshot_all_watched_series()
	kalshi_frames = []
	for series, frame in kalshi_snapshots.items():
		if frame.empty:
			continue
		enriched = KalshiFeatureEngineer.build_features(frame)
		enriched["series_ticker"] = series
		kalshi_frames.append(enriched)
	kalshi_markets = pd.concat(kalshi_frames, ignore_index=True) if kalshi_frames else pd.DataFrame()
	kalshi_opportunities = trader.build_trade_plan(kalshi_markets)

	monte_carlo = {}
	if "SPY" in stock_data:
		spy = stock_data["SPY"]
		mu = float(spy["Returns"].mean() * 252)
		sigma = float(spy["Returns"].std() * np.sqrt(252))
		paths = simulator.simulate_stock_paths(float(spy["Close"].iloc[-1]), mu, sigma, days=30)
		monte_carlo = simulator.summarize_paths(paths)

	if not kalshi_markets.empty:
		db.store_dataframe("kalshi_markets", kalshi_markets)
	if stock_predictions:
		db.store_dataframe("stock_predictions", pd.DataFrame(stock_predictions))
	if not correlation.empty:
		db.store_dataframe("stock_correlations", correlation)
	if not macro_data.empty:
		db.store_dataframe("macro_data", macro_data)
	if not kalshi_opportunities.empty:
		db.store_dataframe("kalshi_opportunities", kalshi_opportunities)

	summary = {
		"stock_predictions": stock_predictions,
		"kalshi_opportunities": kalshi_opportunities.head(20).to_dict(orient="records") if not kalshi_opportunities.empty else [],
		"macro_rows": int(len(macro_data)),
		"correlation_shape": list(correlation.shape),
		"monte_carlo": monte_carlo,
	}

	output_path = Path(config.OUTPUT_DIR) / "latest_summary.json"
	output_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
	alerts.send(
		f"Nexus run complete. Stocks={len(stock_predictions)} Kalshi opportunities={len(summary['kalshi_opportunities'])}"
	)
	return summary


def main() -> None:
	parser = argparse.ArgumentParser(description="Run the Nexus prediction pipeline")
	parser.add_argument("--symbols", type=int, default=5, help="Number of stock symbols to process")
	args = parser.parse_args()
	summary = run_pipeline(symbol_limit=args.symbols)
	print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
	main()
