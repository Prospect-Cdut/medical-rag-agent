from fastapi.testclient import TestClient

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


def test_login_fail() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "doctor_demo", "password": "bad"},
    )
    assert response.status_code == 401
