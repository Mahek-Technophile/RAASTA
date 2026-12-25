"""Business profile operations and mapping between API field keys and models."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import utcnow
from app.models import Business, Charger, Site, UserSession
from app.regulatory.checklist import DOCUMENT_REQUIREMENTS
from app.regulatory.constants import (
    ROUTE_OUTCOME_LABELS,
    SOURCE_UNAVAILABLE_STATUSES,
    TO_BE_CONFIRMED,
    NOT_APPROVAL_DISCLAIMER,
)
from app.regulatory.fields import (
    CHARGER_TYPE_OPTIONS,
    DECLARATION_SOURCE_NOTE,
    DECLARATION_TEXT,
    FIELD_BY_KEY,
    FIELD_SPECS,
    MULTIPARTY_GROUP_OPTIONS,
    OWNERSHIP_DETAILS_OPTIONS,
    PAYMENT_MODE_OPTIONS,
    PAYMENT_OPTION_OPTIONS,
    SALUTATION_OPTIONS,
    VEHICLE_TYPE_OPTIONS,
    is_field_applicable,
)
from app.regulatory.rules import evaluate_route
from app.regulatory.validation import normalize_charger_rows, validate_application_data
from app.services.audit import record_audit
from app.services.registry import load_sources

# Canonical MSEDCL fields stored on Business.
BUSINESS_DATA_FIELDS = [
    "salutation", "first_name", "middle_name", "last_name", "consumer_full_name",
    "email", "mobile", "phone", "application_date", "aadhaar_number", "gst_number",
    "consumer_category", "supply_type", "requested_load", "load_unit",
    "contract_demand", "contract_demand_unit", "nearest_consumer_number",
    "vehicle_types", "multiparty_secondary_consumers", "multiparty_group",
    "primary_consumer_number", "payment_option", "declaration_place",
]
SITE_DATA_FIELDS = [
    "plot_flat_survey_house_building", "society_name", "street_landmark", "village",
    "taluka", "district", "pincode", "highway_milestone", "ownership_details",
    "occupancy_type", "occupancy_notes", "jurisdiction_confirmed", "jurisdiction_notes",
    "operation_timings_hours", "operation_timings_minutes", "mode_of_payment",
    "advance_booking_available", "manned_unmanned", "state",
]
ROUTE_FACT_FIELDS = [
    "is_establishing_ev_station", "station_facility_type",
    "has_existing_electricity_connection", "new_dedicated_connection_required",
    "existing_connection_notes", "proposed_charger_count", "charger_configuration_note",
]
BOOLEAN_FIELDS = {
    "is_establishing_ev_station", "has_existing_electricity_connection",
    "new_dedicated_connection_required", "advance_booking_available",
    "multiparty_secondary_consumers", "jurisdiction_confirmed",
}
FLOAT_FIELDS = {"requested_load", "contract_demand"}
INT_FIELDS = {"operation_timings_hours", "operation_timings_minutes", "proposed_charger_count"}

OPTION_MAPS: dict[str, dict[str, str]] = {
    "salutation": {opt.lower(): opt for opt in SALUTATION_OPTIONS},
    "consumer_category": {
        "1-lt-supply": "1-LT-SUPPLY", "lt": "1-LT-SUPPLY", "lt supply": "1-LT-SUPPLY",
        "low tension": "1-LT-SUPPLY", "1 lt": "1-LT-SUPPLY",
        "2-ht-supply/ehv": "2-HT-SUPPLY/EHV", "ht": "2-HT-SUPPLY/EHV", "ht supply": "2-HT-SUPPLY/EHV",
        "ehv": "2-HT-SUPPLY/EHV", "high tension": "2-HT-SUPPLY/EHV", "2 ht": "2-HT-SUPPLY/EHV",
    },
    "supply_type": {
        "single-single phase": "SINGLE-SINGLE PHASE", "single phase": "SINGLE-SINGLE PHASE",
        "single": "SINGLE-SINGLE PHASE", "1 phase": "SINGLE-SINGLE PHASE",
        "three-three phase": "THREE-THREE PHASE", "three phase": "THREE-THREE PHASE",
        "3 phase": "THREE-THREE PHASE", "three": "THREE-THREE PHASE",
        "ht-ht supply": "HT-HT SUPPLY", "ht supply": "HT-HT SUPPLY", "ht": "HT-HT SUPPLY",
    },
    "load_unit": {"kw": "KW", "kilowatt": "KW", "hp": "HP", "horsepower": "HP"},
    "contract_demand_unit": {"kva": "KVA", "kilovolt ampere": "KVA", "kilovolt-ampere": "KVA"},
    "ownership_details": {
        "public charging station": "Public Charging Station", "public": "Public Charging Station",
        "private charging station": "Private Charging Station", "private": "Private Charging Station",
    },
    "mode_of_payment": {
        "cash": "Cash", "debit / credit card": "Debit / Credit Card", "card": "Debit / Credit Card",
        "debit card": "Debit / Credit Card", "credit card": "Debit / Credit Card",
        "debit/credit card": "Debit / Credit Card", "wallet": "Wallet", "upi": "UPI",
        "net banking": "Net Banking", "netbanking": "Net Banking",
    },
    "manned_unmanned": {
        "manual": "Manual", "automatic": "Automatic", "manual + automatic": "Manual + Automatic",
        "manual+automatic": "Manual + Automatic", "both": "Manual + Automatic",
    },
    "multiparty_group": {"lt group": "LT Group", "lt": "LT Group", "ht group": "HT Group", "ht": "HT Group"},
    "payment_option": {
        "only processing fees": "Only Processing Fees", "processing fees": "Only Processing Fees",
        "provisional estimate alongwith processing fees": "Provisional Estimate alongwith Processing Fees",
        "provisional estimate along with processing fees": "Provisional Estimate alongwith Processing Fees",
        "provisional estimate": "Provisional Estimate alongwith Processing Fees",
    },
    "station_facility_type": {
        "public": "public", "public charging station": "public", "public ev charging station": "public",
        "semi_public": "semi_public", "semi-public": "semi_public", "semi public": "semi_public",
        "community": "semi_public", "private": "private", "private charging station": "private",
        "captive": "captive",
    },
    "occupancy_type": {
        "owned": "owned", "own": "owned", "leased": "leased", "lease": "leased",
        "licensed": "licensed", "unclear": "unclear", "unknown": "unclear",
    },
}

CHARGER_ALIASES = {
    "combined charging system ccs": "Combined Charging System CCS",
    "ccs": "Combined Charging System CCS",
    "ccs2": "Combined Charging System CCS",
    "ccs dc": "Combined Charging System CCS",
    "ccs dc fast": "Combined Charging System CCS",
    "dc fast ccs": "Combined Charging System CCS",
    "chademo": "CHAdeMO",
    "type-2 ac": "Type-2 AC",
    "type 2 ac": "Type-2 AC",
    "type2 ac": "Type-2 AC",
    "type 2": "Type-2 AC",
    "type-2": "Type-2 AC",
    "ac type 2": "Type-2 AC",
    "bharat dc-001": "Bharat DC-001",
    "bharat dc 001": "Bharat DC-001",
    "bharat dc001": "Bharat DC-001",
    "bharat ac-001": "Bharat AC-001",
    "bharat ac 001": "Bharat AC-001",
    "bharat ac001": "Bharat AC-001",
    "other type charger": "Other type Charger",
    "other": "Other type Charger",
}
VEHICLE_ALIASES = {
    "2-wheeler": "2-Wheeler", "2 wheeler": "2-Wheeler", "two wheeler": "2-Wheeler", "2w": "2-Wheeler",
    "3-wheeler": "3-Wheeler", "3 wheeler": "3-Wheeler", "three wheeler": "3-Wheeler", "3w": "3-Wheeler",
    "4-wheeler": "4-Wheeler", "4 wheeler": "4-Wheeler", "four wheeler": "4-Wheeler", "car": "4-Wheeler", "4w": "4-Wheeler",
    "bus": "Bus", "multi-axle vehicle": "Multi-Axle Vehicle", "multi axle vehicle": "Multi-Axle Vehicle",
    "multi-axle": "Multi-Axle Vehicle", "truck": "Multi-Axle Vehicle",
}
TRUE_WORDS = {"true", "yes", "y", "1", "haan", "han", "ho", "हो", "हाँ", "हां"}
FALSE_WORDS = {"false", "no", "n", "0", "nahi", "nahin", "nai", "नहीं", "नाही", "नको"}


class FieldError(ValueError):
    """Raised when an answer cannot be mapped safely to the schema."""


def _boolean(value: Any, key: str) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        cleaned = value.strip().lower()
        if cleaned in TRUE_WORDS:
            return True
        if cleaned in FALSE_WORDS:
            return False
    raise FieldError(f"{key}: expected Yes/No or true/false.")


def _number(value: Any, key: str, integer: bool) -> float | int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise FieldError(f"{key}: expected a number.")
    if isinstance(value, (int, float)):
        number = value
    else:
        cleaned = str(value).strip().replace(",", "")
        match = re.match(r"^([0-9]+(?:\.[0-9]+)?)", cleaned)
        if not match:
            raise FieldError(f"{key}: expected a number.")
        number = float(match.group(1))
    if number < 0:
        raise FieldError(f"{key}: value cannot be negative.")
    if integer:
        if float(number) != int(float(number)):
            raise FieldError(f"{key}: expected a whole number.")
        return int(number)
    return float(number)


def _option(key: str, value: Any) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(str(value).strip().split())
    if not cleaned:
        return None
    mapping = OPTION_MAPS.get(key)
    if mapping:
        canonical = mapping.get(cleaned.lower(), mapping.get(cleaned.lower().replace("-", " ")))
        if canonical:
            return canonical
    if key == "salutation":
        raise FieldError(f"salutation: choose one of {', '.join(SALUTATION_OPTIONS)}.")
    if key == "consumer_category":
        raise FieldError("consumer_category: choose 1-LT-SUPPLY or 2-HT-SUPPLY/EHV. RAASTA does not infer the category.")
    if key == "supply_type":
        raise FieldError("supply_type: choose SINGLE-SINGLE PHASE, THREE-THREE PHASE or HT-HT SUPPLY.")
    if key == "load_unit":
        raise FieldError("load_unit: choose KW or HP.")
    if key == "contract_demand_unit":
        raise FieldError("contract_demand_unit: the form uses KVA.")
    if key == "ownership_details":
        raise FieldError("ownership_details: choose Public Charging Station or Private Charging Station.")
    if key == "mode_of_payment":
        raise FieldError(f"mode_of_payment: choose one of {', '.join(PAYMENT_MODE_OPTIONS)}.")
    if key == "manned_unmanned":
        raise FieldError("manned_unmanned: choose Manual, Automatic or Manual + Automatic.")
    if key == "multiparty_group":
        raise FieldError("multiparty_group: choose LT Group or HT Group.")
    if key == "payment_option":
        raise FieldError(f"payment_option: choose one of {', '.join(PAYMENT_OPTION_OPTIONS)}.")
    return cleaned


def _clean_text(value: Any, key: str, max_length: int | None = None) -> str | None:
    if value is None:
        return None
    text = str(value).replace("\x00", "")
    text = " ".join(text.split())
    if not text:
        return None
    if max_length and len(text) > max_length:
        raise FieldError(f"{key}: maximum length is {max_length} characters.")
    return text


def _vehicle_types(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        raw_items = [item for item in re.split(r"[,/;]+", value) if item.strip()]
    elif isinstance(value, list):
        raw_items = value
    else:
        raise FieldError("vehicle_types: expected a list of vehicle types.")
    result: list[str] = []
    for item in raw_items:
        cleaned = str(item).strip().lower()
        canonical = VEHICLE_ALIASES.get(cleaned)
        if not canonical:
            raise FieldError(f"vehicle_types: '{item}' is not an official option. Choose from {', '.join(VEHICLE_TYPE_OPTIONS)}.")
        if canonical not in result:
            result.append(canonical)
    return result


def canonical_charger_rows(value: Any) -> list[dict[str, Any]]:
    rows = normalize_charger_rows(value)
    result: list[dict[str, Any]] = []
    for row in rows:
        raw_type = row.get("charger_type")
        if raw_type is None or str(raw_type).strip() == "":
            continue
        cleaned = " ".join(str(raw_type).strip().lower().split())
        canonical = CHARGER_ALIASES.get(cleaned)
        if not canonical:
            raise FieldError(
                f"chargers: '{raw_type}' is not an official charger type. Choose from {', '.join(CHARGER_TYPE_OPTIONS)}."
            )
        quantity = _number(row.get("quantity"), "charger quantity", integer=True)
        desc = _clean_text(row.get("other_description"), "other charger description", 200)
        result.append({
            "charger_type": canonical,
            "quantity": quantity,
            "other_description": desc,
        })
    return result


def normalize_field_value(key: str, value: Any) -> Any:
    spec = FIELD_BY_KEY.get(key)
    max_length = spec.get("max_length") if spec else None
    if key in BOOLEAN_FIELDS:
        return _boolean(value, key)
    if key in FLOAT_FIELDS:
        return _number(value, key, integer=False)
    if key in INT_FIELDS:
        return _number(value, key, integer=True)
    if key in OPTION_MAPS:
        return _option(key, value)
    if key == "vehicle_types":
        return _vehicle_types(value)
    if key == "chargers":
        return canonical_charger_rows(value)
    if key in {"occupancy_notes", "jurisdiction_notes", "existing_connection_notes", "charger_configuration_note", "description"}:
        if value is None:
            return None
        text = str(value).replace("\x00", "").strip()
        return text or None
    if key in {"state"}:
        return _clean_text(value, key, 80)
    return _clean_text(value, key, max_length)


def apply_data(
    db: Session,
    business: Business,
    data: dict[str, Any],
    *,
    allow_declaration: bool = False,
) -> list[str]:
    """Apply canonical API field keys to the business, site and chargers."""
    changed: list[str] = []
    for key, value in data.items():
        if key == "declaration_accepted":
            if not allow_declaration:
                raise PermissionError(
                    "The official declaration cannot be changed through bulk answers. "
                    "Use the explicit declaration acceptance action after the user personally reviews it."
                )
            business.declaration_accepted = bool(value)
            business.declaration_accepted_at = utcnow() if value else None
            changed.append(key)
            continue
        if key == "name":
            cleaned_name = _clean_text(value, key, 180)
            if not cleaned_name:
                raise FieldError("name: business name cannot be empty.")
            business.name = cleaned_name
            changed.append(key)
        elif key == "business_type":
            business.business_type = _clean_text(value, key, 160)
            changed.append(key)
        elif key == "entity_type":
            business.entity_type = _clean_text(value, key, 120)
            changed.append(key)
        elif key == "description":
            business.description = normalize_field_value(key, value)
            changed.append(key)
        elif key in BUSINESS_DATA_FIELDS:
            setattr(business, key, normalize_field_value(key, value))
            changed.append(key)
        elif key in ROUTE_FACT_FIELDS:
            if key == "proposed_charger_count":
                business.proposed_charger_count = _number(value, key, integer=True)
            elif key in BOOLEAN_FIELDS:
                setattr(business, key, _boolean(value, key))
            elif key == "station_facility_type":
                business.station_facility_type = _option(key, value)
            else:
                setattr(business, key, normalize_field_value(key, value))
            changed.append(key)
        elif key in SITE_DATA_FIELDS:
            if business.site is None:
                business.site = Site(business_id=business.id)
                db.add(business.site)
                db.flush()
            if key in {"occupancy_type"}:
                setattr(business.site, key, _option(key, value))
            elif key == "jurisdiction_confirmed":
                business.site.jurisdiction_confirmed = _boolean(value, key)
            elif key == "advance_booking_available":
                business.site.advance_booking_available = _boolean(value, key)
            elif key == "ownership_details":
                business.site.ownership_details = _option(key, value)
            elif key == "mode_of_payment":
                business.site.mode_of_payment = _option(key, value)
            elif key == "manned_unmanned":
                business.site.manned_unmanned = _option(key, value)
            elif key in {"operation_timings_hours", "operation_timings_minutes"}:
                setattr(business.site, key, _number(value, key, integer=True))
            else:
                setattr(business.site, key, normalize_field_value(key, value))
            changed.append(key)
        elif key == "chargers":
            if business.site is None:
                business.site = Site(business_id=business.id)
                db.add(business.site)
                db.flush()
            rows = canonical_charger_rows(value)
            for existing in list(business.site.chargers):
                db.delete(existing)
            db.flush()
            for row in rows:
                if row["quantity"] is None and not row["other_description"]:
                    # An empty row with no quantity is incomplete, keep it so
                    # validation can show the missing quantity.
                    pass
                db.add(Charger(site_id=business.site.id, **row))
            db.flush()
            changed.append(key)
        else:
            raise FieldError(f"Unknown or read-only field: '{key}'.")
    business.updated_at = utcnow()
    if business.site:
        business.site.updated_at = utcnow()
    return changed


def collect_application_data(business: Business, site: Site | None = None, chargers: list[Charger] | None = None) -> dict[str, Any]:
    site = site if site is not None else business.site
    chargers = chargers if chargers is not None else (site.chargers if site else [])
    data: dict[str, Any] = {}
    for key in BUSINESS_DATA_FIELDS:
        data[key] = getattr(business, key)
    for key in SITE_DATA_FIELDS:
        data[key] = getattr(site, key) if site else None
    data["chargers"] = [
        {
            "charger_type": charger.charger_type,
            "quantity": charger.quantity,
            "other_description": charger.other_description,
        }
        for charger in sorted(chargers, key=lambda item: (_as_utc(item.created_at), item.charger_type))
    ]
    data["declaration_accepted"] = bool(business.declaration_accepted)
    return data


def build_route_facts(business: Business, site: Site | None = None, chargers: list[Charger] | None = None) -> dict[str, Any]:
    site = site if site is not None else business.site
    chargers = chargers if chargers is not None else (site.chargers if site else [])
    has_complete_charger_config = any(
        charger.quantity is not None and charger.quantity > 0 for charger in chargers
    )
    if has_complete_charger_config:
        charger_config_known: bool | None = True
    elif business.charger_configuration_note or business.proposed_charger_count is not None or chargers:
        charger_config_known = False
    else:
        charger_config_known = None
    existing = business.has_existing_electricity_connection
    new_required = business.new_dedicated_connection_required
    if existing is True and new_required is False:
        use = "expand_existing"
    elif new_required is True:
        use = "new_dedicated"
    else:
        use = None
    return {
        "establishing_ev_charging_station": business.is_establishing_ev_station,
        "station_type": business.station_facility_type,
        "site_state": site.state if site else None,
        "site_district": site.district if site else None,
        "site_taluka": site.taluka if site else None,
        "site_pincode": site.pincode if site else None,
        "jurisdiction_confirmed": site.jurisdiction_confirmed if site else None,
        "has_existing_electricity_connection": existing,
        "new_dedicated_connection_required": new_required,
        "existing_connection_use": use,
        "occupancy_type": site.occupancy_type if site else None,
        "occupancy_clarity": (
            None if not site or site.occupancy_type is None
            else site.occupancy_type != "unclear"
        ),
        "requested_load_known": business.requested_load is not None,
        "contract_demand_known": business.contract_demand is not None,
        "charger_configuration_known": charger_config_known,
        "different_journey_requested": False,
    }


def _as_utc(value: datetime | None) -> datetime:
    if value is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def serialize_business(business: Business) -> dict[str, Any]:
    fields = [
        "id", "session_id", "is_synthetic", "name", "business_type", "entity_type", "description",
        "is_establishing_ev_station", "station_facility_type", "has_existing_electricity_connection",
        "new_dedicated_connection_required", "existing_connection_notes", "proposed_charger_count",
        "charger_configuration_note",
        *BUSINESS_DATA_FIELDS,
        "declaration_accepted", "latest_case_id", "latest_application_id",
    ]
    payload = {key: getattr(business, key) for key in fields}
    payload["declaration_accepted_at"] = _iso(business.declaration_accepted_at)
    payload["created_at"] = _iso(business.created_at)
    payload["updated_at"] = _iso(business.updated_at)
    return payload


def serialize_site(site: Site | None) -> dict[str, Any] | None:
    if site is None:
        return None
    fields = ["id", "business_id", *SITE_DATA_FIELDS, "created_at", "updated_at"]
    payload = {key: getattr(site, key) for key in fields}
    payload["created_at"] = _iso(site.created_at)
    payload["updated_at"] = _iso(site.updated_at)
    return payload


def serialize_charger(charger: Charger) -> dict[str, Any]:
    return {
        "id": charger.id,
        "site_id": charger.site_id,
        "charger_type": charger.charger_type,
        "quantity": charger.quantity,
        "other_description": charger.other_description,
        "notes": charger.notes,
    }


def get_business_or_404(db: Session, business_id: str) -> Business:
    business = db.get(Business, business_id)
    if business is None:
        raise LookupError(f"Business '{business_id}' was not found.")
    return business


def create_business(
    db: Session,
    *,
    name: str,
    session_id: str | None = None,
    is_synthetic: bool = False,
    business_type: str | None = None,
    entity_type: str | None = None,
    description: str | None = None,
    is_establishing_ev_station: bool | None = None,
    station_facility_type: str | None = None,
    language: str = "en",
    mode: str = "text",
) -> Business:
    if session_id:
        session = db.get(UserSession, session_id)
        if session is None:
            raise LookupError(f"Session '{session_id}' was not found.")
        if session.business is not None:
            raise ValueError("This session already has a business profile.")
    else:
        session = UserSession(
            language=language, mode=mode, user_identifier="local-user", context={},
        )
        db.add(session)
        db.flush()
    business = Business(
        session_id=session.id,
        name=name.strip(),
        is_synthetic=is_synthetic,
        business_type=business_type,
        entity_type=entity_type,
        description=description,
        is_establishing_ev_station=is_establishing_ev_station,
        station_facility_type=station_facility_type,
    )
    db.add(business)
    db.flush()
    site = Site(business_id=business.id)
    db.add(site)
    db.flush()
    business.site = site
    record_audit(
        db, event_type="business_created", entity_type="business", entity_id=business.id,
        session_id=session.id, detail={"is_synthetic": is_synthetic},
    )
    return business


def get_business_detail(db: Session, business_id: str) -> dict[str, Any]:
    business = get_business_or_404(db, business_id)
    site = business.site
    chargers = sorted(site.chargers, key=lambda item: (_as_utc(item.created_at), item.charger_type)) if site else []
    data = collect_application_data(business, site, chargers)
    sources = load_sources(db)
    validation = validate_application_data(data, sources)
    facts = build_route_facts(business, site, chargers)
    route = evaluate_route(facts, sources)
    return {
        "business": serialize_business(business),
        "site": serialize_site(site),
        "chargers": [serialize_charger(item) for item in chargers],
        "application_data": data,
        "route_facts": facts,
        "route_preview": route,
        "application_progress": validation["completeness"],
        "missing_fields": validation["missing_fields"],
        "declaration": {
            "accepted": bool(business.declaration_accepted),
            "accepted_at": _iso(business.declaration_accepted_at),
            "place": business.declaration_place,
            "paragraphs": DECLARATION_TEXT,
            "source_note": DECLARATION_SOURCE_NOTE,
            "source_id": "SRC-MSEDCL-EVCS-FORM",
            "manual_acceptance_required": True,
        },
        "disclaimer": NOT_APPROVAL_DISCLAIMER,
    }


def get_or_create_session(db: Session, session_id: str) -> UserSession:
    session = db.get(UserSession, session_id)
    if session is None:
        raise LookupError(f"Session '{session_id}' was not found.")
    return session


def get_or_create_case(db: Session, business: Business):
    """Return the stable readiness case for a business, creating it if needed."""
    from app.models import ReadinessCase
    from app.regulatory.constants import ROUTE_CODE

    if business.latest_case_id:
        case = db.get(ReadinessCase, business.latest_case_id)
        if case is not None and case.business_id == business.id:
            return case
    case = ReadinessCase(business_id=business.id, route_code=ROUTE_CODE, facts={}, evaluation={})
    db.add(case)
    db.flush()
    business.latest_case_id = case.id
    return case


def accept_declaration(db: Session, business: Business, *, accepted: bool, place: str | None) -> dict[str, Any]:
    if accepted:
        if place is not None:
            business.declaration_place = _clean_text(place, "declaration_place", 120)
        business.declaration_accepted = True
        business.declaration_accepted_at = utcnow()
    else:
        business.declaration_accepted = False
        business.declaration_accepted_at = None
    business.updated_at = utcnow()
    record_audit(
        db, event_type="declaration_accepted" if accepted else "declaration_withdrawn",
        entity_type="business", entity_id=business.id, session_id=business.session_id,
        detail={"accepted": accepted, "source_id": "SRC-MSEDCL-EVCS-FORM"},
    )
    return {
        "accepted": business.declaration_accepted,
        "accepted_at": _iso(business.declaration_accepted_at),
        "place": business.declaration_place,
    }
