"""Файловое логирование с ротацией (пункт 5.8 ТЗ)."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

_logger = None


def get_logger():
    global _logger
    if _logger is None:
        _logger = logging.getLogger("konf_komi")
        _logger.setLevel(logging.INFO)
        handler = RotatingFileHandler(LOG_DIR / "app.log", maxBytes=1_000_000,
                                      backupCount=5, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        _logger.addHandler(handler)
    return _logger


def log_info(msg):
    get_logger().info(msg)


def log_error(msg):
    get_logger().error(msg)


def log_exception(msg):
    get_logger().exception(msg)
