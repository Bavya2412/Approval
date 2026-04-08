"""
Structured logging configuration for the Content Moderation system.
Provides consistent, colorful log output with correlation support.
"""

import logging
import sys


def get_logger(name: str) -> logging.Logger:
    """Create a configured logger instance with structured formatting."""
    logger = logging.getLogger(name)

    if not logger.handlers:
        logger.setLevel(logging.INFO)

        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.INFO)

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
