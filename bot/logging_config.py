"""
Logging configuration for the trading bot.
Writes structured logs to both console and a rotating log file.
"""

import logging
import logging.handlers
import os
from pathlib import Path


LOG_DIR = Path("logs")
LOG_FILE = LOG_DIR / "trading_bot.log"
MAX_BYTES = 5 * 1024 * 1024  # 5 MB
BACKUP_COUNT = 3


def setup_logging(level: str = "INFO") -> logging.Logger:
    """
    Configure root logger with:
      - StreamHandler  (console)  — WARNING and above
      - RotatingFileHandler (file) — DEBUG and above, structured format
    """
    LOG_DIR.mkdir(exist_ok=True)

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # ── Console ──────────────────────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(
        logging.Formatter("%(levelname)s  %(message)s")
    )

    # ── File (rotating) ──────────────────────────────────────────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )

    if not root.handlers:
        root.addHandler(console_handler)
        root.addHandler(file_handler)

    return logging.getLogger("trading_bot")


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"trading_bot.{name}")
