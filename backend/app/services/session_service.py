"""Session creation and serialization shared by API and demo flows."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import ConversationTranscript, UserSession
from app.services.demo_service import create_demo_session
from app.services.profile_service import serialize_business
from app.services.text_agent import get_transcript, welcome_message_for


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def serialize_session(session: UserSession, *, include_transcript: bool = False, db: Session | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": session.id,
        "user_identifier": session.user_identifier,
        "mode": session.mode,
        "language": session.language,
        "status": session.status,
        "business_id": session.business.id if session.business else None,
        "created_at": _iso(session.created_at),
        "updated_at": _iso(session.updated_at),
        "last_active_at": _iso(session.last_active_at),
    }
    if include_transcript:
        payload["transcript"] = get_transcript(db, session.id) if db is not None else []
        payload["business"] = serialize_business(session.business) if session.business else None
    return payload


def create_session(
    db: Session,
    *,
    language: str = "en",
    mode: str = "text",
    user_identifier: str | None = None,
    profile: str = "blank",
) -> tuple[UserSession, str]:
    """Create a blank or synthetic-demo session and return (session, welcome)."""
    if profile == "demo":
        session = create_demo_session(db, mode=mode, language=language, user_identifier=user_identifier)
        last_bot = next((entry for entry in reversed(session.transcripts) if entry.role == "bot"), None)
        welcome = last_bot.content if last_bot else welcome_message_for(language, is_demo=True)
        return session, welcome
    session = UserSession(
        user_identifier=user_identifier or "local-user",
        mode=mode,
        language=language,
        context={"pending_field": None, "skipped_fields": []},
    )
    db.add(session)
    db.flush()
    welcome = welcome_message_for(language, is_demo=False)
    db.add(ConversationTranscript(
        session_id=session.id, role="bot", content=welcome, language=language, source="text_guide",
    ))
    db.flush()
    return session, welcome
