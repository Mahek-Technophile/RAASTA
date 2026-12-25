"""Session, transcript and text-guide endpoints."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession  # noqa: F401
from fastapi import Depends

from app.models import ConversationTranscript, UserSession
from app.schemas.session import (
    MessageIn,
    MessageReply,
    SessionCreate,
    SessionOut,
    SessionPatch,
    TranscriptAppend,
    TranscriptEntry,
)
from app.services import text_agent
from app.services.audit import record_audit
from app.services.profile_service import serialize_business
from app.services.session_service import create_session, serialize_session
from app.database.session import get_db

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def create_new_session(payload: SessionCreate, db=Depends(get_db)) -> dict:
    session, welcome = create_session(
        db, language=payload.language, mode=payload.mode,
        user_identifier=payload.user_identifier, profile=payload.profile,
    )
    db.commit()
    db.refresh(session)
    data = serialize_session(session)
    data["welcome_message"] = welcome
    return data


@router.get("/{session_id}")
def get_session(session_id: str, db=Depends(get_db)) -> dict:
    session = db.get(UserSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    data = serialize_session(session, include_transcript=True, db=db)
    return data


@router.patch("/{session_id}", response_model=SessionOut)
def update_session(session_id: str, payload: SessionPatch, db=Depends(get_db)) -> dict:
    session = db.get(UserSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    changes = payload.model_dump(exclude_unset=True)
    if "language" in changes and changes["language"] is not None:
        allowed = {"en", "hi", "mr", "hinglish", "marathi-english"}
        if changes["language"] not in allowed:
            raise HTTPException(status_code=422, detail=f"language must be one of {sorted(allowed)}")
        session.language = changes["language"]
    if "mode" in changes and changes["mode"] is not None:
        session.mode = changes["mode"]
    session.updated_at = datetime.now(timezone.utc)
    session.last_active_at = session.updated_at
    record_audit(
        db, event_type="session_updated", entity_type="user_session", entity_id=session.id,
        session_id=session.id, detail={"fields": sorted(k for k, v in changes.items() if v is not None)},
    )
    db.commit()
    db.refresh(session)
    return serialize_session(session)


@router.post("/{session_id}/messages", response_model=MessageReply)
def post_message(session_id: str, payload: MessageIn, db=Depends(get_db)) -> dict:
    session = db.get(UserSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    if payload.language is not None:
        allowed = {"en", "hi", "mr", "hinglish", "marathi-english"}
        if payload.language not in allowed:
            raise HTTPException(status_code=422, detail=f"language must be one of {sorted(allowed)}")
    result = text_agent.handle_message(db, session, payload.content, language=payload.language)
    db.commit()
    return result


@router.get("/{session_id}/transcript", response_model=list[TranscriptEntry])
def get_session_transcript(session_id: str, db=Depends(get_db)) -> list[dict]:
    session = db.get(UserSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return text_agent.get_transcript(db, session.id)


@router.post("/{session_id}/transcript", response_model=TranscriptEntry, status_code=status.HTTP_201_CREATED)
def append_transcript(session_id: str, payload: TranscriptAppend, db=Depends(get_db)) -> dict:
    """Persist live Sarvam voice transcripts so the conversation can be resumed."""
    session = db.get(UserSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    language = payload.language or session.language or "en"
    entry = ConversationTranscript(
        session_id=session.id, role=payload.role, content=payload.content.strip()[:4000],
        language=language, interaction_id=payload.interaction_id, source=payload.source,
    )
    db.add(entry)
    session.last_active_at = datetime.now(timezone.utc)
    session.updated_at = session.last_active_at
    db.commit()
    db.refresh(entry)
    return text_agent._serialize_transcript(entry)
