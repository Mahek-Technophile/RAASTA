"""Shared Pydantic helpers."""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(BaseModel):
    message: str


class ToolEnvelope(BaseModel):
    ok: bool = True
    data: Any
    meta: dict[str, Any] = Field(default_factory=dict)


class ListData(BaseModel, Generic[T]):
    items: list[T]
    total: int
