from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.services.auth_service import optional_user_from_auth_header


def write_audit_log(record: dict[str, Any]) -> None:
    if not settings.audit_enabled:
        return

    path = Path(settings.audit_log_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def build_request_audit_record(
    method: str,
    path: str,
    status_code: int,
    elapsed_ms: float,
    authorization: str | None = None,
) -> dict[str, Any]:
    user_claims = optional_user_from_auth_header(authorization)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "method": method,
        "path": path,
        "status_code": status_code,
        "elapsed_ms": round(elapsed_ms, 2),
        "user": user_claims.get("sub") if user_claims else None,
        "role": user_claims.get("role") if user_claims else None,
    }


def get_start_time() -> float:
    return time.perf_counter()
