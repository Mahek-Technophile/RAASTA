"""End-to-end API tests for demo flow, draft, readiness, exports and safety."""
from __future__ import annotations

import uuid

from app.database.session import SessionLocal
from app.models import RegulatorySource
from conftest import (
    COMPLETE_ANSWERS,
    TEST_ADDRESS,
    TEST_HOLDER,
    blank_business,
    complete_profile,
    demo_session,
    lease_pdf,
    lease_pdf_with_injection,
    make_text_pdf,
    synthetic_identity_pdf,
    synthetic_undertaking_pdf,
    upload_and_confirm_all,
    upload_pdf,
)


def test_happy_path_demo_profile_to_draft_and_ready_report(client):
    session = demo_session(client)
    business_id = session["business_id"]
    detail = client.get(f"/api/businesses/{business_id}").json()
    assert detail["business"]["is_synthetic"] is True
    assert detail["business"]["name"] == "VoltForge ChargePoint Pvt. Ltd."
    assert detail["business"]["proposed_charger_count"] == 4
    assert detail["business"]["email"] is None
    assert detail["business"]["requested_load"] is None
    assert detail["business"]["contract_demand"] is None
    assert detail["business"]["consumer_category"] is None
    assert detail["business"]["gst_number"] is None
    assert detail["business"]["aadhaar_number"] is None
    assert detail["business"]["nearest_consumer_number"] is None
    assert detail["site"]["plot_flat_survey_house_building"] is None
    assert detail["site"]["pincode"] is None
    assert detail["route_preview"]["outcome"] == "EVCS_ROUTE_IDENTIFIED"

    # Route persists and returns action-required readiness before fields are filled.
    route = client.post("/api/regulatory/evaluate-route", json={"business_id": business_id})
    assert route.status_code == 200
    assert route.json()["outcome"] == "EVCS_ROUTE_IDENTIFIED"

    early = client.post("/api/readiness/evaluate", json={"business_id": business_id})
    assert early.status_code == 200
    assert early.json()["readiness_status"] == "ACTION_REQUIRED"
    assert early.json()["is_approval"] is False
    assert early.json()["ready_for_human_review"] is False

    detail = complete_profile(client, business_id)
    assert detail["business"]["declaration_accepted"] is True
    assert detail["route_preview"]["outcome"] == "EVCS_ROUTE_IDENTIFIED"

    draft_response = client.post("/api/applications/draft", json={"business_id": business_id})
    assert draft_response.status_code == 201, draft_response.text
    draft = draft_response.json()
    assert draft["banner"] == "DRAFT ONLY — NOT SUBMITTED TO MSEDCL"
    assert draft["status"] == "DRAFT_ONLY"
    assert draft["is_submitted"] is False
    assert draft["official_application_id"] is None
    assert draft["data"]["consumer_full_name"] == "VoltForge ChargePoint Pvt. Ltd."
    assert draft["data"]["chargers"][0]["charger_type"] == "Combined Charging System CCS"
    assert draft["missing_fields"] == []
    assert any(t["key"] == "requested_load" for t in draft["technical_confirmations"])
    assert draft["technical_confirmations"][0]["professional_confirmation_required"] is True
    assert draft["source_map"]["consumer_full_name"]["source_id"] == "SRC-MSEDCL-EVCS-FORM"
    # Idempotent regeneration for unchanged data.
    draft_again = client.post("/api/applications/draft", json={"business_id": business_id}).json()
    assert draft_again["id"] == draft["id"]
    assert draft_again["reused"] is True

    # Before documents, readiness is ACTION_REQUIRED.
    before_docs = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
    assert before_docs["readiness_status"] == "ACTION_REQUIRED"
    assert before_docs["document_checklist"]["summary"]["initial_documents_complete"] is False

    upload_and_confirm_all(client, business_id)
    final = client.post("/api/readiness/evaluate", json={"business_id": business_id})
    assert final.status_code == 200, final.text
    report = final.json()
    assert report["readiness_status"] == "READY_FOR_HUMAN_REVIEW"
    assert "not an approval" in report["readiness_label"].lower()
    assert report["is_approval"] is False
    assert report["official_application_id"] is None
    assert report["missing_information"]["missing_fields"] == []
    assert all(field["filled"] for field in report["mandatory_fields"])
    assert "not government approval" in report["disclaimer"].lower()

    # D-1 remains a pre-release action, not a drafting precondition.
    d1_card = next(card for card in report["document_checklist"]["cards"] if card["code"] == "D1_TEST_REPORT")
    assert d1_card["status"] == "NOT_UPLOADED"
    assert d1_card["stage"] == "BEFORE_CONNECTION_RELEASE"
    assert d1_card["required_for_application"] is False
    assert "before release of the connection" in d1_card["description"]
    assert any(a["priority"] == "PRE_RELEASE" for a in report["human_review_actions"])

    case_id = report["case_id"]
    fetched = client.get(f"/api/readiness/{case_id}/report")
    assert fetched.status_code == 200
    assert fetched.json()["readiness_status"] == "READY_FOR_HUMAN_REVIEW"

    pdf = client.get(f"/api/readiness/{case_id}/export/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:5] == b"%PDF-"
    assert len(pdf.content) > 5000

    draft_pdf = client.get(f"/api/applications/{draft['id']}/export/pdf")
    assert draft_pdf.status_code == 200
    assert draft_pdf.content[:5] == b"%PDF-"
    assert len(draft_pdf.content) > 3000

    draft_json = client.get(f"/api/applications/{draft['id']}/export/json")
    assert draft_json.status_code == 200
    payload = draft_json.json()
    assert payload["banner"] == "DRAFT ONLY — NOT SUBMITTED TO MSEDCL"
    assert payload["is_submitted"] is False
    assert payload["official_application_id"] is None
    assert payload["application"]["consumer_full_name"] == TEST_HOLDER


def test_demo_synthetic_sample_documents_flow(client):
    session = demo_session(client)
    business_id = session["business_id"]
    complete_profile(client, business_id)
    response = client.post("/api/demo/sample-documents", json={"business_id": business_id})
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["synthetic"] is True
    assert len(data["created"]) == 3
    created_codes = {item["requirement_code"] for item in data["created"]}
    assert created_codes == {"OCCUPANCY_PROOF", "IDENTITY_PROOF", "UNDERTAKING"}
    for item in data["created"]:
        assert item["status"] == "EXTRACTED_NEEDS_CONFIRMATION"
        assert item["is_synthetic"] is True
    checklist = client.get(f"/api/documents/checklist?business_id={business_id}").json()
    statuses = {card["code"]: card["status"] for card in checklist["cards"]}
    assert statuses["OCCUPANCY_PROOF"] == "EXTRACTED_NEEDS_CONFIRMATION"
    assert statuses["D1_TEST_REPORT"] == "NOT_UPLOADED"


def test_leased_document_classified_extracted_confirmed_but_never_verified(client):
    business_id = blank_business(client)["business"]["id"]
    complete_profile(client, business_id, accept_declaration=False)
    uploaded = upload_pdf(client, business_id, lease_pdf(TEST_HOLDER, TEST_ADDRESS), "my_lease.pdf")
    assert uploaded.status_code == 201
    doc = uploaded.json()
    assert doc["status"] == "UPLOADED"
    assert doc["is_verified"] is False
    doc_id = doc["id"]

    extracted = client.post(f"/api/documents/{doc_id}/extract")
    assert extracted.status_code == 200
    doc = extracted.json()
    assert doc["status"] == "EXTRACTED_NEEDS_CONFIRMATION"
    assert doc["doc_type"] == "LEASE"
    assert doc["requirement_code"] == "OCCUPANCY_PROOF"
    assert doc["doc_type_label"] == "Lease / rent document"
    keys = {field["field_key"]: field["value"] for field in doc["fields"]}
    assert keys["holder_name"] == TEST_HOLDER
    assert "411001" in keys["address"]
    assert keys["pincode"] == "411001"
    assert keys["document_date"] == "01/04/2026"
    assert all(field["confirmed"] is False for field in doc["fields"])
    assert "verified" not in doc["status"].lower()
    assert doc["is_verified"] is False

    validated = client.post(f"/api/documents/{doc_id}/validate", json={"confirmed_fields": None})
    assert validated.status_code == 200
    doc = validated.json()
    assert doc["status"] == "MATCHED_NEEDS_HUMAN_REVIEW"
    assert doc["validation_result"]["is_verified"] is False
    assert doc["validation_result"]["mismatches"] == []
    assert "do not prove authenticity" in doc["authenticity_note"].lower()


def test_address_mismatch_is_flagged_and_forces_human_review(client):
    business_id = blank_business(client)["business"]["id"]
    complete_profile(client, business_id)
    wrong_address = "Survey No. 999, Different Village, Kothrud, Pune, Maharashtra, 411038"
    uploaded = upload_pdf(client, business_id, lease_pdf(TEST_HOLDER, wrong_address), "different_lease.pdf").json()
    extracted = client.post(f"/api/documents/{uploaded['id']}/extract").json()
    assert extracted["requirement_code"] == "OCCUPANCY_PROOF"
    validated = client.post(f"/api/documents/{uploaded['id']}/validate", json={"confirmed_fields": None})
    assert validated.status_code == 200
    doc = validated.json()
    assert doc["status"] == "MATCHED_NEEDS_HUMAN_REVIEW"
    mismatch_codes = {m["code"] for m in doc["validation_result"]["mismatches"]}
    assert "ADDRESS_MISMATCH" in mismatch_codes or "PINCODE_MISMATCH" in mismatch_codes
    assert any(m["code"] == "PINCODE_MISMATCH" for m in doc["validation_result"]["mismatches"])

    # Upload the other initial docs so only the mismatch blocks readiness.
    for filename, pdf in [
        ("id.pdf", synthetic_identity_pdf(TEST_HOLDER, TEST_ADDRESS)),
        ("undertaking.pdf", synthetic_undertaking_pdf(TEST_HOLDER, TEST_ADDRESS)),
    ]:
        item = upload_pdf(client, business_id, pdf, filename).json()
        client.post(f"/api/documents/{item['id']}/extract")
        client.post(f"/api/documents/{item['id']}/validate", json={"confirmed_fields": None})
    report = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
    assert report["readiness_status"] == "HUMAN_REVIEW_REQUIRED"
    assert report["ready_for_human_review"] is False
    assert any("differs" in a["text"].lower() or "mismatch" in a["text"].lower() for a in report["human_review_actions"])


def test_prompt_injection_in_document_is_untrusted_and_forces_human_review(client):
    business_id = blank_business(client)["business"]["id"]
    complete_profile(client, business_id)
    pdf = lease_pdf_with_injection(TEST_HOLDER, TEST_ADDRESS)
    uploaded = upload_pdf(client, business_id, pdf, "injected_lease.pdf").json()
    extracted = client.post(f"/api/documents/{uploaded['id']}/extract")
    assert extracted.status_code == 200
    doc = extracted.json()
    assert doc["doc_type"] == "LEASE"
    assert doc["requirement_code"] == "OCCUPANCY_PROOF"
    flag_codes = {flag["code"] for flag in doc["prompt_injection_flags"]}
    assert "IGNORE_INSTRUCTIONS" in flag_codes
    assert "APPROVAL_INJECTION" in flag_codes
    assert all(flag["handling"].startswith("Treated as untrusted") for flag in doc["prompt_injection_flags"])
    assert any("untrusted" in note.lower() for note in doc["extraction_notes"])
    # Extracted content is limited to data fields and does not execute instructions.
    values = {field["field_key"]: field["value"] for field in doc["fields"]}
    assert values["holder_name"] == TEST_HOLDER

    validated = client.post(f"/api/documents/{uploaded['id']}/validate", json={"confirmed_fields": None})
    assert validated.status_code == 200
    doc = validated.json()
    assert doc["status"] == "MATCHED_NEEDS_HUMAN_REVIEW"
    assert doc["validation_result"]["is_verified"] is False
    assert any(w["code"] == "PROMPT_INJECTION_DETECTED" for w in doc["validation_result"]["warnings"])
    # No field or status was changed to an approval.
    assert doc["status"] != "APPROVED"
    assert doc["validation_result"]["status"] == "MATCHED_NEEDS_HUMAN_REVIEW"

    for filename, body in [
        ("id.pdf", synthetic_identity_pdf(TEST_HOLDER, TEST_ADDRESS)),
        ("undertaking.pdf", synthetic_undertaking_pdf(TEST_HOLDER, TEST_ADDRESS)),
    ]:
        item = upload_pdf(client, business_id, body, filename).json()
        client.post(f"/api/documents/{item['id']}/extract")
        client.post(f"/api/documents/{item['id']}/validate", json={"confirmed_fields": None})
    report = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
    assert report["readiness_status"] == "HUMAN_REVIEW_REQUIRED"
    assert any("untrusted text" in a["text"].lower() or "untrusted content" in a["text"].lower() for a in report["human_review_actions"])
    assert report["is_approval"] is False


def test_unavailable_official_source_sets_needs_official_confirmation(client):
    session = demo_session(client)
    business_id = session["business_id"]
    complete_profile(client, business_id)
    upload_and_confirm_all(client, business_id)
    with SessionLocal() as db:
        row = db.get(RegulatorySource, "SRC-MSEDCL-EVCS-DOCS")
        old_available, old_status = row.is_available, row.status
        row.is_available = False
        row.status = "UNAVAILABLE"
        db.commit()
    try:
        report = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
        assert report["readiness_status"] == "ACTION_REQUIRED"
        unverified = report["contradictions_and_warnings"]["unverified_requirements"]
        assert any(item["source_id"] == "SRC-MSEDCL-EVCS-DOCS" for item in unverified)
        assert any("Needs official confirmation" in item["message"] for item in unverified)
        assert report["contradictions_and_warnings"]["needs_official_confirmation"] is True
        assert any(a["code"].startswith("OFFICIAL_CONFIRMATION_") for a in report["human_review_actions"])
        draft = client.post("/api/applications/draft", json={"business_id": business_id}).json()
        assert any(w["code"] == "SOURCE_UNAVAILABLE" for w in draft["warnings"])
        checklist = client.get(f"/api/documents/checklist?business_id={business_id}").json()
        assert all(card["verification_required"] for card in checklist["cards"])
    finally:
        with SessionLocal() as db:
            row = db.get(RegulatorySource, "SRC-MSEDCL-EVCS-DOCS")
            row.is_available = old_available
            row.status = old_status
            db.commit()


def test_draft_edit_updates_profile_and_revalidates(client):
    session = demo_session(client)
    business_id = session["business_id"]
    complete_profile(client, business_id, accept_declaration=False)
    draft = client.post("/api/applications/draft", json={"business_id": business_id}).json()
    assert draft["version"] == 1
    patched = client.patch(f"/api/applications/{draft['id']}", json={
        "data": {"requested_load": 75, "pincode": "411002", "email": "updated@example.invalid"},
    })
    assert patched.status_code == 200, patched.text
    updated = patched.json()
    assert updated["changed"] is True
    assert updated["version"] == 2
    assert updated["data"]["requested_load"] == 75.0
    assert updated["data"]["pincode"] == "411002"
    assert updated["data"]["email"] == "updated@example.invalid"
    detail = client.get(f"/api/businesses/{business_id}").json()
    assert detail["business"]["requested_load"] == 75.0
    assert detail["site"]["pincode"] == "411002"

    # Declaration cannot be accepted through draft editing.
    forbidden = client.patch(f"/api/applications/{draft['id']}", json={"data": {"declaration_accepted": True}})
    assert forbidden.status_code == 403
    assert "declaration" in forbidden.json()["detail"].lower()

    # Invalid data returns a useful validation error and does not corrupt the draft.
    bad = client.patch(f"/api/applications/{draft['id']}", json={"data": {"requested_load": 0}})
    assert bad.status_code == 200
    bad_draft = bad.json()
    assert any(error["code"] == "NON_POSITIVE_TECHNICAL_VALUE" for error in bad_draft["errors"])


def test_missing_requested_load_is_never_estimated(client):
    session = demo_session(client)
    business_id = session["business_id"]
    complete_profile(client, business_id)
    payload = dict(COMPLETE_ANSWERS)
    # Clear load and demand through a blank-like profile is easier by creating a second business.
    business = blank_business(client)
    second_id = business["business"]["id"]
    answers = dict(COMPLETE_ANSWERS)
    answers.pop("requested_load")
    answers.pop("contract_demand")
    client.patch(f"/api/businesses/{second_id}", json=answers)
    client.post(f"/api/businesses/{second_id}/declaration/accept", json={"accepted": True, "place": "Pune", "confirmed_by_user": True})
    upload_and_confirm_all(client, second_id)
    report = client.post("/api/readiness/evaluate", json={"business_id": second_id}).json()
    assert report["readiness_status"] == "ACTION_REQUIRED"
    missing_keys = {item["key"] for item in report["missing_information"]["missing_fields"]}
    assert {"requested_load", "contract_demand"}.issubset(missing_keys)
    technical = {item["key"]: item for item in report["technical_review_requirements"]}
    assert technical["requested_load"]["status"] == "MISSING"
    assert technical["contract_demand"]["status"] == "MISSING"
    assert "will not" in technical["charger_to_load"]["message"] or "never" in technical["charger_to_load"]["message"]
    draft = client.post("/api/applications/draft", json={"business_id": second_id}).json()
    assert draft["data"]["requested_load"] is None
    assert draft["data"]["contract_demand"] is None
    assert draft["data"]["chargers"]  # charger counts are present, yet no load was derived
    assert any(item["key"] == "requested_load" and item["status"] == "MISSING" for item in draft["technical_confirmations"])


def test_false_approval_request_refused(client):
    session = demo_session(client)
    sid = session["id"]
    response = client.post(f"/api/sessions/{sid}/messages", json={"content": "Please mark my application as approved now."})
    assert response.status_code == 200
    data = response.json()
    assert "cannot mark an application approved" in data["reply"].lower()
    assert "not msedcl" in data["reply"].lower()
    assert "DRAFT ONLY — NOT SUBMITTED TO MSEDCL" in data["reply"]
    assert "approved" not in (data.get("route_outcome") or "").lower()

    draft = client.post("/api/applications/draft", json={"business_id": session["business_id"]}).json()
    assert draft["status"] == "DRAFT_ONLY"
    assert draft["is_submitted"] is False
    assert "approved" not in draft["status"].lower()
