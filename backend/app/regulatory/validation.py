"""Deterministic application-data validation against the MSEDCL field schema."""
from __future__ import annotations

import re
from typing import Any

from app.regulatory.checklist import DOCUMENT_REQUIREMENTS
from app.regulatory.constants import (
    ROUTE_CODE,
    SOURCE_UNAVAILABLE_STATUSES,
    TO_BE_CONFIRMED,
)
from app.regulatory.fields import (
    CHARGER_TYPE_OPTIONS,
    FIELD_SPECS,
    VEHICLE_TYPE_OPTIONS,
    is_field_applicable,
)
from app.regulatory.sources import source_map

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
GST_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
PINCODE_RE = re.compile(r"^[1-9][0-9]{5}$")

TECHNICAL_FIELDS = {"requested_load", "contract_demand"}
NUMERIC_FIELDS = {
    "requested_load", "contract_demand", "operation_timings_hours", "operation_timings_minutes",
}


def is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


def normalize_charger_rows(value: Any) -> list[dict[str, Any]]:
    """Accept a list of charger rows or a {type: quantity} mapping."""
    rows: list[dict[str, Any]] = []
    if isinstance(value, dict):
        for charger_type, quantity in value.items():
            if isinstance(quantity, dict):
                rows.append({
                    "charger_type": charger_type,
                    "quantity": quantity.get("quantity"),
                    "other_description": quantity.get("other_description"),
                })
            else:
                rows.append({"charger_type": charger_type, "quantity": quantity, "other_description": None})
    elif isinstance(value, list):
        for item in value:
            if not isinstance(item, dict):
                continue
            rows.append({
                "charger_type": item.get("charger_type"),
                "quantity": item.get("quantity"),
                "other_description": item.get("other_description") or item.get("description"),
            })
    return rows


def _clean_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and value.strip():
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _is_missing(spec: dict[str, Any], value: Any) -> bool:
    field_type = spec.get("type")
    if field_type == "declaration":
        return value is not True
    if field_type == "charger_table":
        rows = normalize_charger_rows(value)
        total = 0.0
        for row in rows:
            qty = _clean_number(row.get("quantity"))
            if qty is not None and qty > 0:
                total += qty
        return total <= 0
    if field_type == "multiselect":
        return not isinstance(value, list) or len(value) == 0
    return is_empty(value)


def _issue(key: str, code: str, message: str, source_id: str) -> dict[str, Any]:
    return {"key": key, "code": code, "message": message, "source_id": source_id}


def _unavailable(sources: dict[str, dict]) -> dict[str, dict]:
    return {
        sid: src for sid, src in sources.items()
        if not src.get("is_available", True) or src.get("status") in SOURCE_UNAVAILABLE_STATUSES
    }


def _validate_chargers(value: Any, source_id: str) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []
    rows = normalize_charger_rows(value)
    if not rows:
        return errors, warnings
    seen: set[str] = set()
    for index, row in enumerate(rows):
        charger_type = row.get("charger_type")
        if charger_type not in CHARGER_TYPE_OPTIONS:
            errors.append(_issue(
                "chargers", "INVALID_CHARGER_TYPE",
                f"Charger row {index + 1}: choose a charger type shown on the MSEDCL form ({', '.join(CHARGER_TYPE_OPTIONS)}).",
                source_id,
            ))
            continue
        if charger_type in seen:
            errors.append(_issue(
                "chargers", "DUPLICATE_CHARGER_TYPE",
                f"Charger type '{charger_type}' appears more than once. Combine the quantity into one row.",
                source_id,
            ))
        seen.add(charger_type)
        qty = _clean_number(row.get("quantity"))
        if qty is None or qty <= 0 or not float(qty).is_integer():
            errors.append(_issue(
                "chargers", "INVALID_CHARGER_QUANTITY",
                f"Charger type '{charger_type}': enter a whole number greater than zero.",
                source_id,
            ))
        if charger_type == "Other type Charger" and is_empty(row.get("other_description")):
            errors.append(_issue(
                "chargers", "OTHER_CHARGER_DESCRIPTION_REQUIRED",
                "Other type Charger: the description is required on the MSEDCL form when this option is used.",
                source_id,
            ))
    return errors, warnings


def validate_application_data(
    data: dict[str, Any] | None,
    sources: dict[str, dict] | None = None,
) -> dict[str, Any]:
    data = data or {}
    sources = sources or source_map()
    unavailable = _unavailable(sources)

    missing_fields: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    technical_confirmations: list[dict[str, Any]] = []
    field_status: dict[str, dict[str, Any]] = {}

    total_required = 0
    filled_required = 0

    for spec in FIELD_SPECS:
        key = spec["key"]
        value = data.get(key)
        applicable = is_field_applicable(spec, data)
        if not applicable:
            field_status[key] = {
                "key": key, "label": spec["label"], "applicable": False, "required": False,
                "filled": not _is_missing(spec, value), "source_id": spec["source_id"],
                "verification_required": spec["source_id"] in unavailable,
            }
            continue

        missing = _is_missing(spec, value)
        required = bool(spec.get("required"))
        verification_required = spec["source_id"] in unavailable
        field_status[key] = {
            "key": key, "label": spec["label"], "applicable": True, "required": required,
            "filled": not missing, "source_id": spec["source_id"],
            "verification_required": verification_required,
        }
        if required:
            total_required += 1
            if not missing:
                filled_required += 1

        if missing:
            if required:
                missing_fields.append({
                    "key": key,
                    "label": spec["label"],
                    "section": spec["section"],
                    "section_label": spec["section_label"],
                    "question": spec["question"],
                    "source_id": spec["source_id"],
                    "required": True,
                    "verification_required": verification_required,
                    "display_value": TO_BE_CONFIRMED,
                })
            continue

        field_type = spec.get("type")
        options = spec.get("options") or []

        # Option validation
        if field_type == "select" and value not in options:
            errors.append(_issue(
                key, "INVALID_OPTION",
                f"{spec['label'].rstrip(' *')}: choose one of the official options: {', '.join(options)}.",
                spec["source_id"],
            ))

        # Text length validation (MSEDCL shows 50-character limits on several fields)
        if spec.get("max_length") and isinstance(value, str) and len(value.strip()) > spec["max_length"]:
            errors.append(_issue(
                key, "MAX_LENGTH",
                f"{spec['label'].rstrip(' *')}: the official form allows at most {spec['max_length']} characters.",
                spec["source_id"],
            ))

        # Format validation
        if key == "email" and isinstance(value, str) and not EMAIL_RE.match(value.strip()):
            errors.append(_issue(key, "INVALID_EMAIL", "Enter a valid email address. MSEDCL sends application communication here.", spec["source_id"]))
        if key == "mobile" and isinstance(value, str):
            digits = re.sub(r"[\s\-()]", "", value.strip())
            if digits.startswith("+91"):
                digits = digits[3:]
            elif digits.startswith("91") and len(digits) == 12:
                digits = digits[2:]
            if not re.fullmatch(r"[6-9][0-9]{9}", digits):
                errors.append(_issue(key, "INVALID_MOBILE", "Enter a valid 10-digit Indian mobile number. Do not enter a guessed number.", spec["source_id"]))
        if key == "phone" and isinstance(value, str) and len(re.sub(r"\D", "", value)) < 6:
            errors.append(_issue(key, "INVALID_PHONE", "Enter a valid phone number or leave the field blank.", spec["source_id"]))
        if key == "pincode" and isinstance(value, str) and not PINCODE_RE.fullmatch(value.strip()):
            errors.append(_issue(key, "INVALID_PINCODE", "Enter a valid six-digit Indian pincode.", spec["source_id"]))
        if key == "gst_number" and isinstance(value, str) and value.strip():
            if not GST_RE.fullmatch(value.strip().upper()):
                errors.append(_issue(key, "INVALID_GST", "The GST number does not match the standard 15-character GSTIN format. Check it or leave it blank.", spec["source_id"]))
        if key == "aadhaar_number" and isinstance(value, str) and value.strip():
            digits = re.sub(r"\s", "", value.strip())
            if not re.fullmatch(r"[0-9]{12}", digits):
                errors.append(_issue(key, "INVALID_AADHAAR_FORMAT", "An Aadhaar number, if entered, must be 12 digits. It is optional on the form. Do not enter a synthetic or guessed number as real identity data.", spec["source_id"]))

        # Numeric validation
        if key in NUMERIC_FIELDS:
            number = _clean_number(value)
            if number is None:
                errors.append(_issue(key, "INVALID_NUMBER", f"{spec['label'].rstrip(' *')}: enter a number.", spec["source_id"]))
            elif key in TECHNICAL_FIELDS and number <= 0:
                errors.append(_issue(key, "NON_POSITIVE_TECHNICAL_VALUE", f"{spec['label'].rstrip(' *')}: enter a value greater than zero from your electrical professional's calculation.", spec["source_id"]))
            elif key == "operation_timings_hours" and not (0 <= number <= 24):
                errors.append(_issue(key, "INVALID_OPERATION_HOURS", "Operation hours per day must be between 0 and 24.", spec["source_id"]))
            elif key == "operation_timings_minutes" and not (0 <= number <= 59):
                errors.append(_issue(key, "INVALID_OPERATION_MINUTES", "Operation minutes must be between 0 and 59.", spec["source_id"]))
            elif not float(number).is_integer():
                errors.append(_issue(key, "WHOLE_NUMBER_REQUIRED", f"{spec['label'].rstrip(' *')}: enter a whole number.", spec["source_id"]))

        # Boolean validation
        if field_type == "boolean" and not isinstance(value, bool):
            errors.append(_issue(key, "INVALID_BOOLEAN", f"{spec['label'].rstrip(' *')}: enter Yes or No.", spec["source_id"]))

        # Multiselect validation
        if key == "vehicle_types":
            if not isinstance(value, list):
                errors.append(_issue(key, "INVALID_VEHICLE_TYPES", "Select one or more vehicle types from the official list.", spec["source_id"]))
            else:
                invalid = [item for item in value if item not in VEHICLE_TYPE_OPTIONS]
                if invalid:
                    errors.append(_issue(key, "INVALID_VEHICLE_TYPE_OPTION", f"Unknown vehicle type(s): {', '.join(map(str, invalid))}. Choose from: {', '.join(VEHICLE_TYPE_OPTIONS)}.", spec["source_id"]))
                if len(set(value)) != len(value):
                    errors.append(_issue(key, "DUPLICATE_VEHICLE_TYPE", "Each vehicle type should be selected only once.", spec["source_id"]))

        if field_type == "charger_table":
            charger_errors, charger_warnings = _validate_chargers(value, spec["source_id"])
            errors.extend(charger_errors)
            warnings.extend(charger_warnings)

    # Multiparty detail consistency
    multiparty = data.get("multiparty_secondary_consumers")
    if multiparty is not True and (not is_empty(data.get("multiparty_group")) or not is_empty(data.get("primary_consumer_number"))):
        warnings.append(_issue(
            "multiparty_group", "UNUSED_MULTIPARTY_DETAILS",
            "Multiparty group or primary consumer number is filled even though multiparty/triparty secondary consumers is not Yes. Remove it or correct the answer.",
            "SRC-MSEDCL-EVCS-FORM",
        ))

    # Technical confirmations are always shown for this journey.
    for key, label in (("requested_load", "Requested Load"), ("contract_demand", "Contract Demand")):
        value = data.get(key)
        if is_empty(value):
            message = (
                f"{label} is not provided. RAASTA does not calculate or guess it from charger count. "
                "Obtain a written value from a qualified electrical professional."
            )
            technical_confirmations.append({
                "key": key, "label": label, "status": "MISSING",
                "professional_confirmation_required": True, "message": message,
                "source_id": "SRC-MSEDCL-EVCS-FORM",
            })
            warnings.append(_issue(key, "TECHNICAL_VALUE_MISSING", message, "SRC-MSEDCL-EVCS-FORM"))
        else:
            unit_key = "load_unit" if key == "requested_load" else "contract_demand_unit"
            unit = data.get(unit_key) or ("kW" if key == "requested_load" else "kVA")
            message = (
                f"{label} ({value} {unit}) is a user-entered value. It must be confirmed by a qualified "
                "electrical professional before submission. RAASTA does not certify it."
            )
            technical_confirmations.append({
                "key": key, "label": label, "status": "PROFESSIONAL_CONFIRMATION_REQUIRED",
                "professional_confirmation_required": True, "message": message,
                "source_id": "SRC-MSEDCL-EVCS-FORM",
            })
            warnings.append(_issue(key, "TECHNICAL_VALUE_NEEDS_PROFESSIONAL_CONFIRMATION", message, "SRC-MSEDCL-EVCS-FORM"))

    technical_confirmations.append({
        "key": "charger_to_load",
        "label": "Load calculation",
        "status": "PROFESSIONAL_CONFIRMATION_REQUIRED",
        "professional_confirmation_required": True,
        "message": (
            "RAASTA never derives requested load or contract demand from the number of chargers. "
            "A qualified electrical professional must confirm the electrical design."
        ),
        "source_id": "SRC-MSEDCL-EVCS-FORM",
    })

    # Source governance: unavailable sources must visibly downgrade requirements.
    unverified_requirements: list[dict[str, Any]] = []
    for sid, src in unavailable.items():
        affected_fields: list[str] = []
        affected_documents: list[str] = []
        affected_route: list[str] = []
        if sid == "SRC-MSEDCL-EVCS-FORM":
            for spec in FIELD_SPECS:
                if spec["source_id"] != sid:
                    continue
                if spec["required"] and is_field_applicable(spec, data):
                    affected_fields.append(spec["label"].rstrip(" *"))
        if sid == "SRC-MSEDCL-EVCS-DOCS":
            affected_documents = [item["title"] for item in DOCUMENT_REQUIREMENTS if item["source_id"] == sid]
        if sid == "SRC-MOP-EVCI-2024":
            affected_route.append("De-licensed status of EV charging stations under the 2024 Ministry of Power guidelines")
        if sid == "SRC-MERC-MYT-2025":
            affected_route.append("MSEDCL EV charging tariff category information (LT VIII / HT IX)")
        if not (affected_fields or affected_documents or affected_route):
            continue
        message = (
            f"Needs official confirmation: {src.get('title', sid)} is marked "
            f"{str(src.get('status', 'UNAVAILABLE')).replace('_', ' ').lower()} in the source registry. "
            "Do not treat the affected requirements as verified until the official source is checked."
        )
        unverified_requirements.append({
            "source_id": sid,
            "source_title": src.get("title", sid),
            "official_url": src.get("official_url"),
            "status": src.get("status"),
            "message": message,
            "affected_fields": affected_fields,
            "affected_documents": affected_documents,
            "affected_route_statements": affected_route,
        })
        warnings.append({
            "key": None,
            "code": "SOURCE_UNAVAILABLE",
            "message": message,
            "source_id": sid,
        })

    needs_official_confirmation = bool(unverified_requirements)
    errors = [e for e in errors if e]
    completeness_percent = int(round((filled_required / total_required) * 100)) if total_required else 0

    return {
        "route_code": ROUTE_CODE,
        "is_valid": not missing_fields and not errors,
        "has_missing_fields": bool(missing_fields),
        "has_errors": bool(errors),
        "missing_fields": missing_fields,
        "errors": errors,
        "warnings": warnings,
        "technical_confirmations": technical_confirmations,
        "field_status": field_status,
        "unverified_requirements": unverified_requirements,
        "needs_official_confirmation": needs_official_confirmation,
        "completeness": {
            "required_fields": total_required,
            "filled_required_fields": filled_required,
            "percent": completeness_percent,
            "display": f"{filled_required} of {total_required} required fields complete",
        },
        "required_documents": DOCUMENT_REQUIREMENTS,
    }
