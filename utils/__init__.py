# utils/__init__.py — Shared utilities

import logging
import os

def get_logger(name: str) -> logging.Logger:
    """Shared logger used by all modules."""

    os.makedirs("logs", exist_ok=True)

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger   # Already configured

    logger.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # File
    fh = logging.FileHandler("logs/app.log")
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    return logger
