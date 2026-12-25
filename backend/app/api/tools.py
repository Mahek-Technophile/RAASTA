"""HTTP tools called by the Sarvam Voice Agent (Samvaad).

All tools are POST + JSON, protected by the X-RAASTA-Tool-Key shared secret.
Document text is never returned raw. Responses contain structured backend
decisions and profile values only, so the LLM cannot invent rules or statuses.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import verify_tool_key
from app.database.session import get_db
from app.documents.checklist import build_document_checklist
from app.models import Business
from app.regulatory.rules import evaluate_route
from app.regulatory.validation import validate_application_data
from app.schemas.tools import (
    EvaluateRouteRequest,
    GenerateApplicationDraftRequest,
    GenerateReadinessReportRequest,
    GetApplicationRequirementsRequest,
    GetBusinessProfileRequest,
    GetDocumentChecklistRequest,
    GetMissingInformationRequest,
    GetRegulatorySourceRequest,
    SaveBusinessAnswerRequest,
    ValidateApplicationDataRequest,
)
from app.services import draft_service, readiness_service, regulatory_service
from app.services.audit import record_audit
from app.services.profile_service import (
    apply_data,
    build_route_facts,
    collect_application_data,
    get_business_detail,
    get_business_or_404,
)
from app.services.registry import get_source, list_sources, load_sources

router = APIRouter(prefix="/api/tools", tags=["sarvam-tools"], dependencies=[Depends(verify_tool_key)])


def _ok(tool: str, data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data, "meta": {"tool": tool, "timestamp": datetime.now(timezone.utc).isoformat()}}


def _audit_tool(db, tool: str, payload, business_id: str | None = None, session_id: str | None = None, detail: dict | None = None) -> None:
    record_audit(
        db, event_type="tool_called", entity_type="sarvam_tool", entity_id=business_id or tool,
        session_id=session_id, detail={
            "tool": tool, "interaction_id": getattr(payload, "interaction_id", None),
            "source": "sarvam_tool", **(detail or {}),
        },
    )


def _present(key: str, value: Any) -> bool:
    if key == "declaration_accepted":
        return value is True
    if key == "chargers":
        return bool(value) and any(isinstance(row, dict) and row.get("quantity") not in (None, 0, "") for row in value)
    if isinstance(value, bool):
        return True
    if isinstance(value, list):
        return len(value) > 0
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def _compact_route(route: dict[str, Any]) -> dict[str, Any]:
    return {
        "route_code": route.get("route_code"),
        "title": route.get("title"),
        "outcome": route.get("outcome"),
        "outcome_label": route.get("outcome_label"),
        "summary": route.get("summary"),
        "reasons": route.get("reasons", []),
        "not_this_route_reasons": route.get("not_this_route_reasons", []),
        "human_review_reasons": route.get("human_review_reasons", []),
        "warnings": route.get("warnings", []),
        "missing_facts": route.get("missing_facts", []),
        "next_actions": route.get("next_actions", []),
        "not_this_route_explanation": route.get("not_this_route_explanation"),
        "de_licensed_distinction": route.get("de_licensed_distinction"),
        "tariff_category_note": route.get("tariff_category_note"),
        "requires_official_confirmation": route.get("requires_official_confirmation", False),
        "official_sources": route.get("official_sources", []),
    }


def _next_question(db, business: Business, route: dict[str, Any] | None = None, validation: dict[str, Any] | None = None) -> dict[str, Any] | None:
    if route is None or validation is None:
        detail = get_business_detail(db, business.id)
        route = route or detail["route_preview"]
        if validation is None:
            validation = validate_application_data(collect_application_data(business), load_sources(db))
    if route["outcome"] in {"NOT_THIS_ROUTE", "HUMAN_REVIEW_REQUIRED"}:
        return None
    if route.get("missing_facts"):
        item = route["missing_facts"][0]
        return {"kind": "route_fact", "field": item.get("field"), "question": item.get("question")}
    if validation["missing_fields"]:
        item = validation["missing_fields"][0]
        return {"kind": "field", "field": item["key"], "label": item["label"], "question": item["question"]}
    checklist = build_document_checklist(db, business)
    pending = [card for card in checklist["cards"] if card.get("required_for_application") and card["status"] != "MATCHED_NEEDS_HUMAN_REVIEW"]
    if pending:
        card = pending[0]
        if card["status"] == "EXTRACTED_NEEDS_CONFIRMATION":
            question = f"Review and confirm the extracted fields for the {card['short_title']} in the Document Centre."
        elif card["status"] == "UPLOADED":
            question = f"Run OCR extraction on the uploaded {card['short_title']} and check readability."
        else:
            question = card["question"]
        return {"kind": "document", "requirement_code": card["code"], "question": question}
    if not business.declaration_accepted:
        return {
            "kind": "declaration", "field": "declaration_accepted",
            "question": "Read the official declaration in the Application Draft page and accept it personally. RAASTA cannot accept it for you.",
        }
    report = readiness_service.evaluate_readiness(db, business.id, event_source="sarvam_tool")
    return {
        "kind": "readiness", "readiness_status": report["readiness_status"],
        "question": "All preparation checks are done. The case can be presented for human review. This is not an approval.",
    }


def _compact_profile(db, business: Business) -> dict[str, Any]:
    detail = get_business_detail(db, business.id)
    data = detail["application_data"]
    validation = validate_application_data(data, load_sources(db))
    known = {
        key: value for key, value in data.items()
        if key not in {"declaration_accepted"} and _present(key, value)
    }
    return {
        "business_id": business.id,
        "is_synthetic": bool(business.is_synthetic),
        "business": {
            "name": business.name,
            "business_type": business.business_type,
            "entity_type": business.entity_type,
            "description": business.description,
        },
        "route_facts": detail["route_facts"],
        "known_values": known,
        "unknown_required_fields": [
            {"key": item["key"], "label": item["label"], "question": item["question"], "source_id": item["source_id"]}
            for item in validation["missing_fields"]
        ],
        "route": _compact_route(detail["route_preview"]),
        "declaration": {
            "accepted": bool(business.declaration_accepted),
            "place": business.declaration_place,
            "manual_acceptance_required": True,
        },
        "progress": validation["completeness"],
        "chargers": detail["chargers"],
        "latest_case_id": business.latest_case_id,
        "latest_application_id": business.latest_application_id,
        "disclaimer": detail["disclaimer"],
    }


@router.post("/get_business_profile")
def tool_get_business_profile(payload: GetBusinessProfileRequest, db=Depends(get_db)) -> dict:
    business = get_business_or_404(db, payload.business_id)
    data = _compact_profile(db, business)
    _audit_tool(db, "get_business_profile", payload, business.id, payload.session_id)
    db.commit()
    return _ok("get_business_profile", data)


@router.post("/evaluate_evcs_route")
def tool_evaluate_route(payload: EvaluateRouteRequest, db=Depends(get_db)) -> dict:
    try:
        result = regulatory_service.evaluate_route_for_business(
            db, payload.business_id, overrides=payload.facts, persist=True, event_source="sarvam_tool",
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    route = _compact_route(result)
    _audit_tool(db, "evaluate_evcs_route", payload, payload.business_id, payload.session_id, {"outcome": route["outcome"]})
    db.commit()
    return _ok("evaluate_evcs_route", {
        "case_id": result.get("case_id"),
        "route": route,
        "must_not_claim": [
            "Do not say the application is approved or eligible.",
            "Do not invent any requirement or deadline.",
            "Do not choose a consumer category, supply type or tariff.",
        ],
    })


@router.post("/get_application_requirements")
def tool_get_application_requirements(payload: GetApplicationRequirementsRequest, db=Depends(get_db)) -> dict:
    try:
        full = regulatory_service.get_requirements_payload(db, payload.business_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    fields = [
        {
            "key": f["key"], "label": f["label"], "section": f["section_label"], "type": f["type"],
            "required": f["required"], "options": f["options"], "help": f["help"], "question": f["question"],
            "source_id": f["source_id"], "technical_confirmation": f["technical_confirmation"],
            "conditional_on": f["conditional_on"], "max_length": f["max_length"],
        }
        for f in full["fields"] if f["key"] != "declaration_accepted"
    ]
    docs = [
        {
            "code": d["code"], "title": d["title"], "description": d["description"],
            "stage": d["stage"], "stage_label": d["stage_label"],
            "required_for_application": d["required_for_application"],
            "required_for_release": d["required_for_release"],
            "accepted_examples": d["accepted_examples"], "question": d["question"],
            "source_id": d["source_id"], "verification_required": d["verification_required"],
        }
        for d in full["documents"]
    ]
    _audit_tool(db, "get_application_requirements", payload, payload.business_id, payload.session_id)
    db.commit()
    return _ok("get_application_requirements", {
        "route_code": full["route_code"],
        "route_title": full["route_title"],
        "fields": fields,
        "documents": docs,
        "declaration": {
            **(full["declaration"]),
            "note": "Never accept the declaration for the user. Ask them to accept it personally on screen.",
        },
        "validation_summary": full.get("validation_summary"),
        "official_application_url": full["official_application_url"],
        "banner": full["banner"],
        "disclaimer": full["disclaimer"],
    })


@router.post("/save_business_answer")
def tool_save_business_answer(payload: SaveBusinessAnswerRequest, db=Depends(get_db)) -> dict:
    if not payload.confirmed:
        raise HTTPException(
            status_code=422,
            detail="Agent must confirm the answer with the user before saving. Set confirmed=true only after reading the value back and getting agreement.",
        )
    if not payload.answers:
        raise HTTPException(status_code=422, detail="answers cannot be empty.")
    business = get_business_or_404(db, payload.business_id)
    if payload.idempotency_key:
        existing = draft_service._find_idempotency(db, payload.idempotency_key, "save_business_answer")
        if existing is not None:
            profile = _compact_profile(db, business)
            _audit_tool(db, "save_business_answer", payload, business.id, payload.session_id, {"idempotent_replay": True})
            db.commit()
            return _ok("save_business_answer", {
                "saved_fields": [], "idempotent_replay": True, "business_id": business.id,
                "profile": profile, "next_question": _next_question(db, business),
            })
    try:
        saved = apply_data(db, business, payload.answers, allow_declaration=False)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    db.flush()
    regulatory_service.evaluate_route_for_business(db, business.id, persist=True, event_source="sarvam_tool")
    if payload.idempotency_key:
        draft_service._record_idempotency(db, payload.idempotency_key, "save_business_answer", business.id, payload.session_id)
    _audit_tool(db, "save_business_answer", payload, business.id, payload.session_id, {"saved_fields": saved})
    db.commit()
    detail = get_business_detail(db, business.id)
    validation = validate_application_data(detail["application_data"], load_sources(db))
    route = detail["route_preview"]
    data = {
        "saved_fields": saved,
        "idempotent_replay": False,
        "business_id": business.id,
        "route_outcome": route["outcome"],
        "route_summary": route["summary"],
        "progress": validation["completeness"],
        "next_question": _next_question(db, business, route, validation),
        "profile": _compact_profile(db, business),
    }
    return _ok("save_business_answer", data)


@router.post("/get_missing_information")
def tool_get_missing_information(payload: GetMissingInformationRequest, db=Depends(get_db)) -> dict:
    business = get_business_or_404(db, payload.business_id)
    sources = load_sources(db)
    data = collect_application_data(business)
    validation = validate_application_data(data, sources)
    route = evaluate_route(build_route_facts(business), sources)
    checklist = build_document_checklist(db, business)
    items: list[dict[str, Any]] = []
    for item in route.get("missing_facts", []):
        items.append({"kind": "route_fact", "field": item.get("field"), "question": item.get("question")})
    for item in validation["missing_fields"]:
        items.append({
            "kind": "field", "field": item["key"], "label": item["label"],
            "section": item["section_label"], "question": item["question"], "source_id": item["source_id"],
            "technical_confirmation": item["key"] in {"requested_load", "contract_demand"},
        })
    document_questions = []
    for card in checklist["cards"]:
        if card.get("required_for_application") and card["status"] != "MATCHED_NEEDS_HUMAN_REVIEW":
            if card["status"] == "EXTRACTED_NEEDS_CONFIRMATION":
                question = f"Confirm the extracted fields for the {card['short_title']} in the Document Centre."
            elif card["status"] == "UPLOADED":
                question = f"Run OCR on the uploaded {card['short_title']}."
            else:
                question = card["question"]
            document_questions.append({
                "kind": "document", "requirement_code": card["code"], "status": card["status"],
                "question": question, "stage": card["stage"], "stage_label": card["stage_label"],
            })
    limited = items[: payload.limit]
    next_q = _next_question(db, business, route, validation)
    _audit_tool(db, "get_missing_information", payload, business.id, payload.session_id)
    db.commit()
    return _ok("get_missing_information", {
        "route_outcome": route["outcome"],
        "missing_route_facts_count": len(route.get("missing_facts", [])),
        "missing_field_count": len(validation["missing_fields"]),
        "items": limited,
        "document_questions": document_questions,
        "declaration_pending": not business.declaration_accepted,
        "pre_release_pending": checklist["summary"]["pre_release_documents_pending"],
        "d1_stage_note": checklist["summary"]["d1_stage_note"],
        "next_question": next_q,
        "completeness": validation["completeness"],
        "instruction": "Ask only the next_question. If the user already gave several details, save them together with save_business_answer first.",
    })


@router.post("/get_document_checklist")
def tool_get_document_checklist(payload: GetDocumentChecklistRequest, db=Depends(get_db)) -> dict:
    business = get_business_or_404(db, payload.business_id)
    checklist = build_document_checklist(db, business)
    cards = []
    for card in checklist["cards"]:
        cards.append({
            "code": card["code"], "title": card["title"], "short_title": card["short_title"],
            "description": card["description"], "help": card["help"], "question": card["question"],
            "accepted_examples": card["accepted_examples"],
            "stage": card["stage"], "stage_label": card["stage_label"],
            "required_for_application": card["required_for_application"],
            "required_for_release": card["required_for_release"],
            "status": card["status"], "status_label": card["status_label"],
            "missing_or_pending": card["missing_or_pending"],
            "document_count": len(card["documents"]),
            "best_document_id": card.get("best_document_id"),
            "mismatch_count": len(card.get("mismatches", [])),
            "verification_required": card.get("verification_required", False),
            "source_id": card["source_id"],
            "official_url": card.get("official_url"),
            "trust_note": card["trust_note"],
        })
    _audit_tool(db, "get_document_checklist", payload, business.id, payload.session_id)
    db.commit()
    return _ok("get_document_checklist", {
        "cards": cards,
        "summary": checklist["summary"],
        "unassigned_document_count": len(checklist["unassigned_documents"]),
        "instruction": "Explain documents in simple words. The D-1 test report is listed as required before connection release, not before drafting. OCR never proves authenticity or legal validity.",
    })


@router.post("/validate_application_data")
def tool_validate_application_data(payload: ValidateApplicationDataRequest, db=Depends(get_db)) -> dict:
    business = get_business_or_404(db, payload.business_id)
    validation = validate_application_data(collect_application_data(business), load_sources(db))
    data = {
        "business_id": business.id,
        "is_valid": validation["is_valid"],
        "has_missing_fields": validation["has_missing_fields"],
        "has_errors": validation["has_errors"],
        "missing_fields": validation["missing_fields"],
        "errors": validation["errors"],
        "warnings": validation["warnings"],
        "technical_confirmations": validation["technical_confirmations"],
        "completeness": validation["completeness"],
        "unverified_requirements": validation["unverified_requirements"],
        "needs_official_confirmation": validation["needs_official_confirmation"],
    }
    _audit_tool(db, "validate_application_data", payload, business.id, payload.session_id, {
        "missing_count": len(validation["missing_fields"]), "error_count": len(validation["errors"]),
    })
    db.commit()
    return _ok("validate_application_data", data)


@router.post("/generate_application_draft")
def tool_generate_application_draft(payload: GenerateApplicationDraftRequest, db=Depends(get_db)) -> dict:
    try:
        draft, business, reused = draft_service.generate_draft(
            db, payload.business_id, idempotency_key=payload.idempotency_key, event_source="sarvam_tool",
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    serialized = draft_service.serialize_draft(draft, business, reused=reused)
    _audit_tool(db, "generate_application_draft", payload, business.id, payload.session_id, {"draft_id": draft.id, "reused": reused})
    db.commit()
    data = {
        "application_id": draft.id,
        "business_id": business.id,
        "version": draft.version,
        "status": draft.status,
        "banner": draft.banner,
        "is_submitted": False,
        "official_application_id": None,
        "reused": reused,
        "missing_count": len(draft.missing_fields),
        "error_count": len(draft.errors),
        "warning_count": len(draft.warnings),
        "missing_fields": [
            {"key": item["key"], "label": item["label"]} for item in draft.missing_fields
        ],
        "technical_confirmations": [item["message"] for item in draft.technical_confirmations],
        "official_application_url": serialized["official_application_url"],
        "submission_note": serialized["submission_note"],
        "disclaimer": serialized["disclaimer"],
        "instruction": "Tell the user the draft is ready for review and is marked DRAFT ONLY — NOT SUBMITTED TO MSEDCL. Never say it was submitted or approved.",
    }
    return _ok("generate_application_draft", data)


@router.post("/generate_readiness_report")
def tool_generate_readiness_report(payload: GenerateReadinessReportRequest, db=Depends(get_db)) -> dict:
    try:
        report = readiness_service.evaluate_readiness(
            db, payload.business_id, idempotency_key=payload.idempotency_key, event_source="sarvam_tool",
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    business = get_business_or_404(db, payload.business_id)
    _audit_tool(db, "generate_readiness_report", payload, business.id, payload.session_id, {
        "readiness_status": report["readiness_status"], "case_id": report.get("case_id"),
    })
    db.commit()
    data = {
        "case_id": report.get("case_id"),
        "business_id": business.id,
        "readiness_status": report["readiness_status"],
        "readiness_label": report["readiness_label"],
        "ready_for_human_review": report["ready_for_human_review"],
        "is_approval": False,
        "idempotent_replay": report.get("idempotent_replay", False),
        "route": report["selected_route"],
        "missing_field_labels": [item["label"] for item in report["missing_information"]["missing_fields"]],
        "route_missing_questions": [item["question"] for item in report["missing_information"]["route_missing_facts"]],
        "document_statuses": [
            {"code": c["code"], "title": c["title"], "status": c["status"], "status_label": c["status_label"], "stage_label": c["stage_label"]}
            for c in report["document_checklist"]["cards"]
        ],
        "pre_release_pending": report["document_checklist"]["summary"]["pre_release_documents_pending"],
        "technical_requirements": [item["message"] for item in report["technical_review_requirements"]],
        "unverified_requirements": [
            item["message"] for item in report["contradictions_and_warnings"]["unverified_requirements"]
        ],
        "mismatches": [item["message"] for item in report["contradictions_and_warnings"]["document_mismatches"]],
        "human_review_actions": [
            {"code": item["code"], "priority": item["priority"], "text": item["text"]}
            for item in report["human_review_actions"]
        ],
        "official_application_url": report["official_links"]["application"],
        "disclaimer": report["disclaimer"],
        "instruction": (
            "Read the readiness status exactly as returned. READY_FOR_HUMAN_REVIEW is not an approval. "
            "Explain the top next actions and the official manual handoff. Never say the application is approved or submitted."
        ),
    }
    return _ok("generate_readiness_report", data)


def _topic_matches(topic: str) -> list[str]:
    lowered = topic.lower()
    scores: dict[str, int] = {}
    lines = {
        "SRC-MSEDCL-EVCS-FORM": ["form", "field", "application", "declaration", "otp", "consumer number", "load", "contract demand", "wss"],
        "SRC-MSEDCL-EVCS-DOCS": ["document", "checklist", "occupancy", "ownership", "identity", "aadhaar", "pan", "passport", "d1", "d-1", "undertaking", "stamp paper", "lease"],
        "SRC-MOP-EVCI-2024": ["de-licensed", "de licensed", "delicensed", "licence", "license", "ministry of power", "mop", "guidelines", "2024"],
        "SRC-MERC-MYT-2025": ["tariff", "merC", "category", "lt viii", "ht ix", "supply category", "ev charging tariff"],
        "SRC-MSEDCL-TARIFF-PAGE": ["tariff page", "latest tariff", "tariff documents"],
        "SRC-SARVAM-WEB-SDK": ["sdk", "browser", "web sdk", "conversationagent"],
        "SRC-SARVAM-HTTP-TOOL": ["http tool", "api tool", "tool configuration"],
    }
    for sid, keywords in lines.items():
        score = 0
        for kw in keywords:
            if kw in lowered:
                score += max(1, len(kw.split()))
        if score:
            scores[sid] = score
    return [sid for sid, _ in sorted(scores.items(), key=lambda item: (-item[1], item[0]))]


@router.post("/get_regulatory_source")
def tool_get_regulatory_source(payload: GetRegulatorySourceRequest, db=Depends(get_db)) -> dict:
    source_id = payload.source_id
    if not source_id and payload.topic:
        matches = _topic_matches(payload.topic)
        if not matches:
            raise HTTPException(
                status_code=404,
                detail="No registry source matched that topic. Use one of the official source IDs.",
            )
        source_id = matches[0]
    if not source_id:
        raise HTTPException(status_code=422, detail="Provide source_id or topic.")
    source = get_source(db, source_id)
    if source is None:
        raise HTTPException(
            status_code=404,
            detail=f"Source '{source_id}' is not in the regulatory source registry.",
        )
    _audit_tool(db, "get_regulatory_source", payload, payload.business_id, payload.session_id, {"source_id": source_id})
    db.commit()
    return _ok("get_regulatory_source", {
        "source": source,
        "instruction": "Quote only what this source supports. If status is not VERIFIED_LIVE or is_available is false, say the requirement needs official confirmation.",
    })
