from typing import Literal

from pydantic import BaseModel, Field

RoleType = Literal["doctor", "medical_student", "researcher"]
LanguageType = Literal["zh", "en"]


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    role: RoleType
    token_type: str = "bearer"
    expires_in: int = 0


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
    role: RoleType
    language: LanguageType = "zh"
    session_id: str | None = None


class Citation(BaseModel):
    title: str
    source: str


class ChatResponse(BaseModel):
    suspected_diagnoses: list[str]
    evidence: list[str]
    recommended_exams: list[str]
    initial_management: list[str]
    drug_cautions: list[str]
    red_flags: list[str]
    citations: list[Citation]
    disclaimer: str | None = None
    session_id: str | None = None


class SessionHistoryResponse(BaseModel):
    session_id: str
    message_count: int
    messages: list[dict]
