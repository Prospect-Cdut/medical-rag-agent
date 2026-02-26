from fastapi.testclient import TestClient

import app.api.chat as chat_api
from app.core.config import settings
from app.main import app


def _mock_mcp(monkeypatch) -> None:
    async def _fake_query_knowledge_hub(*args, **kwargs):
        return [{"title": "mock-guideline", "source": "mock://source", "snippet": ""}]

    monkeypatch.setattr(chat_api.agent.mcp, "query_knowledge_hub", _fake_query_knowledge_hub)


def test_chat_doctor_has_disclaimer_and_session_id(monkeypatch) -> None:
    _mock_mcp(monkeypatch)
    client = TestClient(app)
    response = client.post(
        "/api/v1/chat/ask",
        json={
            "query": "Patient has fever and cough for 3 days with fatigue",
            "role": "doctor",
            "language": "zh",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["disclaimer"] is not None
    assert payload["session_id"] is not None
    assert len(payload["suspected_diagnoses"]) >= 1
    assert len(payload["citations"]) >= 1


def test_chat_researcher_no_treatment_disclaimer(monkeypatch) -> None:
    _mock_mcp(monkeypatch)
    client = TestClient(app)
    response = client.post(
        "/api/v1/chat/ask",
        json={
            "query": "Please summarize evidence for community acquired pneumonia",
            "role": "researcher",
            "language": "en",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["initial_management"] == []
    assert payload["disclaimer"] is None


def test_chat_invalid_role_rejected(monkeypatch) -> None:
    _mock_mcp(monkeypatch)
    client = TestClient(app)
    response = client.post(
        "/api/v1/chat/ask",
        json={
            "query": "test",
            "role": "admin",
            "language": "zh",
        },
    )
    assert response.status_code == 422


def test_chat_history_roundtrip(monkeypatch) -> None:
    _mock_mcp(monkeypatch)
    client = TestClient(app)
    ask_resp = client.post(
        "/api/v1/chat/ask",
        json={
            "query": "Night cough for 2 weeks",
            "role": "doctor",
            "language": "zh",
        },
    )
    assert ask_resp.status_code == 200
    session_id = ask_resp.json()["session_id"]
    assert session_id

    history_resp = client.get(f"/api/v1/chat/history/{session_id}")
    assert history_resp.status_code == 200
    history_payload = history_resp.json()
    assert history_payload["session_id"] == session_id
    assert history_payload["message_count"] >= 2

    clear_resp = client.delete(f"/api/v1/chat/history/{session_id}")
    assert clear_resp.status_code == 200
    assert clear_resp.json()["cleared"] is True


def test_chat_stream_returns_sse_done(monkeypatch) -> None:
    _mock_mcp(monkeypatch)
    client = TestClient(app)
    resp = client.post(
        "/api/v1/chat/stream",
        json={
            "query": "Fever and cough with chronic condition",
            "role": "doctor",
            "language": "zh",
        },
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers.get("content-type", "")
    assert "data: [DONE]" in resp.text


def test_chat_auth_enforced_when_enabled(monkeypatch) -> None:
    _mock_mcp(monkeypatch)
    monkeypatch.setattr(settings, "require_auth_on_chat", True)

    client = TestClient(app)
    no_auth = client.post(
        "/api/v1/chat/ask",
        json={"query": "test", "role": "doctor", "language": "zh"},
    )
    assert no_auth.status_code == 401

    with_auth = client.post(
        "/api/v1/chat/ask",
        headers={"Authorization": "Bearer dev-token::doctor_demo::doctor"},
        json={"query": "test", "role": "doctor", "language": "zh"},
    )
    assert with_auth.status_code == 200

    bad_role = client.post(
        "/api/v1/chat/ask",
        headers={"Authorization": "Bearer dev-token::doctor_demo::doctor"},
        json={"query": "test", "role": "researcher", "language": "zh"},
    )
    assert bad_role.status_code == 403

    monkeypatch.setattr(settings, "require_auth_on_chat", False)
