from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Header, HTTPException

from app.core.config import settings
from app.models.schemas import RoleType

# Development-only test accounts.
USERS: dict[str, dict[str, str]] = {
    "doctor_demo": {"password": "demo123", "role": "doctor"},
    "student_demo": {"password": "demo123", "role": "medical_student"},
    "research_demo": {"password": "demo123", "role": "researcher"},
}


def authenticate_user(username: str, password: str) -> RoleType | None:
    user = USERS.get(username)
    if not user or user["password"] != password:
        return None
    return user["role"]  # type: ignore[return-value]


def issue_dev_token(username: str, role: RoleType) -> str:
    return f"dev-token::{username}::{role}"


def issue_jwt_token(username: str, role: RoleType) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def parse_token(token: str) -> dict[str, Any]:
    if token.startswith("dev-token::"):
        parts = token.split("::")
        if len(parts) != 3:
            raise HTTPException(status_code=401, detail="Invalid dev token")
        return {"sub": parts[1], "role": parts[2]}

    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}") from exc


def get_token_from_header(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        raise HTTPException(status_code=401, detail="Authorization must be Bearer token")
    token = authorization[len(prefix) :].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Empty bearer token")
    return token


def optional_user_from_auth_header(authorization: str | None) -> dict[str, Any] | None:
    if not authorization:
        return None
    try:
        token = get_token_from_header(authorization)
        return parse_token(token)
    except HTTPException:
        return None


def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    token = get_token_from_header(authorization)
    payload = parse_token(token)
    role = payload.get("role")
    if role not in {"doctor", "medical_student", "researcher"}:
        raise HTTPException(status_code=401, detail="Token missing valid role")
    return payload
