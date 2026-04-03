import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Config:
    BASE_DIR = Path(__file__).resolve().parent.parent
    OUTPUT_DIR = BASE_DIR / "installations"
    DB_PATH = BASE_DIR / "installations" / "nexus.db"
    REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "20"))

    # Kalshi
    KALSHI_API_KEY_ID = os.getenv("KALSHI_API_KEY_ID")
    KALSHI_PRIVATE_KEY_PATH = os.getenv(
        "KALSHI_PRIVATE_KEY_PATH",
        str(BASE_DIR / "keys" / "kalshi_private.pem"),
    )
    KALSHI_BASE_URL = os.getenv(
        "KALSHI_BASE_URL",
        "https://api.elections.kalshi.com/trade-api/v2",
    )
    KALSHI_DEMO_URL = os.getenv(
        "KALSHI_DEMO_URL",
        "https://demo-api.kalshi.co/trade-api/v2",
    )
    USE_KALSHI_DEMO = os.getenv("USE_KALSHI_DEMO", "true").lower() == "true"

    # Market data
    POLYGON_API_KEY = os.getenv("POLYGON_API_KEY")
    ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
    ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")
    FRED_API_KEY = os.getenv("FRED_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")

    # Model parameters
    LOOKBACK_DAYS = int(os.getenv("LOOKBACK_DAYS", "252"))
    PREDICTION_HORIZON = int(os.getenv("PREDICTION_HORIZON", "5"))
    MONTE_CARLO_SIMS = int(os.getenv("MONTE_CARLO_SIMS", "5000"))
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.65"))
    MAX_POSITION_PCT = float(os.getenv("MAX_POSITION_PCT", "0.05"))
    KELLY_FRACTION = float(os.getenv("KELLY_FRACTION", "0.25"))
    DEFAULT_BANKROLL = float(os.getenv("DEFAULT_BANKROLL", "10000"))

    # Universe
    STOCK_UNIVERSE = [
        "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA",
        "JPM", "V", "UNH", "XOM", "JNJ", "WMT", "PG", "MA",
        "SPY", "QQQ", "IWM", "DIA", "TLT",
    ]
    KALSHI_SERIES_WATCHLIST = [
        "KXINX",
        "KXFED",
        "KXCPI",
        "KXGDP",
        "KXHIGHNY",
        "KXUNEMPLOYMENT",
    ]

    # Alerts
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

    @classmethod
    def ensure_directories(cls) -> None:
        output_dir = cls.BASE_DIR / "installations"
        if output_dir.exists() and not output_dir.is_dir():
            output_dir = cls.BASE_DIR / "runtime_outputs"
        output_dir.mkdir(parents=True, exist_ok=True)
        cls.OUTPUT_DIR = output_dir
        cls.DB_PATH = output_dir / "nexus.db"
