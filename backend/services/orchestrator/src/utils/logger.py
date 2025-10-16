import logging
import sys
from typing import Optional


def _build_logger(name: str = "orchestrator") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    handler: logging.Handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    handler.setFormatter(formatter)

    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    logger.propagate = False
    return logger


logger: Optional[logging.Logger] = _build_logger()


def set_log_level(level: int) -> None:
    if logger:
        logger.setLevel(level)
