from app.models.schemas import RoleType

# Development-only test accounts.
USERS: dict[str, dict[str, str]] = {
    "doctor_demo": {"password": "demo123", "role": "doctor"},
    "student_demo": {"password": "demo123", "role": "medical_student"},
    "research_demo": {"password": "demo123", "role": "researcher"},
}


def authenticate_user(username: str, password: str) -> RoleType | None:
    user = USERS.get(username)
    if not user:
        return None

    if user["password"] != password:
        return None

    return user["role"]  # type: ignore[return-value]


def issue_dev_token(username: str, role: RoleType) -> str:
    return f"dev-token::{username}::{role}"
