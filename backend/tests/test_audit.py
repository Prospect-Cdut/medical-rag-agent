from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def test_audit_log_written(monkeypatch, tmp_path: Path) -> None:
    log_path = tmp_path / "audit.jsonl"
    monkeypatch.setattr(settings, "audit_enabled", True)
    monkeypatch.setattr(settings, "audit_log_path", str(log_path))

    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    assert log_path.exists()
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 1
    assert '"path": "/api/v1/health"' in lines[-1]
