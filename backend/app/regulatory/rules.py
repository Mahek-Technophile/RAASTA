"""Deterministic route evaluation for the MSEDCL EVCS new-connection journey.

The LLM never makes this decision. The result depends only on explicit facts and
the source registry. Unknown facts produce ACTION_REQUIRED; they are not guessed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.regulatory.constants import (
    ROUTE_CODE,
    ROUTE_OUTCOME_LABELS,
    ROUTE_TITLE,
    SOURCE_UNAVAILABLE_STATUSES,
)
from app.regulatory.jurisdiction import (
    NON_MSEDCL_DISTRICTS,
    is_known_maharashtra_district,
    normalize_district,
    normalize_state,
)
from app.regulatory.sources import source_map

FACT_KEYS = [
    "establishing_ev_charging_station",
    "station_type",
    "site_state",
    "site_district",
    "site_taluka",
    "site_pincode",
    "jurisdiction_confirmed",
    "has_existing_electricity_connection",
    "new_dedicated_connection_required",
    "existing_connection_use",
    "occupancy_type",
    "occupancy_clarity",
    "requested_load_known",
    "contract_demand_known",
    "charger_configuration_known",
    "different_journey_requested",
]

STATION_TYPE_ALIASES = {
    "public": "public",
    "public charging station": "public",
    "public ev charging station": "public",
    "semi_public": "semi_public",
    "semi-public": "semi_public",
    "semi public": "semi_public",
    "community": "semi_public",
    "private": "private",
    "private charging station": "private",
    "captive": "captive",
    "unknown": None,
}

OCCUPANCY_ALIASES = {
    "owned": "owned",
    "own": "owned",
    "leased": "leased",
    "lease": "leased",
    "licensed": "licensed",
    "unclear": "unclear",
    "unknown": "unclear",
}


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    if isinstance(value, str):
        cleaned = value.strip().lower()
        if cleaned in {"true", "yes", "y", "1"}:
            return True
        if cleaned in {"false", "no", "n", "0"}:
            return False
    return None


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(str(value).strip().split())
    return cleaned or None


def normalize_facts(raw: dict[str, Any] | None) -> dict[str, Any]:
    raw = raw or {}
    facts: dict[str, Any] = {}
    facts["establishing_ev_charging_station"] = _as_bool(raw.get("establishing_ev_charging_station"))
    station = _clean_text(raw.get("station_type"))
    facts["station_type"] = STATION_TYPE_ALIASES.get(station.lower(), station.lower()) if station else None
    facts["site_state"] = normalize_state(_clean_text(raw.get("site_state")))
    district = _clean_text(raw.get("site_district"))
    facts["site_district"] = district
    facts["site_district_normalized"] = normalize_district(district)
    facts["site_taluka"] = _clean_text(raw.get("site_taluka"))
    facts["site_pincode"] = _clean_text(raw.get("site_pincode"))
    facts["jurisdiction_confirmed"] = _as_bool(raw.get("jurisdiction_confirmed"))
    facts["has_existing_electricity_connection"] = _as_bool(raw.get("has_existing_electricity_connection"))
    facts["new_dedicated_connection_required"] = _as_bool(raw.get("new_dedicated_connection_required"))
    facts["existing_connection_use"] = _clean_text(raw.get("existing_connection_use"))
    occupancy = _clean_text(raw.get("occupancy_type"))
    facts["occupancy_type"] = OCCUPANCY_ALIASES.get(occupancy.lower(), occupancy.lower()) if occupancy else None
    facts["occupancy_clarity"] = _as_bool(raw.get("occupancy_clarity"))
    facts["requested_load_known"] = _as_bool(raw.get("requested_load_known"))
    facts["contract_demand_known"] = _as_bool(raw.get("contract_demand_known"))
    facts["charger_configuration_known"] = _as_bool(raw.get("charger_configuration_known"))
    facts["different_journey_requested"] = _as_bool(raw.get("different_journey_requested"))
    return facts


def _source_available(sources: dict[str, dict] | None, source_id: str) -> bool:
    if not sources or source_id not in sources:
        return True
    src = sources[source_id]
    return bool(src.get("is_available", True)) and src.get("status") not in SOURCE_UNAVAILABLE_STATUSES


def _reason(code: str, text: str, source_ids: list[str]) -> dict[str, Any]:
    return {"code": code, "text": text, "source_ids": source_ids}


def _issue(code: str, text: str, source_ids: list[str], severity: str = "WARNING") -> dict[str, Any]:
    return {"code": code, "text": text, "source_ids": source_ids, "severity": severity}


def evaluate_route(
    raw_facts: dict[str, Any] | None,
    sources: dict[str, dict] | None = None,
) -> dict[str, Any]:
    facts = normalize_facts(raw_facts)
    sources = sources or source_map()

    reasons: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    next_actions: list[str] = []
    not_this_route_reasons: list[dict[str, Any]] = []
    human_review_reasons: list[dict[str, Any]] = []

    form_ok = _source_available(sources, "SRC-MSEDCL-EVCS-FORM")
    docs_ok = _source_available(sources, "SRC-MSEDCL-EVCS-DOCS")
    mop_ok = _source_available(sources, "SRC-MOP-EVCI-2024")
    merc_ok = _source_available(sources, "SRC-MERC-MYT-2025")
    requires_confirmation = not (form_ok and docs_ok and mop_ok)

    if not form_ok:
        warnings.append(_issue(
            "SOURCE_UNAVAILABLE",
            "Needs official confirmation: the official MSEDCL EVCS application form source is currently unavailable, so form requirements cannot be treated as verified.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "HIGH",
        ))
    if not docs_ok:
        warnings.append(_issue(
            "SOURCE_UNAVAILABLE",
            "Needs official confirmation: the official MSEDCL EVCS document checklist source is currently unavailable, so the document list cannot be treated as verified.",
            ["SRC-MSEDCL-EVCS-DOCS"],
            "HIGH",
        ))
    if not mop_ok:
        warnings.append(_issue(
            "SOURCE_UNAVAILABLE",
            "Needs official confirmation: the Ministry of Power 2024 EV charging guidelines source is currently unavailable, so the de-licensed statement cannot be verified now.",
            ["SRC-MOP-EVCI-2024"],
            "HIGH",
        ))
    if not merc_ok:
        warnings.append(_issue(
            "SOURCE_UNAVAILABLE",
            "Needs official confirmation: the MERC/MSEDCL EV tariff source is currently unavailable, so the supply category note cannot be treated as verified.",
            ["SRC-MERC-MYT-2025"],
            "MEDIUM",
        ))

    if not_this_route_reasons:
        pass  # populated below; kept for readability

    # 1. Scope and station type
    if facts["different_journey_requested"] is True:
        not_this_route_reasons.append(_reason(
            "OTHER_JOURNEY_REQUESTED",
            "You asked about a different regulatory journey. This RAASTA build prepares only the MSEDCL EVCS new-connection application and does not complete GST, incorporation, subsidy, fire NOC, municipal or other applications.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))
    if facts["establishing_ev_charging_station"] is False:
        not_this_route_reasons.append(_reason(
            "NOT_AN_EVCS_APPLICATION",
            "The facts say this is not an EV charging station project. The MSEDCL EVCS new-connection journey applies to an electric vehicle charging station.",
            ["SRC-MSEDCL-EVCS-FORM", "SRC-MOP-EVCI-2024"],
        ))
    elif facts["establishing_ev_charging_station"] is None:
        missing.append({
            "code": "ESTABLISHING_EVCS_UNKNOWN",
            "field": "is_establishing_ev_station",
            "question": "Are you setting up an electric vehicle charging station?",
        })
        next_actions.append("Confirm that the project is an EV charging station.")
    else:
        reasons.append(_reason(
            "EVCS_PROJECT",
            "The applicant is establishing an electric vehicle charging station.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))

    station_type = facts["station_type"]
    if station_type == "public":
        reasons.append(_reason(
            "PUBLIC_EVCS",
            "The proposed facility is a public EV charging station, which is the focus of this journey.",
            ["SRC-MSEDCL-EVCS-FORM", "SRC-MOP-EVCI-2024"],
        ))
    elif station_type == "semi_public":
        reasons.append(_reason(
            "SEMI_PUBLIC_EVCS",
            "The proposed facility is a semi-public EV charging station. The MSEDCL form's Ownership Details dropdown lists Public Charging Station and Private Charging Station; confirm which official option MSEDCL expects.",
            ["SRC-MSEDCL-EVCS-FORM", "SRC-MOP-EVCI-2024"],
        ))
        warnings.append(_issue(
            "STATION_TYPE_OPTION_CONFIRMATION",
            "For a semi-public station, confirm with MSEDCL whether the official form option should be Public Charging Station or Private Charging Station.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "MEDIUM",
        ))
    elif station_type in {"private", "captive"}:
        human_review_reasons.append(_reason(
            "PRIVATE_OR_CAPTIVE_STATION",
            "The proposed facility is private or captive. This journey is scoped to public/semi-public EV charging stations. Private or captive charging may need a different supply category and document review, so a human must review before relying on this draft.",
            ["SRC-MSEDCL-EVCS-FORM", "SRC-MERC-MYT-2025"],
        ))
    elif station_type is None:
        missing.append({
            "code": "STATION_TYPE_UNKNOWN",
            "field": "station_facility_type",
            "question": "Is the charging facility public, semi-public, private or captive?",
        })
        next_actions.append("Describe the type of charging facility.")
    else:
        human_review_reasons.append(_reason(
            "STATION_TYPE_UNRECOGNISED",
            f"The station type '{station_type}' is not recognised by this rules engine. A human should review whether the MSEDCL EVCS route applies.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))

    # 2. Geography and jurisdiction
    state = facts["site_state"]
    district = facts["site_district"]
    district_norm = facts["site_district_normalized"]
    if state is None:
        missing.append({
            "code": "SITE_STATE_UNKNOWN",
            "field": "site.state",
            "question": "Which state is the exact charging station site in?",
        })
        next_actions.append("Provide the state of the exact site.")
    elif state != "maharashtra":
        not_this_route_reasons.append(_reason(
            "OUTSIDE_MAHARASHTRA",
            f"The proposed site is in {district or 'an unspecified district'}, {facts['site_state'].title()}, outside Maharashtra. This journey covers MSEDCL, a Maharashtra distribution licensee, and does not claim eligibility in other states.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))
    else:
        reasons.append(_reason(
            "SITE_IN_MAHARASHTRA",
            "The proposed site is in Maharashtra, where MSEDCL operates as a distribution licensee.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))

    if district_norm is None:
        missing.append({
            "code": "SITE_DISTRICT_UNKNOWN",
            "field": "site.district",
            "question": "Which district and taluka is the exact site in?",
        })
        next_actions.append("Provide the exact site district and taluka. A city name alone is not treated as jurisdiction proof.")
    elif district_norm in NON_MSEDCL_DISTRICTS:
        not_this_route_reasons.append(_reason(
            "NON_MSEDCL_DISTRICT",
            "Mumbai City and Mumbai Suburban are not treated as MSEDCL territory by this engine. Check your distribution licensee from your electricity bill before using this journey.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))
    elif state == "maharashtra" and not is_known_maharashtra_district(district_norm):
        missing.append({
            "code": "SITE_DISTRICT_UNRECOGNISED",
            "field": "site.district",
            "question": f"'{district}' is not in the Maharashtra district list used by this engine. Which district and taluka is the exact site in?",
        })
        next_actions.append("Confirm the district spelling and taluka.")
    elif state == "maharashtra":
        reasons.append(_reason(
            "DISTRICT_RECORDED",
            f"The site district is recorded as {district}.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))

    jurisdiction = facts["jurisdiction_confirmed"]
    if jurisdiction is False:
        not_this_route_reasons.append(_reason(
            "JURISDICTION_NOT_CONFIRMED",
            "You indicated the exact site is outside the confirmed MSEDCL licensed distribution area. This journey does not claim MSEDCL eligibility for that site.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))
    elif jurisdiction is None:
        missing.append({
            "code": "JURISDICTION_CONFIRMATION_REQUIRED",
            "field": "site.jurisdiction_confirmed",
            "question": "Is the exact site within MSEDCL's licensed distribution area? Check a recent electricity bill or ask the nearest MSEDCL office. A city name alone is not enough.",
        })
        next_actions.append("Confirm MSEDCL jurisdiction for the exact site. RAASTA does not infer it from the city name alone.")
    elif state == "maharashtra" and district_norm and district_norm not in NON_MSEDCL_DISTRICTS:
        reasons.append(_reason(
            "JURISDICTION_CONFIRMED",
            "The exact site has been explicitly marked as within MSEDCL's licensed distribution area. This is a user confirmation, not a verification by RAASTA.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))

    # 3. Existing connection / new dedicated connection
    has_existing = facts["has_existing_electricity_connection"]
    new_required = facts["new_dedicated_connection_required"]
    if has_existing is True and new_required is False:
        human_review_reasons.append(_reason(
            "EXISTING_CONNECTION_LOAD_CHANGE",
            "You already have an electricity connection and indicated that a new dedicated connection is not required. Adding chargers or increasing load on an existing connection is MSEDCL's Change of Load / Contract Demand process, not this new-connection application. A human must review the route.",
            ["SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-TARIFF-PAGE"],
        ))
    elif new_required is False:
        human_review_reasons.append(_reason(
            "NEW_CONNECTION_NOT_REQUIRED",
            "You indicated that a new dedicated electricity connection is not required. If the work is only a load change or an addition to an existing connection, the new-connection journey may not apply. A human must review the route.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))
    elif new_required is True and has_existing is True:
        reasons.append(_reason(
            "NEW_DEDICATED_CONNECTION_WITH_EXISTING",
            "A separate new dedicated electricity connection is required for the EV charging station, even though another electricity connection already exists. Collect the nearest MSEDCL consumer number so the request is assigned to the proper field office.",
            ["SRC-MSEDCL-EVCS-FORM"],
        ))
        warnings.append(_issue(
            "NEAREST_CONSUMER_REQUIRED",
            "A nearest MSEDCL consumer number is required on the form. RAASTA will not invent or guess it.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "MEDIUM",
        ))
    elif new_required is True:
        reasons.append(_reason(
            "NEW_DEDICATED_CONNECTION",
            "A new dedicated electricity connection is required for the EV charging station.",
            ["SRC-MSEDCL-EVCS-FORM", "SRC-MOP-EVCI-2024"],
        ))
    elif has_existing is True and new_required is None:
        missing.append({
            "code": "DEDICATED_CONNECTION_UNKNOWN",
            "field": "new_dedicated_connection_required",
            "question": "You already have an electricity connection. Do you need a separate new dedicated connection for the EV charging station, or only a load change on the existing connection?",
        })
        next_actions.append("Clarify whether a separate new dedicated connection is needed. A load change alone is a different MSEDCL process.")
    elif has_existing is False and new_required is None:
        missing.append({
            "code": "NEW_CONNECTION_REQUIREMENT_UNKNOWN",
            "field": "new_dedicated_connection_required",
            "question": "Please confirm that a new dedicated electricity connection is required for the EV charging station.",
        })
        next_actions.append("Confirm that a new dedicated connection is required.")
    else:
        missing.append({
            "code": "EXISTING_CONNECTION_UNKNOWN",
            "field": "has_existing_electricity_connection",
            "question": "Does the site already have an electricity connection? If yes, is it only a load-change situation?",
        })
        next_actions.append("Tell me whether an electricity connection already exists at the site.")

    # 4. Occupancy clarity (document readiness, not a substitute for route decision)
    occupancy = facts["occupancy_type"]
    if occupancy == "unclear" or facts["occupancy_clarity"] is False:
        human_review_reasons.append(_reason(
            "OCCUPANCY_UNCLEAR",
            "The site ownership or occupancy situation is unclear. The official checklist needs occupancy/ownership proof, and a human should review the facts before relying on the draft.",
            ["SRC-MSEDCL-EVCS-DOCS"],
        ))
    elif occupancy is None:
        warnings.append(_issue(
            "OCCUPANCY_NOT_RECORDED",
            "The site ownership/occupancy situation is not recorded yet. MSEDCL's checklist lists occupancy/ownership proof such as Form 8, Form 7/12, a tax document or a lease issued by the local competent authority.",
            ["SRC-MSEDCL-EVCS-DOCS"],
            "MEDIUM",
        ))
        next_actions.append("Describe whether the site is owned, leased or licensed, and prepare occupancy/ownership proof.")
    elif occupancy == "leased":
        reasons.append(_reason(
            "LEASED_PREMISES",
            "The site is leased. MSEDCL's checklist lists a lease issued by the local competent authority as one example of occupancy/ownership proof. RAASTA does not certify legal validity.",
            ["SRC-MSEDCL-EVCS-DOCS"],
        ))
    else:
        reasons.append(_reason(
            "OCCUPANCY_RECORDED",
            f"The site occupancy type is recorded as {occupancy}.",
            ["SRC-MSEDCL-EVCS-DOCS"],
        ))

    # 5. Technical values and charger configuration
    load_known = facts["requested_load_known"]
    demand_known = facts["contract_demand_known"]
    if load_known is False or demand_known is False:
        warnings.append(_issue(
            "TECHNICAL_VALUES_MISSING",
            "Requested load and/or contract demand are not available. RAASTA does not calculate or guess electrical load from charger count. Obtain a written calculation from a qualified electrical professional.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "HIGH",
        ))
        next_actions.append("Obtain requested load and contract demand from a qualified electrical professional.")
    elif load_known is True and demand_known is True:
        warnings.append(_issue(
            "TECHNICAL_VALUES_NEED_PROFESSIONAL_CONFIRMATION",
            "Requested load and contract demand are recorded from user input. They still require confirmation by a qualified electrical professional. RAASTA does not certify them.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "MEDIUM",
        ))

    if facts["charger_configuration_known"] is False:
        warnings.append(_issue(
            "CHARGER_CONFIGURATION_INCOMPLETE",
            "The charger types and per-type quantities are not complete yet. The official form asks for charger type and number of chargers. RAASTA will not convert charger counts into load.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "MEDIUM",
        ))
        next_actions.append("Enter the charger types and the number of chargers of each type.")
    elif facts["charger_configuration_known"] is None:
        warnings.append(_issue(
            "CHARGER_CONFIGURATION_UNKNOWN",
            "It is not yet known whether the charger configuration is decided. Enter charger types and quantities on the profile.",
            ["SRC-MSEDCL-EVCS-FORM"],
            "MEDIUM",
        ))

    # 6. Outcome precedence
    if not_this_route_reasons:
        outcome = "NOT_THIS_ROUTE"
    elif human_review_reasons:
        outcome = "HUMAN_REVIEW_REQUIRED"
    elif missing:
        outcome = "ACTION_REQUIRED"
    else:
        outcome = "EVCS_ROUTE_IDENTIFIED"

    if outcome == "EVCS_ROUTE_IDENTIFIED":
        summary = (
            "The stated facts fit the MSEDCL EVCS new-connection journey. This is a route indication, "
            "not an approval or eligibility certificate. Complete the missing fields, documents and "
            "professional confirmations before human review."
        )
    elif outcome == "ACTION_REQUIRED":
        summary = "More core facts are needed before this engine can identify the MSEDCL EVCS new-connection route."
    elif outcome == "HUMAN_REVIEW_REQUIRED":
        summary = "The facts raise an issue that a human must review before this application can follow the MSEDCL EVCS new-connection journey."
    else:
        summary = "The stated facts do not fit the MSEDCL EVCS new-connection journey covered by RAASTA."

    if not_this_route_reasons:
        explanation = " ".join(item["text"] for item in not_this_route_reasons)
    elif any(item["code"] in {"EXISTING_CONNECTION_LOAD_CHANGE", "NEW_CONNECTION_NOT_REQUIRED"} for item in human_review_reasons):
        explanation = (
            "If you already have an electricity connection and need more load or want to add chargers, "
            "MSEDCL's Change of Load / Contract Demand process is separate from this new-connection "
            "application. RAASTA does not complete an existing-connection load-change journey. "
            "A human should confirm whether a separate new dedicated connection is needed."
        )
    elif outcome == "HUMAN_REVIEW_REQUIRED":
        explanation = " ".join(item["text"] for item in human_review_reasons)
    else:
        explanation = None

    if mop_ok:
        de_licensed_statement = (
            "The Ministry of Power's 2024 guidelines describe setting up and operating EV charging "
            "stations as a de-licensed activity, subject to those guidelines."
        )
    else:
        de_licensed_statement = (
            "Needs official confirmation: the Ministry of Power 2024 guidelines source is currently "
            "unavailable, so the de-licensed statement cannot be verified now."
        )

    used_source_ids: list[str] = ["SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-EVCS-DOCS", "SRC-MOP-EVCI-2024", "SRC-MERC-MYT-2025"]
    return {
        "route_code": ROUTE_CODE,
        "title": ROUTE_TITLE,
        "outcome": outcome,
        "outcome_label": ROUTE_OUTCOME_LABELS[outcome],
        "summary": summary,
        "reasons": reasons,
        "not_this_route_reasons": not_this_route_reasons,
        "human_review_reasons": human_review_reasons,
        "warnings": warnings,
        "missing_facts": missing,
        "next_actions": next_actions,
        "facts": facts,
        "not_this_route_explanation": explanation,
        "de_licensed_distinction": {
            "statement": de_licensed_statement,
            "caveat": (
                "De-licensed does not mean every electricity connection, electrical safety, site or "
                "operational requirement is automatically satisfied. The MSEDCL electricity connection "
                "application, technical requirements and other permissions remain separate."
            ),
            "separate_steps": [
                "Ministry of Power guidelines: setting up and operating an EV charging station is described as de-licensed, subject to the guidelines.",
                "MSEDCL: a separate EVCS new-connection electricity application is still needed for this journey.",
                "Technical and safety requirements: load, contract demand and the D-1 premises test report need qualified professionals.",
                "Other permissions: municipal, fire, subsidy or other approvals are outside this RAASTA journey.",
            ],
            "source_ids": ["SRC-MOP-EVCI-2024", "SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-EVCS-DOCS"],
            "verified": mop_ok,
            "needs_official_confirmation": not mop_ok,
        },
        "tariff_category_note": {
            "statement": (
                "MSEDCL's current tariff order contains separate LT VIII and HT IX categories for Electric "
                "Vehicle Charging Stations. RAASTA does not choose a consumer category, supply type or tariff. "
                "Confirm the applicable category with MSEDCL before submission."
            ) if merc_ok else "Needs official confirmation: the MERC/MSEDCL EV tariff source is currently unavailable.",
            "source_ids": ["SRC-MERC-MYT-2025", "SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-TARIFF-PAGE"],
            "verified": merc_ok,
        },
        "requires_official_confirmation": requires_confirmation,
        "sources_checked": used_source_ids,
        "official_sources": [
            {"id": sid, "title": sources.get(sid, {}).get("title"), "url": sources.get(sid, {}).get("official_url")}
            for sid in used_source_ids
        ],
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }
