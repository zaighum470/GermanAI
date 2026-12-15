"""Logging helpers shared by the app, backend services and CLI scripts."""

from __future__ import annotations

import logging
import sys

_CONFIGURED = False
_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def configure_logging(level: str | None = None) -> None:
    """Configure root logging once per process.

    Safe to call on every Streamlit rerun: handlers are not duplicated.
    """
    global _CONFIGURED

    resolved_level = (level or "INFO").upper()
    root = logging.getLogger()
    root.setLevel(resolved_level)

    if _CONFIGURED:
        return

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(logging.Formatter(_FORMAT))
    root.addHandler(handler)

    # Third-party clients log full request URLs on DEBUG; keep them quieter.
    for noisy in ("httpx", "httpcore", "urllib3", "postgrest", "gotrue"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
