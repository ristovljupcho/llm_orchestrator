from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from data.db_models import Conversation, Message, PipelineRun
from core.langfuse_client import get_trace_url


DEFAULT_CONVERSATION_TITLE = "New conversation"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def build_conversation_title(question: str, max_length: int = 72) -> str:
    cleaned = " ".join((question or "").strip().split())
    if not cleaned:
        return DEFAULT_CONVERSATION_TITLE
    if len(cleaned) <= max_length:
        return cleaned
    return cleaned[: max_length - 3].rstrip() + "..."


def serialize_conversation(conversation: Conversation, message_count: int | None = None) -> dict:
    return {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
        "message_count": message_count if message_count is not None else len(conversation.messages),
    }


def serialize_message(message: Message) -> dict:
    return {
        "id": message.id,
        "conversation_id": message.conversation_id,
        "role": message.role,
        "content": message.content,
        "created_at": message.created_at.isoformat(),
    }


def serialize_pipeline_run(pipeline_run: PipelineRun | None) -> dict | None:
    if pipeline_run is None:
        return None
    outputs = dict(pipeline_run.intermediate_outputs or {})
    return {
        **outputs,
        "id": pipeline_run.id,
        "conversation_id": pipeline_run.conversation_id,
        "user_message_id": pipeline_run.user_message_id,
        "assistant_message_id": pipeline_run.assistant_message_id,
        "trace_id": pipeline_run.trace_id,
        "trace_url": get_trace_url(pipeline_run.trace_id) if pipeline_run.trace_id else None,
        "created_at": pipeline_run.created_at.isoformat(),
    }


def ensure_conversation(session: Session, conversation_id: str) -> Conversation | None:
    if not conversation_id:
        return None
    return session.get(Conversation, conversation_id)


def create_conversation(session: Session, title: str | None = None) -> Conversation:
    conversation = Conversation(title=(title or DEFAULT_CONVERSATION_TITLE).strip() or DEFAULT_CONVERSATION_TITLE)
    session.add(conversation)
    session.flush()
    session.refresh(conversation)
    return conversation


def list_conversations(session: Session) -> list[dict]:
    stmt = (
        select(
            Conversation,
            func.count(Message.id).label("message_count"),
        )
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
    )
    rows = session.execute(stmt).all()
    return [serialize_conversation(conversation, message_count=message_count) for conversation, message_count in rows]


def get_conversation_detail(session: Session, conversation_id: str) -> dict | None:
    stmt = (
        select(Conversation)
        .options(
            selectinload(Conversation.messages),
            selectinload(Conversation.pipeline_runs),
        )
        .where(Conversation.id == conversation_id)
    )
    conversation = session.execute(stmt).scalar_one_or_none()
    if conversation is None:
        return None

    latest_pipeline_run = conversation.pipeline_runs[-1] if conversation.pipeline_runs else None
    return {
        "conversation": serialize_conversation(conversation),
        "messages": [serialize_message(message) for message in conversation.messages],
        "latest_pipeline_run": serialize_pipeline_run(latest_pipeline_run),
    }


def delete_conversation(session: Session, conversation_id: str) -> bool:
    conversation = ensure_conversation(session, conversation_id)
    if conversation is None:
        return False
    session.delete(conversation)
    session.flush()
    return True


def store_pipeline_result(
    session: Session,
    *,
    question: str,
    result: dict,
    conversation_id: str | None = None,
) -> tuple[Conversation, Message, Message, PipelineRun]:
    conversation = ensure_conversation(session, conversation_id) if conversation_id else None
    if conversation is None:
        conversation = create_conversation(session, title=build_conversation_title(question))

    session.refresh(conversation)
    if conversation.title == DEFAULT_CONVERSATION_TITLE and not conversation.messages:
        conversation.title = build_conversation_title(question)

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=question,
    )
    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result.get("summary", ""),
    )
    conversation.updated_at = utc_now()

    intermediate_outputs = {
        "question": question,
        "expert_technical": result.get("expert_technical", ""),
        "expert_alternative": result.get("expert_alternative", ""),
        "critic_1": result.get("critic_1", ""),
        "critic_2": result.get("critic_2", ""),
        "revised_answer": result.get("revised_answer", ""),
        "summary": result.get("summary", ""),
    }

    session.add(user_message)
    session.add(assistant_message)
    session.flush()

    pipeline_run = PipelineRun(
        conversation_id=conversation.id,
        user_message_id=user_message.id,
        assistant_message_id=assistant_message.id,
        intermediate_outputs=intermediate_outputs,
        trace_id=result.get("trace_id"),
    )
    session.add(pipeline_run)
    session.flush()

    session.refresh(conversation)
    session.refresh(user_message)
    session.refresh(assistant_message)
    session.refresh(pipeline_run)
    return conversation, user_message, assistant_message, pipeline_run
