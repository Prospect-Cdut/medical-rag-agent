from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_login_success() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "doctor_demo", "password": "demo123"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["role"] == "doctor"
    assert payload["access_token"].startswith("dev-token::doctor_demo::doctor")
    assert payload["token_type"] == "bearer"
    assert payload["expires_in"] > 0


def test_login_fail() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "doctor_demo", "password": "bad"},
    )
    assert response.status_code == 401


def test_login_jwt_mode(monkeypatch) -> None:
    monkeypatch.setattr(settings, "auth_mode", "jwt")
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "doctor_demo", "password": "demo123"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    assert token.count(".") == 2
    monkeypatch.setattr(settings, "auth_mode", "dev")
