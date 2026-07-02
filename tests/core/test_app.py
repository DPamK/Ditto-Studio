"""Tests for the Ditto Studio core application."""

from pathlib import Path

import pytest

from ditto_studio.core.app import CoreApp


async def test_core_app_handles_ping(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DITTO_CONFIG_PATH", str(tmp_path / "missing.toml"))
    monkeypatch.setenv("DITTO_LOG_FILE", str(tmp_path / "core.log"))
    monkeypatch.setenv("DITTO_LOG_CONSOLE", "false")

    app = CoreApp()

    response = await app._handle_ping({"client": "pytest"})

    assert response.server_version
    assert response.uptime_ms >= 0
    assert response.received_at.endswith("+00:00")
