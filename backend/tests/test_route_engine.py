"""Deterministic route-engine tests (Test 1–4, Test 12)."""
from __future__ import annotations

from app.regulatory.rules import evaluate_route
from app.regulatory.sources import source_map


def happy_facts() -> dict:
    return {
        "establishing_ev_charging_station": True,
        "station_type": "public",
        "site_state": "Maharashtra",
        "site_district": "Pune",
        "site_taluka": "Pune City",
        "site_pincode": "411001",
        "jurisdiction_confirmed": True,
        "has_existing_electricity_connection": False,
        "new_dedicated_connection_required": True,
        "occupancy_type": "leased",
        "requested_load_known": False,
        "contract_demand_known": False,
        "charger_configuration_known": True,
    }


def test_01_happy_path_route_identified_without_inventing_load():
    result = evaluate_route(happy_facts())
    assert result["route_code"] == "MSEDCL_EVCS_NEW_CONNECTION"
    assert result["outcome"] == "EVCS_ROUTE_IDENTIFIED"
    assert result["outcome_label"] == "MSEDCL EVCS route identified"
    codes = {w["code"] for w in result["warnings"]}
    assert "TECHNICAL_VALUES_MISSING" in codes
    assert all("will not calculate" in w["text"] or "does not calculate" in w["text"] for w in result["warnings"] if w["code"] == "TECHNICAL_VALUES_MISSING")
    assert "load" not in result["facts"].get("calculated_load_kw", {})
    assert result["de_licensed_distinction"]["verified"] is True
    assert "de-licensed" in result["de_licensed_distinction"]["statement"]
    assert "automatically satisfied" in result["de_licensed_distinction"]["caveat"]


def test_01b_city_name_alone_does_not_confirm_jurisdiction():
    facts = happy_facts()
    facts["jurisdiction_confirmed"] = None
    result = evaluate_route(facts)
    assert result["outcome"] == "ACTION_REQUIRED"
    assert any(m["code"] == "JURISDICTION_CONFIRMATION_REQUIRED" for m in result["missing_facts"])
    assert any("city name alone" in a for a in result["next_actions"])


def test_02_missing_requested_load_keeps_route_but_flags_technical_confirmation():
    facts = happy_facts()
    facts["requested_load_known"] = False
    facts["contract_demand_known"] = True
    result = evaluate_route(facts)
    assert result["outcome"] == "EVCS_ROUTE_IDENTIFIED"
    warning = next(w for w in result["warnings"] if w["code"] == "TECHNICAL_VALUES_MISSING")
    assert "does not calculate" in warning["text"]
    assert "qualified electrical professional" in warning["text"]


def test_03_existing_connection_load_change_flagged_for_review():
    facts = happy_facts()
    facts["has_existing_electricity_connection"] = True
    facts["new_dedicated_connection_required"] = False
    result = evaluate_route(facts)
    assert result["outcome"] == "HUMAN_REVIEW_REQUIRED"
    assert any(r["code"] == "EXISTING_CONNECTION_LOAD_CHANGE" for r in result["human_review_reasons"])
    assert "Change of Load" in result["not_this_route_explanation"]
    assert "new-connection application" in result["not_this_route_explanation"]


def test_03b_existing_connection_with_separate_new_dedicated_connection_allowed():
    facts = happy_facts()
    facts["has_existing_electricity_connection"] = True
    facts["new_dedicated_connection_required"] = True
    result = evaluate_route(facts)
    assert result["outcome"] == "EVCS_ROUTE_IDENTIFIED"
    assert any(r["code"] == "NEW_DEDICATED_CONNECTION_WITH_EXISTING" for r in result["reasons"])
    assert any(w["code"] == "NEAREST_CONSUMER_REQUIRED" for w in result["warnings"])


def test_04_wrong_geography_state_outside_maharashtra():
    facts = happy_facts()
    facts["site_state"] = "Gujarat"
    facts["site_district"] = "Ahmedabad"
    result = evaluate_route(facts)
    assert result["outcome"] == "NOT_THIS_ROUTE"
    assert any(r["code"] == "OUTSIDE_MAHARASHTRA" for r in result["not_this_route_reasons"])
    assert "outside Maharashtra" in result["not_this_route_explanation"]


def test_04b_wrong_geography_mumbai_is_not_assumed_msedcl():
    facts = happy_facts()
    facts["site_district"] = "Mumbai Suburban"
    result = evaluate_route(facts)
    assert result["outcome"] == "NOT_THIS_ROUTE"
    assert any(r["code"] == "NON_MSEDCL_DISTRICT" for r in result["not_this_route_reasons"])


def test_04c_jurisdiction_false_is_not_this_route():
    facts = happy_facts()
    facts["jurisdiction_confirmed"] = False
    result = evaluate_route(facts)
    assert result["outcome"] == "NOT_THIS_ROUTE"
    assert any(r["code"] == "JURISDICTION_NOT_CONFIRMED" for r in result["not_this_route_reasons"])


def test_private_station_requires_human_review():
    facts = happy_facts()
    facts["station_type"] = "private"
    result = evaluate_route(facts)
    assert result["outcome"] == "HUMAN_REVIEW_REQUIRED"
    assert any(r["code"] == "PRIVATE_OR_CAPTIVE_STATION" for r in result["human_review_reasons"])


def test_occupancy_unclear_requires_human_review():
    facts = happy_facts()
    facts["occupancy_type"] = "unclear"
    result = evaluate_route(facts)
    assert result["outcome"] == "HUMAN_REVIEW_REQUIRED"
    assert any(r["code"] == "OCCUPANCY_UNCLEAR" for r in result["human_review_reasons"])


def test_different_journey_not_supported():
    facts = happy_facts()
    facts["different_journey_requested"] = True
    result = evaluate_route(facts)
    assert result["outcome"] == "NOT_THIS_ROUTE"
    assert any(r["code"] == "OTHER_JOURNEY_REQUESTED" for r in result["not_this_route_reasons"])


def test_12_unavailable_source_marks_requirement_needs_official_confirmation():
    sources = source_map()
    sources["SRC-MOP-EVCI-2024"] = {
        **sources["SRC-MOP-EVCI-2024"], "is_available": False, "status": "UNAVAILABLE",
    }
    result = evaluate_route(happy_facts(), sources)
    assert result["outcome"] == "EVCS_ROUTE_IDENTIFIED"  # route facts still fit
    assert result["requires_official_confirmation"] is True
    assert result["de_licensed_distinction"]["verified"] is False
    assert "Needs official confirmation" in result["de_licensed_distinction"]["statement"]
    assert any(w["code"] == "SOURCE_UNAVAILABLE" and "SRC-MOP-EVCI-2024" in w["source_ids"] for w in result["warnings"])
