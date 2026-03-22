"""Structured logging setup for swagger-tester."""
from __future__ import annotations
import logging
import sys


def setup_logging(verbose: bool = False) -> logging.Logger:
    """Configure and return the root logger for swagger-tester."""
    level = logging.DEBUG if verbose else logging.WARNING
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    logger = logging.getLogger("swagger_tester")
    logger.setLevel(level)
    if not logger.handlers:
        logger.addHandler(handler)
    return logger
