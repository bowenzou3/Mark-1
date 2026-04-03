# Mark-1

Mark-1 is a runnable MVP of a prediction-market and stock-forecasting platform. The repo now includes:

- Kalshi public market collection with authenticated trading hooks when credentials are configured
- Stock OHLCV collection from yfinance
- FRED macro collection
- News and sentiment analysis with VADER and optional FinBERT
- Feature engineering, Kalshi edge detection, Kelly sizing, and Monte Carlo simulation
- SQLite persistence, a CLI orchestrator, and a simple Dash dashboard

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py --symbols 5
```

The pipeline writes outputs to `installations/latest_summary.json` and persists tables to `installations/nexus.db`.

## Environment variables

Optional integrations activate automatically when configured:

- `KALSHI_API_KEY_ID`
- `KALSHI_PRIVATE_KEY_PATH`
- `FRED_API_KEY`
- `NEWS_API_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

## Dashboard

```bash
python dashboard/app.py
```

This reads `installations/latest_summary.json` and renders either stock prediction output or Kalshi opportunity rankings.