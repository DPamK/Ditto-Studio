"""Tests for Ditto Studio logging setup."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from ditto_studio.utils.config import LogConfig
from ditto_studio.utils.logging import configure_logging, get_logger


def test_configure_logging_writes_text_log(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "ditto.log"
    logger = configure_logging(
        LogConfig(level="INFO", file=str(log_file), format="text", console=False),
        logger_name="ditto_studio.test_text",
    )

    logger.info("hello text log")

    for handler in logger.handlers:
        handler.flush()

    assert log_file.exists()
    assert "INFO [ditto_studio.test_text] hello text log" in log_file.read_text(encoding="utf-8")


def test_configure_logging_writes_json_log(tmp_path: Path) -> None:
    log_file = tmp_path / "ditto.jsonl"
    logger = configure_logging(
        LogConfig(level="DEBUG", file=str(log_file), format="json", console=False),
        logger_name="ditto_studio.test_json",
    )

    logger.debug("hello json log")

    for handler in logger.handlers:
        handler.flush()

    payload = json.loads(log_file.read_text(encoding="utf-8").strip())
    assert payload["level"] == "DEBUG"
    assert payload["logger"] == "ditto_studio.test_json"
    assert payload["message"] == "hello json log"
    assert payload["module"] == "test_logging"


def test_configure_logging_replaces_managed_handlers(tmp_path: Path) -> None:
    log_file = tmp_path / "ditto.log"
    log_config = LogConfig(level="INFO", file=str(log_file), console=False)

    logger = configure_logging(log_config, logger_name="ditto_studio.test_idempotent")
    first_handlers = list(logger.handlers)
    logger = configure_logging(log_config, logger_name="ditto_studio.test_idempotent")

    assert len(logger.handlers) == 1
    assert logger.handlers != first_handlers


def test_configure_logging_keeps_unmanaged_handlers(tmp_path: Path) -> None:
    logger = logging.getLogger("ditto_studio.test_unmanaged")
    unmanaged_handler = logging.NullHandler()
    logger.addHandler(unmanaged_handler)

    try:
        configure_logging(
            LogConfig(level="INFO", file=str(tmp_path / "ditto.log"), console=False),
            logger_name="ditto_studio.test_unmanaged",
        )

        assert unmanaged_handler in logger.handlers
    finally:
        logger.removeHandler(unmanaged_handler)


def test_get_logger_returns_child_logger() -> None:
    logger = get_logger("provider.openai")

    assert logger.name == "ditto_studio.provider.openai"
