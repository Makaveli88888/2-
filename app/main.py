import secrets
import uuid
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent import JokerAgent
from app.config import get_settings
from app.database import MemoryStore
from app.security import InMemoryRateLimiter, SecurityAuditLog
from app.ad_machine.api import router as ad_machine_router

settings = get_settings()
store = MemoryStore(settings.database_path)
agent = JokerAgent(store, settings.openai_api_key, settings.openai_model, settings.max_tool_rounds)
audit_log = SecurityAuditLog(settings.database_path)
rate_limiter = InMemoryRateLimiter(limit=settings.api_rate_limit_per_min)
app = FastAPI(title="JokerGodAl API", version="0.2.0",
              description="JokerGodAl assistant and JOKER AD MACHINE foundation.")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                   allow_credentials=False, allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])


def authorize(authorization: str | None = Header(default=None)):
    if not settings.joker_api_token:
        if settings.allow_insecure_dev:
            audit_log.append("auth", "api", "ALLOW_DEV_BYPASS", {"reason": "explicit insecure development mode"})
            return
        audit_log.append("auth", "api", "DENY", {"reason": "server token is not configured"})
        raise HTTPException(status_code=503, detail="API authentication is not configured")
    expected = f"Bearer {settings.joker_api_token}"
    if not authorization or not secrets.compare_digest(authorization, expected):
        audit_log.append("auth", "api", "DENY", {"reason": "missing or invalid bearer token"})
        raise HTTPException(status_code=401, detail="Unauthorized")
    audit_log.append("auth", "api", "ALLOW")


@app.middleware("http")
async def security_rate_limit(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        client_ip = request.client.host if request.client else "unknown"
        if not rate_limiter.allow(client_ip):
            audit_log.append("rate_limit", client_ip, "DENY", {"path": request.url.path})
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    return await call_next(request)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: str | None = Field(default=None, max_length=100)


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "JokerGodAl", "version": "0.2.0",
            "model_configured": bool(settings.openai_api_key),
            "telegram_configured": bool(settings.telegram_bot_token),
            "security": {"authentication_configured": bool(settings.joker_api_token),
                         "insecure_dev_mode": settings.allow_insecure_dev}}


@app.get("/api/tools", dependencies=[Depends(authorize)])
def list_tools():
    return {"tools": ["calculator", "current_time"], "mode": "read_only"}


@app.post("/api/chat", response_model=ChatResponse, dependencies=[Depends(authorize)])
def chat(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid.uuid4())
    try:
        return ChatResponse(conversation_id=conversation_id,
                            answer=agent.respond(conversation_id, request.message))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Błąd dostawcy modelu AI.") from exc


@app.get("/api/conversations/{conversation_id}", dependencies=[Depends(authorize)])
def get_conversation(conversation_id: str):
    return {"conversation_id": conversation_id, "messages": store.history(conversation_id, limit=100)}


@app.delete("/api/conversations/{conversation_id}", dependencies=[Depends(authorize)])
def clear_conversation(conversation_id: str):
    store.clear(conversation_id)
    return {"conversation_id": conversation_id, "deleted": True}


from app.predictive.api import router as predictive_router
app.include_router(predictive_router, dependencies=[Depends(authorize)])
app.include_router(ad_machine_router, dependencies=[Depends(authorize)])
