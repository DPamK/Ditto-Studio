"""Tests for the public application entry point."""

from fastapi.testclient import TestClient

from ditto_studio.main import app


def test_health_check_returns_ok() -> None:
    """The base application exposes a health endpoint."""
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
