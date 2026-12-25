# Agent Tools

The Sarvam agent uses 10 backend HTTP tools. All are `POST`, JSON, and require
the header `X-RAASTA-Tool-Key` (auth type **api_key** in the Sarvam tool editor;
header name `X-RAASTA-Tool-Key`; secret value equal to `TOOL_API_KEY` in
`backend/.env`). Configure the secret through the secure masked input / workspace
secret, not in the prompt.

- **Base URL for Sarvam tool config:** `https://<your-public-backend>` (HTTPS).
  Sarvam's cloud must reach it. `http://127.0.0.1:8000` works only for local
  `curl`/PowerShell tests, **not** for Sarvam cloud tool calls.
- **Envelope:** success returns `{"ok": true, "data": {...}, "meta": {"tool": "...", "timestamp": "..."}}`. Errors return HTTP 4xx/5xx with `{"detail": "..."}`.
- **Common optional fields:** `session_id`, `interaction_id`, `idempotency_key`.
- **Amount of data:** documents are summarised; raw document text is never
  returned to the agent.

## Instruction reference format

In the Sarvam instructions the agent invokes a tool by name, for example
`call tool:get_business_profile` (or by the platform's tool-calling mechanism
generated from the tool definition). The exact syntax is controlled by the
Sarvam platform; the instructions in `agent-instructions.md` tell the agent
when to call each tool by its snake_case name.

---

## 1. `get_business_profile`

**Purpose:** Load the current RAASTA profile, route preview, missing-field count,
declaration status and latest IDs. Call at the start of a conversation or when
you need the current state.

**Request:**

```json
{
  "business_id": "{{business_id}}",
  "session_id": "{{session_id}}",
  "interaction_id": "optional"
}
```

**Response `data`:**

```json
{
  "business_id": "uuid",
  "is_synthetic": true,
  "business": { "name": "VoltForge ChargePoint Pvt. Ltd.", "business_type": "...", "entity_type": "...", "description": "..." },
  "route_facts": { "establishing_ev_charging_station": true, "station_type": "public", "site_state": "Maharashtra", "site_district": "Pune", "jurisdiction_confirmed": true },
  "known_values": { "state": "Maharashtra", "district": "Pune", "occupancy_type": "leased" },
  "unknown_required_fields": [ { "key": "email", "label": "Email", "question": "What is your email?", "source_id": "SRC-MSEDCL-EVCS-FORM" } ],
  "route": { "outcome": "ACTION_REQUIRED", "outcome_label": "Action required", "summary": "...", "missing_facts": [], "warnings": [] },
  "declaration": { "accepted": false, "place": null, "manual_acceptance_required": true },
  "progress": { "required_fields": 36, "filled_required_fields": 12, "percent": 33, "display": "..." },
  "chargers": [ { "charger_type": "Combined Charging System CCS", "quantity": 2 } ],
  "latest_case_id": null,
  "latest_application_id": null,
  "disclaimer": "..."
}
```

**Use:** never assume a field is missing or present without reading this; tell
the user what is known and ask only what is missing.

---

## 2. `evaluate_evcs_route`

**Purpose:** Run the deterministic rules engine and persist the route. Use it
when route facts change or the user asks which route applies.

**Request:**

```json
{
  "business_id": "{{business_id}}",
  "session_id": "{{session_id}}",
  "facts": { "site_state": "Maharashtra", "new_dedicated_connection_required": true }
}
```

`facts` is optional; provide it only to evaluate explicit overrides (same keys
as route facts). Saving facts first with `save_business_answer` is preferred.

**Response `data`:**

```json
{
  "case_id": "uuid",
  "route": {
    "route_code": "MSEDCL_EVCS_NEW_CONNECTION",
    "title": "MSEDCL — Electric Vehicle Charging Station New Connection",
    "outcome": "EVCS_ROUTE_IDENTIFIED",
    "outcome_label": "Route identified",
    "summary": "...",
    "reasons": [ { "code": "PUBLIC_EVCS", "text": "...", "source_ids": ["SRC-MSEDCL-EVCS-FORM"] } ],
    "not_this_route_reasons": [],
    "human_review_reasons": [],
    "warnings": [ { "code": "TECHNICAL_VALUES_MISSING", "text": "...", "source_ids": ["SRC-MSEDCL-EVCS-FORM"], "severity": "HIGH" } ],
    "missing_facts": [],
    "next_actions": [ "..." ],
    "not_this_route_explanation": null,
    "de_licensed_distinction": { "statement": "...", "caveat": "...", "separate_steps": ["..."], "verified": true, "needs_official_confirmation": false },
    "tariff_category_note": { "statement": "...", "source_ids": ["SRC-MERC-MYT-2025"], "verified": true },
    "requires_official_confirmation": false,
    "official_sources": [ { "id": "SRC-MSEDCL-EVCS-FORM", "title": "...", "url": "https://..." } ]
  },
  "must_not_claim": [
    "Do not say the application is approved or eligible.",
    "Do not invent any requirement or deadline.",
    "Do not choose a consumer category, supply type or tariff."
  ]
}
```

**Use:** read the outcome and summary exactly. If `requires_official_confirmation`
is true, mention "Needs official confirmation". Never override `NOT_THIS_ROUTE`
or `HUMAN_REVIEW_REQUIRED`.

---

## 3. `get_application_requirements`

**Purpose:** Fetch the MSEDCL field schema, document requirements, declaration
paragraphs and validation summary. Use when the user asks what the form or
checklist needs, what an option means, or about the declaration.

**Request:** `{ "business_id": "{{business_id}}", "session_id": "{{session_id}}" }`

**Response `data`:**

```json
{
  "route_code": "MSEDCL_EVCS_NEW_CONNECTION",
  "route_title": "MSEDCL — Electric Vehicle Charging Station New Connection",
  "fields": [
    { "key": "consumer_category", "label": "Consumer Category", "section": "Electricity Connection Details", "type": "select", "required": true, "options": ["1-LT-SUPPLY", "2-HT-SUPPLY/EHV"], "help": "...", "question": "...", "source_id": "SRC-MSEDCL-EVCS-FORM", "technical_confirmation": false, "conditional_on": null, "max_length": null }
  ],
  "documents": [
    { "code": "OCCUPANCY_PROOF", "title": "Occupancy / ownership proof", "description": "...", "stage": "APPLICATION", "stage_label": "Application document", "required_for_application": true, "required_for_release": true, "accepted_examples": ["Form 8", "..."], "question": "...", "source_id": "SRC-MSEDCL-EVCS-DOCS", "verification_required": false }
  ],
  "declaration": { "paragraphs": ["..."], "source_note": "...", "source_id": "SRC-MSEDCL-EVCS-FORM", "manual_acceptance_required": true, "note": "Never accept the declaration for the user..." },
  "validation_summary": { "...": "..." },
  "official_application_url": "https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS",
  "banner": "DRAFT ONLY — NOT SUBMITTED TO MSEDCL",
  "disclaimer": "..."
}
```

`declaration_accepted` is not included in `fields`; the agent cannot set it.

---

## 4. `save_business_answer`

**Purpose:** Validate and save confirmed answers, re-evaluate the route and
validation, and return the next question. The only tool that writes user facts.

**Request:**

```json
{
  "business_id": "{{business_id}}",
  "session_id": "{{session_id}}",
  "answers": {
    "state": "Maharashtra",
    "district": "Pune",
    "occupancy_type": "leased",
    "requested_load": 60,
    "load_unit": "KW",
    "chargers": [
      { "charger_type": "Combined Charging System CCS", "quantity": 2 },
      { "charger_type": "Type-2 AC", "quantity": 2 }
    ]
  },
  "confirmed": true,
  "idempotency_key": "save-{{interaction_id}}-1"
}
```

- `answers`: canonical form keys and/or route facts (`state`,
  `jurisdiction_confirmed`, `occupancy_type`, `new_dedicated_connection_required`,
  `has_existing_electricity_connection`, etc.). Several answers from one user
  turn can be saved together.
- `confirmed`: must be `true`; only after reading values back and user agreement.
- `session_id` optional but recommended.
- `declaration_accepted` is rejected with 403.
- Invalid option/value returns 422 with a specific `detail`.

**Response `data`:**

```json
{
  "saved_fields": ["state", "district", "occupancy_type"],
  "idempotent_replay": false,
  "business_id": "uuid",
  "route_outcome": "ACTION_REQUIRED",
  "route_summary": "...",
  "progress": { "required_fields": 36, "filled_required_fields": 12, "percent": 33, "display": "..." },
  "next_question": { "kind": "field", "field": "email", "label": "Email", "question": "What is your email address?" },
  "profile": { "...": "compact profile (same shape as get_business_profile data)" }
}
```

`next_question.kind` can be `route_fact`, `field`, `document`, `declaration`,
`readiness`, or `null`. Ask only that question next.

---

## 5. `get_missing_information`

**Purpose:** Get the next missing route facts/fields, pending application
document questions, declaration status and pre-release items. Use when the user
asks "what is missing?" or "what next?".

**Request:** `{ "business_id": "{{business_id}}", "session_id": "{{session_id}}", "limit": 3 }`
(`limit` 1–15, default 3).

**Response `data`:**

```json
{
  "route_outcome": "ACTION_REQUIRED",
  "missing_route_facts_count": 0,
  "missing_field_count": 24,
  "items": [
    { "kind": "field", "field": "email", "label": "Email", "section": "Applicant Details", "question": "...", "source_id": "SRC-MSEDCL-EVCS-FORM", "technical_confirmation": false }
  ],
  "document_questions": [
    { "kind": "document", "requirement_code": "OCCUPANCY_PROOF", "status": "NOT_UPLOADED", "question": "...", "stage": "APPLICATION", "stage_label": "Application document" }
  ],
  "declaration_pending": true,
  "pre_release_pending": ["D-1 test report"],
  "d1_stage_note": "The D-1 test report is required before release of the connection, not before initial application submission.",
  "next_question": { "kind": "field", "field": "email", "question": "..." },
  "completeness": { "required_fields": 36, "filled_required_fields": 12, "percent": 33, "display": "..." },
  "instruction": "Ask only the next_question..."
}
```

---

## 6. `get_document_checklist`

**Purpose:** Read the four MSEDCL document cards, their statuses, stages and
mismatch counts. Use when the user asks about documents.

**Request:** `{ "business_id": "{{business_id}}", "session_id": "{{session_id}}" }`

**Response `data` (abridged):**

```json
{
  "cards": [
    {
      "code": "D1_TEST_REPORT", "title": "D-1 test report", "short_title": "D-1 test report",
      "description": "...", "help": "...", "question": "...", "accepted_examples": ["..."],
      "stage": "BEFORE_CONNECTION_RELEASE", "stage_label": "Before connection release",
      "required_for_application": false, "required_for_release": true,
      "status": "NOT_UPLOADED", "status_label": "Not uploaded", "missing_or_pending": true,
      "document_count": 0, "best_document_id": null, "mismatch_count": 0,
      "verification_required": false, "source_id": "SRC-MSEDCL-EVCS-DOCS",
      "official_url": "https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf",
      "trust_note": "OCR and field matching do not prove authenticity..."
    }
  ],
  "summary": {
    "application_documents_confirmed": 0, "application_documents_required": 3,
    "initial_documents_complete": false, "pre_release_documents_pending": ["D-1 test report"],
    "d1_stage_note": "...", "mismatch_count": 0, "all_mismatches": [],
    "is_verified": false, "trust_note": "..."
  },
  "unassigned_document_count": 0,
  "instruction": "Explain documents in simple words. The D-1 test report is listed as required before connection release, not before drafting. OCR never proves authenticity or legal validity."
}
```

Statuses: `NOT_UPLOADED`, `UPLOADED`, `EXTRACTED_NEEDS_CONFIRMATION`,
`MATCHED_NEEDS_HUMAN_REVIEW`. Point the user to the Document Centre to upload
or confirm; never call a document verified.

---

## 7. `validate_application_data`

**Purpose:** Validate current data and get missing fields, errors, warnings,
technical confirmations and unverified sources.

**Request:** `{ "business_id": "{{business_id}}", "session_id": "{{session_id}}" }`

**Response `data`:**

```json
{
  "business_id": "uuid",
  "is_valid": false,
  "has_missing_fields": true,
  "has_errors": false,
  "missing_fields": [ { "key": "email", "label": "Email", "section": "applicant", "section_label": "Applicant Details", "question": "...", "source_id": "SRC-MSEDCL-EVCS-FORM", "required": true, "verification_required": false, "display_value": "TO_BE_CONFIRMED" } ],
  "errors": [ { "key": "email", "code": "INVALID_EMAIL", "message": "...", "source_id": "SRC-MSEDCL-EVCS-FORM" } ],
  "warnings": [ { "key": "requested_load", "code": "...", "message": "...", "source_id": "SRC-MSEDCL-EVCS-FORM" } ],
  "technical_confirmations": [ { "key": "requested_load", "label": "Requested Load", "status": "MISSING", "professional_confirmation_required": true, "message": "...", "source_id": "SRC-MSEDCL-EVCS-FORM" } ],
  "completeness": { "required_fields": 36, "filled_required_fields": 12, "percent": 33, "display": "..." },
  "unverified_requirements": [],
  "needs_official_confirmation": false
}
```

---

## 8. `generate_application_draft`

**Purpose:** Generate or reuse the working draft. Never submits.

**Request:** `{ "business_id": "{{business_id}}", "session_id": "{{session_id}}", "idempotency_key": "optional" }`

**Response `data`:**

```json
{
  "application_id": "raasta-draft-uuid",
  "business_id": "uuid",
  "version": 1,
  "status": "DRAFT_ONLY",
  "banner": "DRAFT ONLY — NOT SUBMITTED TO MSEDCL",
  "is_submitted": false,
  "official_application_id": null,
  "reused": false,
  "missing_count": 24,
  "error_count": 0,
  "warning_count": 3,
  "missing_fields": [ { "key": "email", "label": "Email" } ],
  "technical_confirmations": ["Requested load is missing. Obtain it from a qualified electrical professional..."],
  "official_application_url": "https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS",
  "submission_note": "RAASTA does not submit applications to MSEDCL, does not take payments and does not complete OTP verification. Continue manually on the official MSEDCL portal.",
  "disclaimer": "...",
  "instruction": "Tell the user the draft is ready for review and is marked DRAFT ONLY — NOT SUBMITTED TO MSEDCL. Never say it was submitted or approved."
}
```

---

## 9. `generate_readiness_report`

**Purpose:** Evaluate readiness and return the summary. Use when the user asks
whether the application is ready.

**Request:** `{ "business_id": "{{business_id}}", "session_id": "{{session_id}}", "idempotency_key": "optional" }`

**Response `data`:**

```json
{
  "case_id": "uuid",
  "business_id": "uuid",
  "readiness_status": "READY_FOR_HUMAN_REVIEW",
  "readiness_label": "Ready for human review",
  "ready_for_human_review": true,
  "is_approval": false,
  "idempotent_replay": false,
  "route": { "route_code": "MSEDCL_EVCS_NEW_CONNECTION", "title": "...", "outcome": "EVCS_ROUTE_IDENTIFIED", "outcome_label": "Route identified", "summary": "..." },
  "missing_field_labels": [],
  "route_missing_questions": [],
  "document_statuses": [ { "code": "OCCUPANCY_PROOF", "title": "Occupancy / ownership proof", "status": "MATCHED_NEEDS_HUMAN_REVIEW", "status_label": "Matched — needs human review", "stage_label": "Application document" } ],
  "pre_release_pending": ["D-1 test report"],
  "technical_requirements": ["Get requested load and contract demand checked and signed off by a qualified electrical professional...", "The D-1 test report is required before release of the connection..."],
  "unverified_requirements": [],
  "mismatches": [],
  "human_review_actions": [ { "code": "PRE_RELEASE_D1_TEST_REPORT", "priority": "PRE_RELEASE", "text": "..." } ],
  "official_application_url": "https://...",
  "disclaimer": "RAASTA is an independent preparation assistant... This is not government approval.",
  "instruction": "Read the readiness status exactly as returned. READY_FOR_HUMAN_REVIEW is not an approval..."
}
```

Say the status exactly. Always add that it is not an approval and that OTP and
final submission happen on the official MSEDCL portal.

---

## 10. `get_regulatory_source`

**Purpose:** Look up an official source by ID or topic for grounded answers.

**Request examples:**

```json
{ "source_id": "SRC-MOP-EVCI-2024", "business_id": "{{business_id}}", "session_id": "{{session_id}}" }
```

```json
{ "topic": "de-licensed", "business_id": "{{business_id}}", "session_id": "{{session_id}}" }
```

Supported topic keywords map to sources: form/field/application/declaration/otp/
load/contract demand; document/checklist/occupancy/identity/aadhaar/pan/passport/
d1/undertaking/stamp paper/lease; de-licensed/ministry of power/guidelines/2024;
tariff/merccategory/lt viii/ht ix; sdk/browser/web sdk; http tool/api tool.

**Response `data`:**

```json
{
  "source": {
    "id": "SRC-MOP-EVCI-2024",
    "title": "Guidelines for Installation and Operation of Electric Vehicle Charging Infrastructure-2024",
    "authority": "Ministry of Power, Government of India",
    "official_url": "https://evyatra.beeindia.gov.in/...",
    "document_type": "Central Government guidelines (PDF)",
    "publication_date": "2024-09-17", "effective_date": "2024-09-17",
    "last_verified_date": "2026-12-24",
    "relevant_section": "General Requirements; electricity connection provisions; tariff and de-licensing",
    "supports_summary": "...", "version_notes": "...",
    "confidence": "HIGH", "status": "VERIFIED_LIVE", "is_available": true, "needs_verification": false
  },
  "instruction": "Quote only what this source supports. If status is not VERIFIED_LIVE or is_available is false, say the requirement needs official confirmation."
}
```

Errors: 404 for unknown source/topic; 422 when neither `source_id` nor `topic`
is given.

---

## Tool-call policy summary

| User intent | Call |
| --- | --- |
| Start / state | `get_business_profile` |
| Provide facts | `save_business_answer` (after confirmation) -> use returned `next_question` |
| Route question | `save_business_answer` / `evaluate_evcs_route` |
| What is missing / next | `get_missing_information` |
| Field options / forms / declaration | `get_application_requirements` |
| Documents | `get_document_checklist` |
| Errors / validity | `validate_application_data` |
| Draft | `generate_application_draft` |
| Ready? | `generate_readiness_report` |
| Legal/source question | `get_regulatory_source` |

Retries: reuse the same `idempotency_key`. Timeouts: short, clear apology,
never invent the result. Never call a tool to accept the declaration, submit,
pay or approve — no such tool exists.

## Testing a tool locally (PowerShell)

```powershell
$headers = @{ "X-RAASTA-Tool-Key" = "raasta-local-demo-tool-key-change-me" }
$body = @{ business_id = "<business_id>"; session_id = "<session_id>" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/tools/get_business_profile `
  -Headers $headers -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 6
```
