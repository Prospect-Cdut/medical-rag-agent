from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.services.audit import (
    build_request_audit_record,
    get_start_time,
    write_audit_log,
)

app = FastAPI(title="Medical RAG Agent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def audit_middleware(request: Request, call_next):
    start = get_start_time()
    response = await call_next(request)
    record = build_request_audit_record(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        elapsed_ms=(get_start_time() - start) * 1000,
        authorization=request.headers.get("authorization"),
    )
    write_audit_log(record)
    return response


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
