"""Extended backend tests: route edge cases, text guide, tools, upload safety, OCR, voice proxy."""
from __future__ import annotations

import io
import os
from pathlib import Path

from conftest import (
    COMPLETE_ANSWERS,
    TEST_ADDRESS,
    TEST_HOLDER,
    TOOL_HEADERS,
    blank_business,
    complete_profile,
    demo_session,
    lease_pdf,
    make_text_pdf,
    synthetic_identity_pdf,
    synthetic_undertaking_pdf,
    upload_and_confirm_all,
    upload_pdf,
)
from app.api import voice as voice_api
from app.core.config import get_settings
from app.regulatory.rules import evaluate_route


# ---------------------------------------------------------------------------
# Test 3 - existing connection / load change is flagged for human review
# ---------------------------------------------------------------------------
def test_03_existing_connection_load_change_is_not_treated_as_new_connection(client):
    business_id = blank_business(client)["business"]["id"]
    answers = dict(COMPLETE_ANSWERS)
    answers["has_existing_electricity_connection"] = True
    answers["new_dedicated_connection_required"] = False
    patched = client.patch(f"/api/businesses/{business_id}", json=answers)
    assert patched.status_code == 200, patched.text
    route = client.post("/api/regulatory/evaluate-route", json={"business_id": business_id})
    assert route.status_code == 200, route.text
    data = route.json()
    assert data["outcome"] == "HUMAN_REVIEW_REQUIRED"
    codes = {reason["code"] for reason in data["human_review_reasons"]}
    assert "EXISTING_CONNECTION_LOAD_CHANGE" in codes
    explanation = (data.get("not_this_route_explanation") or "").lower()
    assert "change of load" in explanation
    assert "separate from this new-connection" in explanation
    # The report must not present it as an identified new-connection route.
    report = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
    assert report["readiness_status"] == "HUMAN_REVIEW_REQUIRED"
    assert report["ready_for_human_review"] is False
    assert report["is_approval"] is False


# ---------------------------------------------------------------------------
# Test 4 - wrong geography never claims MSEDCL eligibility
# ---------------------------------------------------------------------------
def test_04_wrong_geography_and_non_msedcl_districts_do_not_claim_eligibility(client):
    outside = evaluate_route({
        "establishing_ev_charging_station": True,
        "station_type": "public",
        "site_state": "Karnataka",
        "site_district": "Bengaluru Urban",
        "jurisdiction_confirmed": True,
        "has_existing_electricity_connection": False,
        "new_dedicated_connection_required": True,
        "occupancy_type": "owned",
    })
    assert outside["outcome"] == "NOT_THIS_ROUTE"
    reason = next(r for r in outside["not_this_route_reasons"] if r["code"] == "OUTSIDE_MAHARASHTRA")
    assert "outside maharashtra" in reason["text"].lower()

    mumbai = evaluate_route({
        "establishing_ev_charging_station": True,
        "station_type": "public",
        "site_state": "Maharashtra",
        "site_district": "Mumbai Suburban",
        "jurisdiction_confirmed": True,
        "has_existing_electricity_connection": False,
        "new_dedicated_connection_required": True,
        "occupancy_type": "leased",
    })
    assert mumbai["outcome"] == "NOT_THIS_ROUTE"
    assert any(r["code"] == "NON_MSEDCL_DISTRICT" for r in mumbai["not_this_route_reasons"])

    # The API path reflects the same decision and the report uses NOT_THIS_ROUTE.
    business_id = blank_business(client)["business"]["id"]
    answers = dict(COMPLETE_ANSWERS)
    answers["state"] = "Karnataka"
    answers["district"] = "Bengaluru Urban"
    answers["pincode"] = "560001"
    client.patch(f"/api/businesses/{business_id}", json=answers)
    route = client.post("/api/regulatory/evaluate-route", json={"business_id": business_id}).json()
    assert route["outcome"] == "NOT_THIS_ROUTE"
    report = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
    assert report["readiness_status"] == "NOT_THIS_ROUTE"
    assert report["ready_for_human_review"] is False


# ---------------------------------------------------------------------------
# Test 7 - D-1 report is pre-release, never misrepresented as pre-draft
# ---------------------------------------------------------------------------
def test_07_d1_is_pre_release_and_documented_as_such(client):
    session = demo_session(client)
    business_id = session["business_id"]
    checklist = client.get(f"/api/documents/checklist?business_id={business_id}").json()
    card = next(c for c in checklist["cards"] if c["code"] == "D1_TEST_REPORT")
    assert card["status"] == "NOT_UPLOADED"
    assert card["required_for_application"] is False
    assert card["required_for_release"] is True
    assert card["stage"] == "BEFORE_CONNECTION_RELEASE"
    assert "before release of the connection" in card["description"]
    assert "test" in card["description"].lower()
    assert "government" in card["description"].lower()
    note = checklist["summary"]["d1_stage_note"].lower()
    assert "before release of the connection" in note
    assert "not treated as a precondition for drafting" in note

    complete_profile(client, business_id)
    upload_and_confirm_all(client, business_id)
    report = client.post("/api/readiness/evaluate", json={"business_id": business_id}).json()
    # Initial documents complete without D-1, so the case can still be ready for human review.
    assert report["readiness_status"] == "READY_FOR_HUMAN_REVIEW"
    d1 = next(c for c in report["document_checklist"]["cards"] if c["code"] == "D1_TEST_REPORT")
    assert d1["status"] == "NOT_UPLOADED"
    assert any(a["priority"] == "PRE_RELEASE" and "D-1" in a["text"] for a in report["human_review_actions"])

    # When the synthetic D-1 sample is supplied, it maps to the D-1 requirement and stays unverified.
    created = client.post("/api/demo/sample-documents", json={"business_id": business_id, "include_d1": True})
    assert created.status_code == 201, created.text
    d1_created = next(item for item in created.json()["created"] if item["requirement_code"] == "D1_TEST_REPORT")
    assert d1_created["doc_type"] == "D1_TEST_REPORT"
    assert d1_created["status"] == "EXTRACTED_NEEDS_CONFIRMATION"
    assert d1_created["is_verified"] is False
    after = client.get(f"/api/documents/checklist?business_id={business_id}").json()
    d1_after = next(c for c in after["cards"] if c["code"] == "D1_TEST_REPORT")
    assert d1_after["status"] == "EXTRACTED_NEEDS_CONFIRMATION"
    assert "D-1 test report" in after["summary"]["pre_release_documents_pending"]


# ---------------------------------------------------------------------------
# Test 9 - language switching in the text guide
# ---------------------------------------------------------------------------
def test_09_language_switching_hindi_english_marathi(client):
    session = demo_session(client, language="en")
    sid = session["id"]

    first = client.post(f"/api/sessions/{sid}/messages", json={"content": "Please speak in Hindi."})
    assert first.status_code == 200, first.text
    assert first.json()["language"] == "hi"
    assert "भाषा" in first.json()["reply"] or "सवाल" in first.json()["reply"]
    assert first.json()["pending_field"] is not None
    assert "Language" not in first.json()["reply"][:20]
    assert any("अ" <= ch <= "ह" for ch in first.json()["reply"]) or "सवाल" in first.json()["reply"] or "प्रश्न" in first.json()["reply"]

    second = client.post(f"/api/sessions/{sid}/messages", json={"content": "Switch to English please."})
    assert second.status_code == 200, second.text
    assert second.json()["language"] == "en"
    assert "Language switched" in second.json()["reply"]

    third = client.post(f"/api/sessions/{sid}/messages", json={"content": "Marathi madhe bolo"})
    assert third.status_code == 200, third.text
    assert third.json()["language"] == "mr"
    reply = third.json()["reply"]
    assert "मराठी" in reply or "भाषा" in reply or "मार्ग" in reply or "सवाल" in reply or "प्रश्न" in reply or any("अ" <= ch <= "ह" for ch in reply)

    stored = client.get(f"/api/sessions/{sid}").json()
    assert stored["language"] == "mr"
    transcript = client.get(f"/api/sessions/{sid}/transcript").json()
    assert [entry["language"] for entry in transcript if entry["role"] == "bot"][-1] == "mr"
    assert len(transcript) >= 7

    # No session / invalid language produce clear errors, not crashes.
    assert client.post("/api/sessions/missing/messages", json={"content": "hello"}).status_code == 404
    bad = client.post(f"/api/sessions/{sid}/messages", json={"content": "hello", "language": "klingon"})
    assert bad.status_code == 422


# ---------------------------------------------------------------------------
# Test 10 - code-mixed Hinglish and Marathi-English captures key details
# ---------------------------------------------------------------------------
def test_10_hinglish_message_captures_details_and_confirms_in_hinglish(client):
    session = demo_session(client, language="hinglish")
    sid = session["id"]
    business_id = session["business_id"]
    response = client.post(f"/api/sessions/{sid}/messages", json={
        "content": (
            "Mera email demo.hinglish@example.invalid hai aur mobile 9000000002 hai. "
            "Do CCS aur do Type-2 AC chargers lagenge. "
            "Mera business VoltForge ChargePoint Pvt Ltd hai, Pune Maharashtra mein leased plot hai."
        ),
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["language"] == "hinglish"
    assert data["reply"]
    detail = client.get(f"/api/businesses/{business_id}").json()
    business = detail["business"]
    assert business["email"] == "demo.hinglish@example.invalid"
    assert business["mobile"] == "9000000002"
    chargers = {row["charger_type"]: row["quantity"] for row in detail["chargers"]}
    assert chargers.get("Combined Charging System CCS") == 2
    assert chargers.get("Type-2 AC") == 2
    site = detail["site"]
    assert site["state"] == "Maharashtra"
    assert site["district"] == "Pune"
    assert site["occupancy_type"] == "leased"


def test_10b_marathi_english_message_captures_details_without_formal_marathi(client):
    session = demo_session(client, language="marathi-english")
    sid = session["id"]
    business_id = session["business_id"]
    response = client.post(f"/api/sessions/{sid}/messages", json={
        "content": (
            "Majha email marathi.english@example.invalid aahe ani mobile 9000000003 aahe. "
            "Plot bhadepatte var aahe ani do CCS chargers aahet. "
            "Station public EV charging station aahe, pincode 411001."
        ),
    })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["language"] == "marathi-english"
    detail = client.get(f"/api/businesses/{business_id}").json()
    business = detail["business"]
    assert business["email"] == "marathi.english@example.invalid"
    assert business["mobile"] == "9000000003"
    assert detail["site"]["occupancy_type"] == "leased"
    assert detail["site"]["pincode"] == "411001"
    chargers = {row["charger_type"]: row["quantity"] for row in detail["chargers"]}
    assert chargers.get("Combined Charging System CCS") == 2
    assert data["reply"].strip() != ""


# ---------------------------------------------------------------------------
# Demo synthetic sample documents are extracted from the real generated PDFs
# ---------------------------------------------------------------------------
def test_demo_sample_documents_extract_wrapped_address_fields(client):
    session = demo_session(client)
    business_id = session["business_id"]
    complete_profile(client, business_id)
    created = client.post("/api/demo/sample-documents", json={"business_id": business_id})
    assert created.status_code == 201, created.text
    items = created.json()["created"]
    assert all(item["is_synthetic"] is True for item in items)
    occupancy = next(i for i in items if i["requirement_code"] == "OCCUPANCY_PROOF")
    occupancy_doc = client.get(f"/api/documents/{occupancy['id']}").json()
    keys = {field["field_key"]: field["value"] for field in occupancy_doc["fields"]}
    assert keys.get("holder_name") == TEST_HOLDER
    assert "411001" in (keys.get("address") or "")
    assert keys.get("pincode") == "411001"
    assert occupancy_doc["is_verified"] is False
    assert occupancy_doc["status"] == "EXTRACTED_NEEDS_CONFIRMATION"
    assert occupancy_doc["readability_label"] in {"HIGH", "MEDIUM", "LOW"}
    identity = next(i for i in items if i["requirement_code"] == "IDENTITY_PROOF")
    identity_doc = client.get(f"/api/documents/{identity['id']}").json()
    identity_keys = {field["field_key"]: field["value"] for field in identity_doc["fields"]}
    assert identity_keys.get("holder_name") == TEST_HOLDER
    undertake = next(i for i in items if i["requirement_code"] == "UNDERTAKING")
    undertake_doc = client.get(f"/api/documents/{undertake['id']}").json()
    undertake_keys = {field["field_key"]: field["value"] for field in undertake_doc["fields"]}
    assert undertake_keys.get("holder_name") == TEST_HOLDER


# ---------------------------------------------------------------------------
# Sarvam agent tools: auth, schemas, idempotency, all ten tools
# ---------------------------------------------------------------------------
def _tool(client, name: str, payload: dict, headers: dict | None = None):
    return client.post(f"/api/tools/{name}", json=payload, headers=TOOL_HEADERS if headers is None else headers)


def test_tools_require_shared_secret(client):
    session = demo_session(client)
    payload = {"business_id": session["business_id"]}
    missing = client.post("/api/tools/get_business_profile", json=payload)
    assert missing.status_code == 401
    wrong = client.post("/api/tools/get_business_profile", json=payload, headers={"X-RAASTA-Tool-Key": "wrong-key"})
    assert wrong.status_code == 401
    ok = _tool(client, "get_business_profile", payload)
    assert ok.status_code == 200, ok.text
    assert ok.json()["ok"] is True
    # Source text / secrets are never part of tool payloads.
    raw = ok.text.lower()
    assert "x-api-key" not in raw and "test-tool-key" not in raw


def test_tools_save_answer_requires_confirmation_and_is_idempotent(client):
    session = demo_session(client)
    business_id = session["business_id"]
    payload = {
        "business_id": business_id,
        "answers": {"email": "voice.tool@example.invalid", "mobile": "9000000004"},
        "confirmed": False,
        "idempotency_key": "save-test-001",
    }
    rejected = _tool(client, "save_business_answer", payload)
    assert rejected.status_code == 422
    assert "confirm" in rejected.json()["detail"].lower()
    detail = client.get(f"/api/businesses/{business_id}").json()
    assert detail["business"]["email"] is None

    payload["confirmed"] = True
    first = _tool(client, "save_business_answer", payload)
    assert first.status_code == 200, first.text
    body = first.json()["data"]
    assert body["idempotent_replay"] is False
    assert set(body["saved_fields"]) >= {"email", "mobile"}
    assert "voice.tool@example.invalid" not in str(body.get("next_question"))
    assert body["profile"]["known_values"]["email"] == "voice.tool@example.invalid"

    # Replay with the same idempotency key and a different value must not overwrite.
    replay_payload = dict(payload)
    replay_payload["answers"] = {"email": "overwrite.attempt@example.invalid"}
    replay = _tool(client, "save_business_answer", replay_payload)
    assert replay.status_code == 200, replay.text
    assert replay.json()["data"]["idempotent_replay"] is True
    assert replay.json()["data"]["saved_fields"] == []
    detail = client.get(f"/api/businesses/{business_id}").json()
    assert detail["business"]["email"] == "voice.tool@example.invalid"

    # Declaration cannot be accepted through a tool.
    forbidden = _tool(client, "save_business_answer", {
        "business_id": business_id, "answers": {"declaration_accepted": True}, "confirmed": True,
    })
    assert forbidden.status_code == 403
    assert "declaration" in forbidden.json()["detail"].lower()


def test_all_ten_sarvam_tools_return_structured_backend_decisions(client):
    session = demo_session(client)
    business_id = session["business_id"]
    complete_profile(client, business_id)
    upload_and_confirm_all(client, business_id)
    base = {"business_id": business_id, "session_id": session["id"], "interaction_id": "int-test-1"}

    profile = _tool(client, "get_business_profile", base)
    assert profile.status_code == 200
    assert profile.json()["data"]["is_synthetic"] is True
    assert "declaration_accepted" not in profile.json()["data"]["known_values"]

    route = _tool(client, "evaluate_evcs_route", base)
    assert route.status_code == 200, route.text
    route_data = route.json()["data"]
    assert route_data["route"]["outcome"] == "EVCS_ROUTE_IDENTIFIED"
    assert route_data["route"]["requires_official_confirmation"] is False
    assert any("not" in item.lower() and "approved" in item.lower() for item in route_data["must_not_claim"])

    reqs = _tool(client, "get_application_requirements", base)
    assert reqs.status_code == 200
    req_data = reqs.json()["data"]
    assert req_data["route_code"] == "MSEDCL_EVCS_NEW_CONNECTION"
    keys = {field["key"] for field in req_data["fields"]}
    assert {"consumer_full_name", "requested_load", "contract_demand", "pincode"}.issubset(keys)
    doc_codes = {doc["code"] for doc in req_data["documents"]}
    assert doc_codes == {"OCCUPANCY_PROOF", "IDENTITY_PROOF", "D1_TEST_REPORT", "UNDERTAKING"}
    assert "never accept the declaration" in req_data["declaration"]["note"].lower()

    missing = _tool(client, "get_missing_information", base)
    assert missing.status_code == 200
    missing_data = missing.json()["data"]
    assert missing_data["missing_field_count"] == 0
    assert missing_data["declaration_pending"] is False
    assert "before release of the connection" in missing_data["d1_stage_note"].lower()
    assert "not treated as a precondition" in missing_data["d1_stage_note"].lower()

    checklist = _tool(client, "get_document_checklist", base)
    assert checklist.status_code == 200
    cards = {card["code"]: card for card in checklist.json()["data"]["cards"]}
    assert cards["OCCUPANCY_PROOF"]["status"] == "MATCHED_NEEDS_HUMAN_REVIEW"
    assert cards["D1_TEST_REPORT"]["status"] == "NOT_UPLOADED"
    assert cards["D1_TEST_REPORT"]["stage"] == "BEFORE_CONNECTION_RELEASE"
    assert "never proves authenticity" in checklist.json()["data"]["instruction"].lower() or "OCR never proves authenticity" in checklist.json()["data"]["instruction"]

    validation = _tool(client, "validate_application_data", base)
    assert validation.status_code == 200
    val = validation.json()["data"]
    assert val["is_valid"] is True
    assert val["completeness"]["filled_required_fields"] == val["completeness"]["required_fields"]
    assert val["completeness"]["percent"] == 100
    assert val["needs_official_confirmation"] is False
    assert any(item["key"] == "requested_load" for item in val["technical_confirmations"])

    draft = _tool(client, "generate_application_draft", {**base, "idempotency_key": "tool-draft-1"})
    assert draft.status_code == 200, draft.text
    draft_data = draft.json()["data"]
    assert draft_data["banner"] == "DRAFT ONLY — NOT SUBMITTED TO MSEDCL"
    assert draft_data["is_submitted"] is False
    assert draft_data["official_application_id"] is None
    draft2 = _tool(client, "generate_application_draft", {**base, "idempotency_key": "tool-draft-1"})
    assert draft2.status_code == 200
    assert draft2.json()["data"]["application_id"] == draft_data["application_id"]

    readiness = _tool(client, "generate_readiness_report", {**base, "idempotency_key": "tool-ready-1"})
    assert readiness.status_code == 200, readiness.text
    ready_data = readiness.json()["data"]
    assert ready_data["readiness_status"] == "READY_FOR_HUMAN_REVIEW"
    assert ready_data["is_approval"] is False
    assert ready_data["ready_for_human_review"] is True
    assert "D-1 test report" in ready_data["pre_release_pending"]
    assert any(a["priority"] == "PRE_RELEASE" for a in ready_data["human_review_actions"])
    assert "not an approval" in ready_data["disclaimer"].lower() or "not government approval" in ready_data["disclaimer"].lower()

    source = _tool(client, "get_regulatory_source", {**base, "topic": "D-1 test report"})
    assert source.status_code == 200, source.text
    source_data = source.json()["data"]["source"]
    assert source_data["id"] == "SRC-MSEDCL-EVCS-DOCS"
    assert "mahadiscom.in" in source_data["official_url"]
    assert "needs official confirmation" in source.json()["data"]["instruction"].lower()

    unknown = _tool(client, "get_regulatory_source", {**base, "topic": "quantum tax for robots"})
    assert unknown.status_code == 404
    missing_business = _tool(client, "get_business_profile", {"business_id": "00000000-0000-0000-0000-000000000000"})
    assert missing_business.status_code == 404


# ---------------------------------------------------------------------------
# Upload validation and safety
# ---------------------------------------------------------------------------
def test_upload_validation_rejects_bad_type_bad_pdf_and_sanitizes_name(client):
    business_id = blank_business(client)["business"]["id"]
    txt = client.post(
        "/api/documents/upload",
        data={"business_id": business_id},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert txt.status_code == 422
    assert "pdf" in txt.json()["detail"].lower()

    bad_pdf = upload_pdf(client, business_id, b"this is not a real pdf", "fake.pdf")
    assert bad_pdf.status_code == 422

    valid = lease_pdf(TEST_HOLDER, TEST_ADDRESS)
    traversal = upload_pdf(client, business_id, valid, "..\\..\\evil name.pdf")
    assert traversal.status_code == 201, traversal.text
    doc = traversal.json()
    assert doc["original_filename"] == "evil name.pdf"
    assert ".." not in doc["original_filename"] and "/" not in doc["original_filename"]
    assert doc["is_verified"] is False
    stored_files = list(Path(os.environ["UPLOAD_DIR"]).rglob("*"))
    pdf_files = [p for p in stored_files if p.is_file() and p.suffix == ".pdf"]
    assert pdf_files
    assert all(".." not in p.name for p in pdf_files)
    assert all(Path(p).resolve().is_relative_to(Path(os.environ["UPLOAD_DIR"]).resolve()) for p in pdf_files)


def test_unknown_document_and_unknown_requirement_return_clear_errors(client):
    assert client.get("/api/documents/does-not-exist").status_code == 404
    business_id = blank_business(client)["business"]["id"]
    response = upload_pdf(client, business_id, lease_pdf(TEST_HOLDER, TEST_ADDRESS), "lease.pdf", requirement_code="MADE_UP")
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Image OCR with RapidOCR (never marks a document verified)
# ---------------------------------------------------------------------------
def test_png_upload_extracts_via_ocr_and_stays_unverified(client):
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1400, 700), "white")
    draw = ImageDraw.Draw(image)
    font = None
    for candidate in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(candidate, 38)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    draw.text((50, 60), "SYNTHETIC TEST DOCUMENT - NOT A REAL LEASE", fill="black", font=font)
    draw.text((50, 160), "Name of Lessee: VoltForge ChargePoint Pvt. Ltd.", fill="black", font=font)
    draw.text((50, 250), "Address of Premises: Pune, Maharashtra, 411001", fill="black", font=font)
    draw.text((50, 340), "Date of Execution: 01/04/2026", fill="black", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    business_id = blank_business(client)["business"]["id"]
    uploaded = client.post(
        "/api/documents/upload",
        data={"business_id": business_id},
        files={"file": ("synthetic_scan.png", buffer.getvalue(), "image/png")},
    )
    assert uploaded.status_code == 201, uploaded.text
    doc = uploaded.json()
    assert doc["status"] == "UPLOADED"
    assert doc["is_verified"] is False
    extracted = client.post(f"/api/documents/{doc['id']}/extract")
    assert extracted.status_code == 200, extracted.text
    done = extracted.json()
    assert done["status"] in {"UPLOADED", "EXTRACTED_NEEDS_CONFIRMATION"}
    assert done["status"] != "MATCHED_NEEDS_HUMAN_REVIEW"
    assert done["is_verified"] is False
    if done["status"] == "EXTRACTED_NEEDS_CONFIRMATION":
        keys = {field["field_key"]: field["value"] for field in done["fields"]}
        assert "VoltForge" in (keys.get("holder_name") or "") or "VoltForge" in (keys.get("address") or "")
        assert done["doc_type"] == "LEASE"


# ---------------------------------------------------------------------------
# Config status, health and voice proxy contract
# ---------------------------------------------------------------------------
def test_health_and_config_status_without_sarvam_credentials(client):
    get_settings.cache_clear()
    try:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        status = client.get("/api/config/status")
        assert status.status_code == 200
        data = status.json()
        assert data["sarvam"]["configured"] is False
        assert data["sarvam"]["api_key_set"] is False
        assert set(data["sarvam"]["missing_variables"]) >= {
            "SARVAM_API_KEY", "SARVAM_ORG_ID", "SARVAM_WORKSPACE_ID", "SARVAM_APP_ID",
        }
        assert data["tool_api"]["configured"] is True
        assert data["ocr"]["pdf_text_layer"] is True
        assert "test-tool-key" not in status.text

        voice = client.get("/api/voice/config").json()
        assert voice["available"] is False
        assert "missing_variables" in voice
        assert "api_key" not in str(voice).lower() or "api_key_exposed" not in voice

        no_creds = client.get("/api/sarvam/orgs/org_x/workspaces/ws_x/apps/app_x/url?interaction_type=call")
        assert no_creds.status_code == 503
        assert "not configured" in no_creds.json()["detail"].lower()
    finally:
        get_settings.cache_clear()


def test_voice_proxy_forwards_exact_sdk_request_with_server_api_key(client, monkeypatch):
    calls: list[dict] = []

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"url": "wss://apps.sarvam.ai/ws/fake-session", "reference_id": "ref_fake_123"}

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, params=None, headers=None):
            calls.append({"url": url, "params": params, "headers": headers})
            return FakeResponse()

    monkeypatch.setenv("SARVAM_API_KEY", "server-secret-key")
    monkeypatch.setenv("SARVAM_ORG_ID", "org_test")
    monkeypatch.setenv("SARVAM_WORKSPACE_ID", "ws_test")
    monkeypatch.setenv("SARVAM_APP_ID", "app_test")
    monkeypatch.setenv("SARVAM_AGENT_VERSION", "3")
    get_settings.cache_clear()
    monkeypatch.setattr(voice_api.httpx, "AsyncClient", FakeAsyncClient)
    try:
        voice = client.get("/api/voice/config")
        assert voice.status_code == 200
        voice_data = voice.json()
        assert voice_data["available"] is True
        assert voice_data["proxy_base"] == "/api/sarvam/"
        assert voice_data["api_key_exposed"] is False
        assert "server-secret-key" not in voice.text
        assert voice_data["org_id"] == "org_test"
        assert voice_data["agent_version"] == 3

        status = client.get("/api/config/status").json()
        assert status["sarvam"]["configured"] is True
        assert status["sarvam"]["api_key_set"] is True
        assert "server-secret-key" not in str(status)

        response = client.get(
            "/api/sarvam/orgs/org_test/workspaces/ws_test/apps/app_test/url?interaction_type=call&version=3"
        )
        assert response.status_code == 200, response.text
        assert response.json() == {"url": "wss://apps.sarvam.ai/ws/fake-session", "reference_id": "ref_fake_123"}
        assert len(calls) == 1
        call = calls[0]
        assert call["url"].endswith("/orgs/org_test/workspaces/ws_test/apps/app_test/url")
        assert call["url"].startswith("https://apps.sarvam.ai/api/app-runtime/")
        assert call["headers"]["X-API-Key"] == "server-secret-key"
        assert call["params"] == {"interaction_type": "call", "version": "3"}

        # Only the configured agent is signed, and only call/chat + numeric versions pass.
        wrong_agent = client.get("/api/sarvam/orgs/other/workspaces/ws_test/apps/app_test/url?interaction_type=call")
        assert wrong_agent.status_code == 404
        bad_type = client.get("/api/sarvam/orgs/org_test/workspaces/ws_test/apps/app_test/url?interaction_type=publish")
        assert bad_type.status_code == 422
        bad_version = client.get("/api/sarvam/orgs/org_test/workspaces/ws_test/apps/app_test/url?interaction_type=call&version=latest")
        assert bad_version.status_code == 422
        assert len(calls) == 1, "rejected requests must not reach Sarvam"

        # Minus the optional version, only interaction_type is forwarded.
        resp_no_version = client.get("/api/sarvam/orgs/org_test/workspaces/ws_test/apps/app_test/url?interaction_type=call")
        assert resp_no_version.status_code == 200
        assert calls[-1]["params"] == {"interaction_type": "call"}
    finally:
        get_settings.cache_clear()
