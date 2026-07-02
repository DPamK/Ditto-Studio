"""Logging setup utilities for Ditto Studio."""

from __future__ import annotations

import json
import logging
from logging import Handler, LogRecord, StreamHandler
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from ditto_studio.utils.config import DittoConfig, LogConfig, get_config

LOGGER_NAME = "ditto_studio"
_DITTO_HANDLER_MARKER = "_ditto_studio_managed"
_TEXT_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class JsonFormatter(logging.Formatter):
    """Format log records as one compact JSON object per line."""

    def format(self, record: LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack"] = self.formatStack(record.stack_info)

        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(
    config: DittoConfig | LogConfig | None = None,
    *,
    logger_name: str = LOGGER_NAME,
    force: bool = True,
) -> logging.Logger:
    """Configure and return the Ditto Studio application logger.

    Args:
        config: Full application config, log config, or ``None`` to load the default config.
        logger_name: Logger namespace to configure.
        force: Replace handlers previously installed by this module when true.
    """

    log_config = _coerce_log_config(config)
    level = _parse_log_level(log_config.level)
    formatter = _build_formatter(log_config.format)
    logger = logging.getLogger(logger_name)

    if force:
        _remove_managed_handlers(logger)
    elif _has_managed_handler(logger):
        return logger

    logger.setLevel(level)
    logger.propagate = False

    if log_config.console:
        _add_handler(logger, StreamHandler(), formatter, level)

    if log_config.file:
        file_handler = _build_file_handler(log_config)
        _add_handler(logger, file_handler, formatter, level)

    if not logger.handlers:
        _add_handler(logger, logging.NullHandler(), formatter, level)

    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a Ditto Studio logger or child logger."""

    if not name:
        return logging.getLogger(LOGGER_NAME)
    if name == LOGGER_NAME or name.startswith(f"{LOGGER_NAME}."):
        return logging.getLogger(name)
    return logging.getLogger(f"{LOGGER_NAME}.{name}")


def _coerce_log_config(config: DittoConfig | LogConfig | None) -> LogConfig:
    if config is None:
        return get_config().logging
    if isinstance(config, DittoConfig):
        return config.logging
    return config


def _build_formatter(format_name: str) -> logging.Formatter:
    if format_name == "json":
        return JsonFormatter(datefmt=_DATE_FORMAT)
    if format_name == "text":
        return logging.Formatter(_TEXT_FORMAT, datefmt=_DATE_FORMAT)
    raise ValueError("Log format must be 'text' or 'json'")


def _parse_log_level(level_name: str) -> int:
    level = logging.getLevelNamesMapping().get(level_name.upper())
    if level is not None:
        return level
    raise ValueError(f"Unknown log level: {level_name}")


def _build_file_handler(config: LogConfig) -> Handler:
    log_path = Path(config.file).expanduser()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if config.max_bytes > 0:
        return RotatingFileHandler(
            log_path,
            maxBytes=config.max_bytes,
            backupCount=config.backup_count,
            encoding="utf-8",
        )
    return logging.FileHandler(log_path, encoding="utf-8")


def _add_handler(
    logger: logging.Logger,
    handler: Handler,
    formatter: logging.Formatter,
    level: int,
) -> None:
    handler.setLevel(level)
    handler.setFormatter(formatter)
    setattr(handler, _DITTO_HANDLER_MARKER, True)
    logger.addHandler(handler)


def _remove_managed_handlers(logger: logging.Logger) -> None:
    for handler in list(logger.handlers):
        if getattr(handler, _DITTO_HANDLER_MARKER, False):
            logger.removeHandler(handler)
            handler.close()


def _has_managed_handler(logger: logging.Logger) -> bool:
    return any(getattr(handler, _DITTO_HANDLER_MARKER, False) for handler in logger.handlers)
