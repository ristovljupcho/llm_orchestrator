import os
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from data.chat_history import create_conversation, delete_conversation, ensure_conversation, get_conversation_detail, list_conversations, store_pipeline_result
from data.db import get_session, init_database
from core.langfuse_client import get_project_url, get_trace_url
from pipelines.full_pipeline import run_full_pipeline

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
README_PATH = ROOT_DIR / "README.md"
SERVE_FRONTEND = os.getenv("SERVE_FRONTEND", "true").lower() == "true"
CONTAINER_NAMES = [
    "front-end",
    "groq-orchestrator",
    "database",
    "groq-expert-service",
    "groq-critic-1-service",
    "groq-critic-2-service",
    "groq-revisioner-service",
    "groq-summarizer-service",
]
PROTECTED_CONTAINERS = {"groq-orchestrator", "database"}
ALLOWED_CONTAINER_ACTIONS = {"start", "stop", "restart"}
ACTION_COOLDOWN_SECONDS = int(os.getenv("CONTAINER_ACTION_COOLDOWN_SECONDS", "8"))
AUDIT_LOG_LIMIT = int(os.getenv("CONTAINER_AUDIT_LOG_LIMIT", "500"))
_last_action_at: dict[str, float] = {}
_audit_log = deque(maxlen=AUDIT_LOG_LIMIT)
_container_lock = Lock()


class PipelineRequest(BaseModel):
    """Payload schema for running the Groq pipeline."""

    question: str = Field(..., min_length=1, description="User question to send through the pipeline.")
    conversation_id: str | None = Field(default=None, description="Optional existing conversation identifier.")


class PipelineResponse(BaseModel):
    """Response schema with all intermediate agent outputs."""

    conversation_id: str
    question: str
    expert_technical: str
    expert_alternative: str
    critic_1: str
    critic_2: str
    revised_answer: str
    summary: str
    user_message_id: str
    assistant_message_id: str
    trace_id: str | None = None
    trace_url: str | None = None


class ContainerActionRequest(BaseModel):
    action: str = Field(..., description="Container action: start, stop, restart")


class ConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=160)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_docker_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.year <= 1:
            return None
        return parsed.astimezone(timezone.utc)
    except Exception:
        return None


def _cooldown_remaining_seconds(container_name: str, now_ts: float | None = None) -> int:
    if ACTION_COOLDOWN_SECONDS <= 0:
        return 0
    ts_now = now_ts if now_ts is not None else time.time()
    last_ts = _last_action_at.get(container_name)
    if last_ts is None:
        return 0
    remaining = ACTION_COOLDOWN_SECONDS - int(ts_now - last_ts)
    return remaining if remaining > 0 else 0


def _append_audit(
    container_name: str,
    action: str,
    result: str,
    detail: str | None = None,
    state_before: str | None = None,
    state_after: str | None = None,
):
    with _container_lock:
        _audit_log.append(
            {
                "timestamp": _utc_now_iso(),
                "container": container_name,
                "action": action,
                "result": result,
                "detail": detail,
                "state_before": state_before,
                "state_after": state_after,
            }
        )


def _find_container(client, name: str):
    found = [
        c
        for c in client.containers.list(all=True, filters={"name": name})
        if c.name == name
    ]
    return found[0] if found else None


def _build_container_snapshot(name: str, c=None) -> dict:
    if c is None:
        return {
            "name": name,
            "state": "not_found",
            "status": "not found",
            "health": None,
            "uptime_seconds": None,
            "started_at": None,
            "restart_count": 0,
            "protected": name in PROTECTED_CONTAINERS,
            "cooldown_remaining_seconds": _cooldown_remaining_seconds(name),
        }

    c.reload()
    attrs = c.attrs if isinstance(c.attrs, dict) else {}
    state_obj = attrs.get("State", {}) if isinstance(attrs, dict) else {}
    health_obj = state_obj.get("Health", {}) if isinstance(state_obj, dict) else {}
    state_status = state_obj.get("Status", c.status or "unknown")
    started_at = _parse_docker_ts(state_obj.get("StartedAt")) if isinstance(state_obj, dict) else None
    uptime_seconds = None
    if started_at and state_status == "running":
        uptime_seconds = max(0, int((datetime.now(timezone.utc) - started_at).total_seconds()))

    restart_count_raw = attrs.get("RestartCount", 0) if isinstance(attrs, dict) else 0
    try:
        restart_count = int(restart_count_raw)
    except Exception:
        restart_count = 0

    return {
        "name": c.name,
        "state": state_status,
        "status": c.status or "unknown",
        "health": health_obj.get("Status"),
        "uptime_seconds": uptime_seconds,
        "started_at": started_at.isoformat() if started_at else None,
        "restart_count": restart_count,
        "protected": c.name in PROTECTED_CONTAINERS,
        "cooldown_remaining_seconds": _cooldown_remaining_seconds(c.name),
    }


def get_container_states() -> dict:
    checked_at = _utc_now_iso()
    client = None
    try:
        import docker
    except Exception as exc:
        return {
            "available": False,
            "checked_at": checked_at,
            "containers": [],
            "error": f"Docker SDK not available: {exc}",
        }

    try:
        client = docker.from_env()
        containers = []
        for name in CONTAINER_NAMES:
            c = _find_container(client, name)
            containers.append(_build_container_snapshot(name, c))

        return {
            "available": True,
            "checked_at": checked_at,
            "containers": containers,
            "error": None,
        }
    except Exception as exc:
        return {
            "available": False,
            "checked_at": checked_at,
            "containers": [],
            "error": str(exc),
        }
    finally:
        try:
            client.close()
        except Exception:
            pass


def run_container_action(container_name: str, action: str) -> dict:
    if container_name not in CONTAINER_NAMES:
        _append_audit(container_name, action, "rejected", detail="unknown_container")
        raise HTTPException(status_code=404, detail=f"Unknown container '{container_name}'")
    if container_name in PROTECTED_CONTAINERS:
        _append_audit(container_name, action, "rejected", detail="protected_container")
        raise HTTPException(status_code=403, detail=f"Container '{container_name}' is protected")
    if action not in ALLOWED_CONTAINER_ACTIONS:
        _append_audit(container_name, action, "rejected", detail="unsupported_action")
        raise HTTPException(status_code=400, detail=f"Unsupported action '{action}'")

    with _container_lock:
        cooldown_left = _cooldown_remaining_seconds(container_name)
        if cooldown_left <= 0:
            _last_action_at[container_name] = time.time()
    if cooldown_left > 0:
        _append_audit(
            container_name,
            action,
            "rejected",
            detail=f"cooldown_active:{cooldown_left}s",
        )
        raise HTTPException(
            status_code=429,
            detail=f"Cooldown active for '{container_name}'. Try again in {cooldown_left}s.",
        )

    client = None
    try:
        import docker
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Docker SDK not available: {exc}") from exc

    try:
        client = docker.from_env()
        c = _find_container(client, container_name)
        if c is None:
            _append_audit(container_name, action, "failed", detail="container_not_found")
            raise HTTPException(status_code=404, detail=f"Container '{container_name}' not found")

        before = _build_container_snapshot(container_name, c)

        if action == "start" and c.status != "running":
            c.start()
        elif action == "stop" and c.status == "running":
            c.stop(timeout=10)
        elif action == "restart":
            c.restart(timeout=10)

        after = _build_container_snapshot(container_name, c)
        _append_audit(
            container_name,
            action,
            "success",
            state_before=before.get("state"),
            state_after=after.get("state"),
        )
        return {
            "action": action,
            "cooldown_seconds": ACTION_COOLDOWN_SECONDS,
            **after,
        }
    except HTTPException:
        raise
    except Exception as exc:
        _append_audit(container_name, action, "failed", detail=str(exc))
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        try:
            client.close()
        except Exception:
            pass


app = FastAPI(
    title="LLM Orchestrator API",
    description="Expose the multi-agent Groq pipeline over HTTP.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    init_database()


@app.get("/health", tags=["system"])
def health_check():
    """Simple health-check endpoint for load balancers."""
    return {"status": "ok"}


@app.get("/api/docs", tags=["docs"])
def get_docs():
    """Return README.md content for the Docs page."""
    if not README_PATH.is_file():
        raise HTTPException(status_code=404, detail="README not found")
    try:
        content = README_PATH.read_text(encoding="utf-8")
        return {"content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/api/integrations/langfuse", tags=["system"])
def get_langfuse_config():
    project_url = get_project_url()
    return {
        "enabled": bool(project_url),
        "project_url": project_url,
    }


@app.get("/api/conversations", tags=["chat"])
def get_conversations():
    with get_session() as session:
        return {
            "items": list_conversations(session),
        }


@app.post("/api/conversations", tags=["chat"])
def post_conversation(payload: ConversationCreateRequest):
    with get_session() as session:
        conversation = create_conversation(session, title=payload.title)
        return {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat(),
            "message_count": 0,
        }


@app.get("/api/conversations/{conversation_id}", tags=["chat"])
def get_conversation(conversation_id: str):
    with get_session() as session:
        detail = get_conversation_detail(session, conversation_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return detail


@app.delete("/api/conversations/{conversation_id}", tags=["chat"])
def remove_conversation(conversation_id: str):
    with get_session() as session:
        deleted = delete_conversation(session, conversation_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"deleted": True, "id": conversation_id}


@app.get("/api/containers/status", tags=["system"])
def container_status():
    """Return Docker container runtime states for the local stack."""
    return get_container_states()


@app.post("/api/containers/{container_name}/action", tags=["system"])
def container_action(container_name: str, payload: ContainerActionRequest):
    """Run a container action (start, stop, restart) for managed services except protected ones."""
    return run_container_action(container_name, payload.action.lower().strip())


@app.get("/api/containers/audit", tags=["system"])
def container_audit(limit: int = Query(default=100, ge=1, le=500)):
    with _container_lock:
        entries = list(_audit_log)
    return {
        "generated_at": _utc_now_iso(),
        "items": entries[-limit:][::-1],
    }


@app.post("/pipeline", response_model=PipelineResponse, tags=["pipeline"])
def run_pipeline(payload: PipelineRequest):
    try:
        if payload.conversation_id:
            with get_session() as session:
                conversation = ensure_conversation(session, payload.conversation_id)
                if conversation is None:
                    raise HTTPException(status_code=404, detail="Conversation not found")

        result = run_full_pipeline(payload.question)
        trace_id = result.get("trace_id")
        trace_url = get_trace_url(trace_id) if trace_id else None
        with get_session() as session:
            conversation, user_message, assistant_message, _pipeline_run = store_pipeline_result(
                session,
                question=payload.question,
                result=result,
                conversation_id=payload.conversation_id,
            )
        return {
            "conversation_id": conversation.id,
            "question": payload.question,
            **result,
            "user_message_id": user_message.id,
            "assistant_message_id": assistant_message.id,
            "trace_url": trace_url,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if SERVE_FRONTEND and FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
