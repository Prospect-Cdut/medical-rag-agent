from __future__ import annotations

import json
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse

from app.agents.medical_agent import MedicalAgent
from app.core.config import settings
from app.models.schemas import ChatRequest, ChatResponse, SessionHistoryResponse
from app.services.auth_service import get_token_from_header, parse_token
from app.services.disclaimer import maybe_add_disclaimer
from app.services.policy_guard import enforce_role_policy
from app.services.session_store import session_store
from app.services.slot_extractor import extract_medical_slots

router = APIRouter(tags=["chat"])
agent = MedicalAgent()


def _enforce_auth_if_needed(payload: ChatRequest, authorization: str | None) -> None:
    if not settings.require_auth_on_chat:
        return

    token = get_token_from_header(authorization)
    claims = parse_token(token)
    token_role = claims.get("role")
    if token_role != payload.role:
        raise HTTPException(status_code=403, detail="Token role does not match request role")


async def _build_response(
    payload: ChatRequest,
    history: list[dict],
) -> ChatResponse:
    slots = extract_medical_slots(payload.query)
    result = await agent.run(
        query=payload.query,
        role=payload.role,
        language=payload.language,
        slots=slots,
        chat_history=history,
    )

    result = enforce_role_policy(result, role=payload.role, language=payload.language)
    result.disclaimer = maybe_add_disclaimer(
        role=payload.role,
        initial_management=result.initial_management,
        language=payload.language,
    )
    return result


def _persist_session(
    session_id: str,
    payload: ChatRequest,
    result: ChatResponse,
) -> None:
    session_store.append_user_message(
        session_id=session_id,
        query=payload.query,
        role=payload.role,
        language=payload.language,
    )
    session_store.append_assistant_message(
        session_id=session_id,
        payload=result.model_dump(),
    )


@router.post("/chat/ask", response_model=ChatResponse)
async def ask(payload: ChatRequest, authorization: str | None = Header(default=None)) -> ChatResponse:
    _enforce_auth_if_needed(payload, authorization)
    session_id = session_store.resolve_session_id(payload.session_id)
    history = session_store.get_history(session_id)
    result = await _build_response(payload, history)
    result.session_id = session_id
    _persist_session(session_id, payload, result)
    return result


@router.post("/chat/stream")
async def stream(payload: ChatRequest, authorization: str | None = Header(default=None)) -> StreamingResponse:
    _enforce_auth_if_needed(payload, authorization)
    session_id = session_store.resolve_session_id(payload.session_id)
    history = session_store.get_history(session_id)
    result = await _build_response(payload, history)
    result.session_id = session_id
    _persist_session(session_id, payload, result)

    async def event_generator() -> AsyncGenerator[str, None]:
        data = result.model_dump()
        ordered_fields = [
            "session_id",
            "suspected_diagnoses",
            "evidence",
            "recommended_exams",
            "initial_management",
            "drug_cautions",
            "red_flags",
            "citations",
            "disclaimer",
        ]
        for field in ordered_fields:
            value = data.get(field)
            if value is None:
                continue
            yield f"data: {json.dumps({'field': field, 'content': value}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/chat/history/{session_id}", response_model=SessionHistoryResponse)
async def get_history(session_id: str) -> SessionHistoryResponse:
    messages = session_store.get_history(session_id)
    return SessionHistoryResponse(
        session_id=session_id,
        message_count=len(messages),
        messages=messages,
    )


@router.delete("/chat/history/{session_id}")
async def clear_history(session_id: str) -> dict[str, str | bool]:
    cleared = session_store.clear_history(session_id)
    return {"session_id": session_id, "cleared": cleared}
