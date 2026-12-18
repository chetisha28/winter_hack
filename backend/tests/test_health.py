"""Tests for /api/v1/health, environment config loading, and CORS."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import get_settings


def test_settings_load_from_env() -> None:
    settings = get_settings()
    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.jwt_algorithm
    assert settings.jwt_access_token_expire_minutes > 0


def test_health_check_connected(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["service"] == "SplitMate API"


def test_health_check_degraded_when_db_unavailable(client: TestClient) -> None:
    with patch("app.main.check_db_connection", return_value=False):
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"


def test_cors_allows_vite_localhost_5173(client: TestClient) -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
