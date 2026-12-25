"""SQLAlchemy entities for RAASTA.

Unknown values are stored as NULL (shown as TO_BE_CONFIRMED in the UI). Seeded
demo rows are marked is_synthetic and contain no real identity data.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, utcnow


def new_uuid() -> str:
    return str(uuid.uuid4())


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_identifier: Mapped[str] = mapped_column(String(120), default="local-user")
    mode: Mapped[str] = mapped_column(String(20), default="text")
    language: Mapped[str] = mapped_column(String(30), default="en")
    status: Mapped[str] = mapped_column(String(20), default="active")
    context: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    business: Mapped[Business | None] = relationship(back_populates="session", uselist=False, cascade="all, delete-orphan")
    transcripts: Mapped[list[ConversationTranscript]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ConversationTranscript.created_at"
    )


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("user_sessions.id", ondelete="CASCADE"), unique=True, index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    name: Mapped[str] = mapped_column(String(180))
    business_type: Mapped[str | None] = mapped_column(String(160), nullable=True)
    entity_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Route facts
    is_establishing_ev_station: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    station_facility_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    has_existing_electricity_connection: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    new_dedicated_connection_required: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    existing_connection_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_charger_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    charger_configuration_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    # MSEDCL applicant details
    salutation: Mapped[str | None] = mapped_column(String(30), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    middle_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    consumer_full_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    mobile: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    application_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    aadhaar_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    gst_number: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # MSEDCL connection details
    consumer_category: Mapped[str | None] = mapped_column(String(40), nullable=True)
    supply_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    requested_load: Mapped[float | None] = mapped_column(Float, nullable=True)
    load_unit: Mapped[str | None] = mapped_column(String(10), nullable=True)
    contract_demand: Mapped[float | None] = mapped_column(Float, nullable=True)
    contract_demand_unit: Mapped[str | None] = mapped_column(String(10), nullable=True)
    nearest_consumer_number: Mapped[str | None] = mapped_column(String(40), nullable=True)

    # Station operation details
    vehicle_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    multiparty_secondary_consumers: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    multiparty_group: Mapped[str | None] = mapped_column(String(30), nullable=True)
    primary_consumer_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    payment_option: Mapped[str | None] = mapped_column(String(80), nullable=True)

    # Manual declaration (never auto-accepted)
    declaration_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    declaration_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    declaration_place: Mapped[str | None] = mapped_column(String(120), nullable=True)

    latest_case_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    latest_application_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    session: Mapped[UserSession] = relationship(back_populates="business")
    site: Mapped[Site | None] = relationship(back_populates="business", uselist=False, cascade="all, delete-orphan")
    documents: Mapped[list[Document]] = relationship(back_populates="business", cascade="all, delete-orphan")
    cases: Mapped[list[ReadinessCase]] = relationship(back_populates="business", cascade="all, delete-orphan")
    drafts: Mapped[list[ApplicationDraft]] = relationship(back_populates="business", cascade="all, delete-orphan")


class Site(Base):
    __tablename__ = "sites"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), unique=True, index=True)

    plot_flat_survey_house_building: Mapped[str | None] = mapped_column(String(160), nullable=True)
    society_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    street_landmark: Mapped[str | None] = mapped_column(String(160), nullable=True)
    village: Mapped[str | None] = mapped_column(String(120), nullable=True)
    taluka: Mapped[str | None] = mapped_column(String(120), nullable=True)
    district: Mapped[str | None] = mapped_column(String(120), nullable=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pincode: Mapped[str | None] = mapped_column(String(10), nullable=True)
    highway_milestone: Mapped[str | None] = mapped_column(String(160), nullable=True)

    ownership_details: Mapped[str | None] = mapped_column(String(80), nullable=True)
    occupancy_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    occupancy_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    jurisdiction_confirmed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    jurisdiction_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    operation_timings_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    operation_timings_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mode_of_payment: Mapped[str | None] = mapped_column(String(40), nullable=True)
    advance_booking_available: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    manned_unmanned: Mapped[str | None] = mapped_column(String(40), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    business: Mapped[Business] = relationship(back_populates="site")
    chargers: Mapped[list[Charger]] = relationship(back_populates="site", cascade="all, delete-orphan")


class Charger(Base):
    __tablename__ = "chargers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    site_id: Mapped[str] = mapped_column(ForeignKey("sites.id", ondelete="CASCADE"), index=True)
    charger_type: Mapped[str] = mapped_column(String(60))
    quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    other_description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    site: Mapped[Site] = relationship(back_populates="chargers")


class RegulatorySource(Base):
    __tablename__ = "regulatory_sources"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    authority: Mapped[str] = mapped_column(String(200))
    official_url: Mapped[str] = mapped_column(String(600))
    document_type: Mapped[str] = mapped_column(String(80))
    publication_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    effective_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_verified_date: Mapped[str] = mapped_column(String(40))
    relevant_section: Mapped[str] = mapped_column(String(300))
    supports_summary: Mapped[str] = mapped_column(Text)
    version_notes: Mapped[str] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(40), default="HIGH")
    status: Mapped[str] = mapped_column(String(40), default="VERIFIED_LIVE")
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class RequirementRule(Base):
    __tablename__ = "requirement_rules"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    rule_type: Mapped[str] = mapped_column(String(20), default="FIELD")  # FIELD or DOCUMENT
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    route_code: Mapped[str] = mapped_column(String(60), default="MSEDCL_EVCS_NEW_CONNECTION")
    field_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    label: Mapped[str] = mapped_column(String(240))
    description: Mapped[str] = mapped_column(Text)
    question: Mapped[str] = mapped_column(Text)
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    stage: Mapped[str] = mapped_column(String(40), default="APPLICATION")
    category: Mapped[str] = mapped_column(String(60), default="APPLICANT")
    source_id: Mapped[str] = mapped_column(ForeignKey("regulatory_sources.id"))
    technical_confirmation: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class ReadinessCase(Base):
    __tablename__ = "readiness_cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), index=True)
    route_code: Mapped[str] = mapped_column(String(60), default="MSEDCL_EVCS_NEW_CONNECTION")
    route_outcome: Mapped[str | None] = mapped_column(String(40), nullable=True)
    readiness_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    facts: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    evaluation: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    business: Mapped[Business] = relationship(back_populates="cases")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), index=True)
    requirement_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    requirement_stage: Mapped[str] = mapped_column(String(40), default="APPLICATION")
    original_filename: Mapped[str] = mapped_column(String(255))
    safe_filename: Mapped[str] = mapped_column(String(120), unique=True)
    storage_path: Mapped[str] = mapped_column(String(500))
    content_type: Mapped[str] = mapped_column(String(80))
    file_size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(40), default="UPLOADED")
    doc_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    classification_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    readability_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    readability_label: Mapped[str | None] = mapped_column(String(20), nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ocr_engine: Mapped[str | None] = mapped_column(String(60), nullable=True)
    extracted_text_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_injection_flags: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    extraction_notes: Mapped[list[str]] = mapped_column(JSON, default=list)
    validation_result: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    business: Mapped[Business] = relationship(back_populates="documents")
    fields: Mapped[list[ExtractedDocumentField]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class ExtractedDocumentField(Base):
    __tablename__ = "extracted_document_fields"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    field_key: Mapped[str] = mapped_column(String(60))
    label: Mapped[str] = mapped_column(String(120))
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    source_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    document: Mapped[Document] = relationship(back_populates="fields")


class ApplicationDraft(Base):
    __tablename__ = "application_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), index=True)
    case_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(40), default="DRAFT_ONLY")
    banner: Mapped[str] = mapped_column(String(120), default="DRAFT ONLY — NOT SUBMITTED TO MSEDCL")
    data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    missing_fields: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    errors: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    warnings: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    technical_confirmations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    source_map: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    completeness: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    business: Mapped[Business] = relationship(back_populates="drafts")


class ConversationTranscript(Base):
    __tablename__ = "conversation_transcripts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("user_sessions.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # user | bot | system
    content: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(30), default="en")
    interaction_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="text_guide")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped[UserSession] = relationship(back_populates="transcripts")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    event_type: Mapped[str] = mapped_column(String(80))
    detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
