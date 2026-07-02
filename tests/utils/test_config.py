"""Tests for shared configuration loading."""

from pathlib import Path

import pytest

from ditto_studio.utils.config import get_config


def test_get_config_loads_logging_settings_from_toml(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config_path = tmp_path / "config.toml"
    log_path = tmp_path / "ditto.log"
    config_path.write_text(
        "\n".join(
            [
                "[core]",
                'host = "0.0.0.0"',
                "port = 9000",
                "",
                "[logging]",
                'level = "DEBUG"',
                f'file = "{log_path}"',
                'format = "json"',
                "console = false",
                "max_bytes = 1024",
                "backup_count = 2",
            ]
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("DITTO_CONFIG_PATH", str(config_path))

    config = get_config()

    assert config.host == "0.0.0.0"
    assert config.port == 9000
    assert config.logging.level == "DEBUG"
    assert config.logging.file == str(log_path)
    assert config.logging.format == "json"
    assert config.logging.console is False
    assert config.logging.max_bytes == 1024
    assert config.logging.backup_count == 2


def test_get_config_env_overrides_logging_settings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DITTO_CONFIG_PATH", str(tmp_path / "missing.toml"))
    monkeypatch.setenv("DITTO_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("DITTO_LOG_FILE", str(tmp_path / "env.log"))
    monkeypatch.setenv("DITTO_LOG_FORMAT", "json")
    monkeypatch.setenv("DITTO_LOG_CONSOLE", "off")
    monkeypatch.setenv("DITTO_LOG_MAX_BYTES", "0")
    monkeypatch.setenv("DITTO_LOG_BACKUP_COUNT", "0")

    config = get_config()

    assert config.logging.level == "WARNING"
    assert config.logging.file == str(tmp_path / "env.log")
    assert config.logging.format == "json"
    assert config.logging.console is False
    assert config.logging.max_bytes == 0
    assert config.logging.backup_count == 0


def test_get_config_rejects_invalid_log_format(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text("[logging]\nformat = \"xml\"\n", encoding="utf-8")
    monkeypatch.setenv("DITTO_CONFIG_PATH", str(config_path))

    with pytest.raises(SystemExit, match="logging.format"):
        get_config()
