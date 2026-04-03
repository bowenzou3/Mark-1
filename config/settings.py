# config/settings.py
import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    # ── Kalshi ──────────────────────────────────────────────────
    KALSHI_API_KEY_ID = os.getenv("KALSHI_API_KEY_ID")
    KALSHI_PRIVATE_KEY_PATH = os.getenv("KALSHI_PRIVATE_KEY_PATH", "keys/kalshi_private.pem")
    KALSHI_BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"
    KALSHI_DEMO_URL = "https://demo-api.kalshi.co/trade-api/v2"  # Paper trading
    USE_KALSHI_DEMO = True  # SAFETY: Start with demo

    # ── Stock Data ──────────────────────────────────────────────
    POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")
    ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
    ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")

    # ── Economic Data ───────────────────────────────────────────
    FRED_API_KEY = os.getenv("FRED_API_KEY")

    # ── News / Sentiment ────────────────────────────────────────
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # ── Model Parameters ────────────────────────────────────────
    LOOKBACK_DAYS = 252          # 1 year of trading days
    PREDICTION_HORIZON = 5       # Predict 5 days ahead
    MONTE_CARLO_SIMS = 10_000
    CONFIDENCE_THRESHOLD = 0.65  # Minimum confidence to trade
    MAX_POSITION_PCT = 0.05      # Max 5% of portfolio per position
    KELLY_FRACTION = 0.25        # Quarter-Kelly for safety

    # ── Universe ────────────────────────────────────────────────
    STOCK_UNIVERSE = [
        "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA",
        "JPM", "V", "UNH", "XOM", "JNJ", "WMT", "PG", "MA",
        "SPY", "QQQ", "IWM", "DIA", "TLT"
    ]

    KALSHI_SERIES_WATCHLIST = [
        "KXINX",       # S&P 500 range
        "KXFED",       # Fed rate decisions
        "KXCPI",       # CPI / Inflation
        "KXGDP",       # GDP
        "KXHIGHNY",    # Weather (NYC temp)
        "KXUNEMPLOYMENT",  # Jobs data
    ]

    # ── Alerts ──────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
