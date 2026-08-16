"""Centralized logging configuration for the ballsimulator package.

Every module in the package uses ``logging.getLogger(__name__)`` so that logs
flow into a single hierarchical logger named ``ballsimulator``. Callers (the
CLI, tests, or library users) configure that logger once via
:func:`setup_logging`; if nobody configures it, the stdlib default applies and
no handler is attached, so log records are effectively silent (except for the
lastResort handler at WARNING, which writes to stderr).
"""

from __future__ import annotations

import logging
from typing import IO

__all__ = ["setup_logging", "get_logger"]

# The single root logger for the whole package. Sub-loggers
# (``ballsimulator.backend.simulation``, etc.) propagate to this one.
_PACKAGE_LOGGER = "ballsimulator"

_DEFAULT_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def setup_logging(
    level: int | str = logging.INFO, *, stream: IO[str] | None = None, fmt: str = _DEFAULT_FORMAT
) -> logging.Logger:
    """Configure the ``ballsimulator`` logger.

    Parameters
    ----------
    level
        Threshold for the package logger. Accepts an ``int`` (e.g.
        ``logging.DEBUG``) or a name (``"DEBUG"``, ``"INFO"``, ...).
    stream
        Stream to attach a handler to. Defaults to ``sys.stderr`` to match the
        previous ``print(..., file=sys.stderr)`` behavior for user-facing
        diagnostics.
    fmt
        ``logging.Formatter`` format string.

    Returns
    -------
    logging.Logger
        The configured ``ballsimulator`` logger, so callers can further tweak
        it if needed.
    """

    logger = logging.getLogger(_PACKAGE_LOGGER)
    # Normalize string levels to uppercase so callers can pass "debug",
    # "Debug", or "DEBUG" interchangeably (stdlib only accepts the latter).
    if isinstance(level, str):
        level = level.upper()
    logger.setLevel(level)

    # Replace any existing handlers we added so repeated calls (e.g. in tests)
    # don't stack duplicates. We only touch handlers we own; user-attached
    # handlers are left alone.
    for h in list(logger.handlers):
        if getattr(h, "_ballsimulator_owned", False):
            logger.removeHandler(h)

    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter(fmt))
    handler.setLevel(level)
    handler._ballsimulator_owned = True  # type: ignore[attr-defined]
    logger.addHandler(handler)

    # Don't propagate to the root logger: we own our own handler and don't want
    # double-printing if the root logger is also configured.
    logger.propagate = False
    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the ``ballsimulator`` namespace.

    Prefer calling :func:`logging.getLogger(__name__)` directly in modules —
    this helper exists for places that need a logger from a non-``__name__``
    context (e.g. a dynamically built string).
    """

    if not name.startswith(_PACKAGE_LOGGER):
        name = f"{_PACKAGE_LOGGER}.{name}"
    return logging.getLogger(name)
