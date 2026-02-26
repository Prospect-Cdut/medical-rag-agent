from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.models.schemas import LoginRequest, LoginResponse
from app.services.auth_service import (
    authenticate_user,
    issue_dev_token,
    issue_jwt_token,
)

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    role = authenticate_user(payload.username, payload.password)
    if role is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if settings.auth_mode.lower() == "jwt":
        token = issue_jwt_token(payload.username, role)
        return LoginResponse(
            access_token=token,
            role=role,
            token_type="bearer",
            expires_in=settings.jwt_expire_minutes * 60,
        )

    return LoginResponse(
        access_token=issue_dev_token(payload.username, role),
        role=role,
        token_type="bearer",
        expires_in=settings.jwt_expire_minutes * 60,
    )
