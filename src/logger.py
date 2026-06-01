"""Project-wide logging configuration.

Use :func:`get_logger` everywhere instead of ``print`` so log output is
consistent, timestamped and level-controlled via the ``LOG_LEVEL`` setting.
"""

from __future__ import annotations

import logging
import sys
from functools import lru_cache

from src.config import settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


@lru_cache
def _configure_root() -> None:
    """Attach a single stdout handler to the root logger (idempotent)."""
    root = logging.getLogger()
    if root.handlers:  # Already configured (e.g. by uvicorn / pytest).
        return
    # Make stdout tolerant of non-ASCII log characters on legacy Windows code
    # pages (e.g. cp1252) so logging never raises UnicodeEncodeError.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):  # pragma: no cover - non-reconfigurable stream
        pass
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())


def get_logger(name: str) -> logging.Logger:
    """Return a configured :class:`logging.Logger` for ``name``.

    Args:
        name: Logical logger name, typically ``__name__``.

    Returns:
        A logger writing to stdout at the configured ``LOG_LEVEL``.
    """
    _configure_root()
    logger = logging.getLogger(name)
    logger.setLevel(settings.log_level.upper())
    return logger
