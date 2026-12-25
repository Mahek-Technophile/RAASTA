"""Session and transcript schemas."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class SessionCreate(BaseModel):
    language: str = Field(default="en", max_length=30)
    mode: Literal["voice", "text", "demo"] = "text"
    user_identifier: str | None = Field(default=None, max_length=120)
    profile: Literal["blank", "demo"] = "blank"

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        allowed = {"en", "hi", "mr", "hinglish", "marathi-english"}
        cleaned = value.strip().lower()
        if cleaned not in allowed:
            raise ValueError(f"language must be one of {sorted(allowed)}")
        return cleaned


class SessionPatch(BaseModel):
    language: str | None = Field(default=None, max_length=30)
    mode: Literal["voice", "text", "demo"] | None = None


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    language: str | None = Field(default=None, max_length=30)


class TranscriptAppend(BaseModel):
    role: Literal["user", "bot", "system"]
    content: str = Field(min_length=1, max_length=4000)
    language: str | None = Field(default=None, max_length=30)
    interaction_id: str | None = Field(default=None, max_length=120)
    source: str = Field(default="sarvam", max_length=30)


class TranscriptEntry(BaseModel):
    id: str
    role: str
    content: str
    language: str
    source: str
    interaction_id: str | None = None
    created_at: str


class SessionOut(BaseModel):
    id: str
    user_identifier: str
    mode: str
    language: str
    status: str
    business_id: str | None = None
    created_at: str
    updated_at: str
    last_active_at: str
    welcome_message: str | None = None


class MessageReply(BaseModel):
    reply: str
    language: str
    role: str = "bot"
    pending_field: str | None = None
    next_question: dict[str, Any] | None = None
    route_outcome: str | None = None
    route_summary: str | None = None
    progress: dict[str, Any] = Field(default_factory=dict)
    transcript: list[TranscriptEntry] = Field(default_factory=list)
