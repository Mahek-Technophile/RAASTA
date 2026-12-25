# Sarvam Tool Configuration

All 10 RAASTA tools are `POST` + JSON endpoints under `/api/tools/*` and share
one authentication header:

```http
X-RAASTA-Tool-Key: <TOOL_API_KEY from backend/.env>
```

- Missing/wrong header → `401 {"detail": "Invalid or missing tool key."}`
- The comparison is constant-time (`hmac.compare_digest`).
- The default demo value is `raasta-local-demo-tool-key-change-me`; change it
  before exposing the backend publicly and use the same value in the Sarvam
  tool secret (auth type **api_key**, header name `X-RAASTA-Tool-Key`).
- Common optional request fields: `session_id`, `interaction_id`,
  `idempotency_key` (max 120 chars). Unknown extra fields are ignored.
- Successful response envelope:

```json
{
  "ok": true,
  "data": { "...": "tool-specific structured result" },
  "meta": { "tool": "tool_name", "timestamp": "2026-12-24T10:00:00+00:00" }
}
```

- `save_business_answer` returns `idempotent_replay: true` and the current
  profile when the same `idempotency_key` is replayed.
- Tools never return raw document text; only structured values, decisions and
  statuses. They are implemented in `backend/app/api/tools.py` and schemas in
  `backend/app/schemas/tools.py`.
- Every tool call writes an audit event (`tool_called`).

## Tool overview

| # | Tool name | Purpose | Required request fields |
| --- | --- | --- | --- |
| 1 | `get_business_profile` | Read the current profile, route, missing-field count, progress and declaration status. | `business_id` |
| 2 | `evaluate_evcs_route` | Run the deterministic rules engine, optionally with fact overrides, and persist the route. | `business_id` |
| 3 | `get_application_requirements` | Fetch the MSEDCL field schema, document requirements, declaration and validation summary. | `business_id` |
| 4 | `save_business_answer` | Validate and save confirmed answers, re-evaluate the route and return the next question. | `business_id`, `answers` (non-empty), `confirmed: true` |
| 5 | `get_missing_information` | List next missing route facts/fields, pending application documents, declaration and pre-release items. | `business_id` |
| 6 | `get_document_checklist` | Read the four document cards with status, stage, mismatch count and trust note. | `business_id` |
| 7 | `validate_application_data` | Validate current data: missing fields, errors, warnings, technical confirmations, unverified sources. | `business_id` |
| 8 | `generate_application_draft` | Generate or reuse the watermarked working draft (never submits). | `business_id` |
| 9 | `generate_readiness_report` | Evaluate and return the readiness summary (never approval). | `business_id` |
| 10 | `get_regulatory_source` | Look up one official source by `source_id` or a keyword `topic`. | `source_id` or `topic` |

## Detailed contracts

### 1. `get_business_profile`

Request: `{ "business_id": "..." }`

Response `data`:

```json
{
  "business_id": "...",
  "is_synthetic": true,
  "business": { "name": "...", "business_type": "...", "entity_type": "...", "description": "..." },
  "route_facts": { "...": "..." },
  "known_values": { "state": "Maharashtra", "district": "Pune", "occupancy_type": "leased" },
  "unknown_required_fields": [
    { "key": "email", "label": "Email", "question": "...", "source_id": "SRC-MSEDCL-EVCS-FORM" }
  ],
  "route": { "outcome": "ACTION_REQUIRED", "outcome_label": "Action required", "summary": "...", "missing_facts": [] },
  "declaration": { "accepted": false, "place": null, "manual_acceptance_required": true },
  "progress": { "required_fields": 36, "filled_required_fields": 12, "percent": 33, "display": "..." },
  "chargers": [ { "charger_type": "Combined Charging System CCS", "quantity": 2 } ],
  "latest_case_id": null,
  "latest_application_id": null,
  "disclaimer": "..."
}
```

`known_values` excludes blanks and `declaration_accepted`.

### 2. `evaluate_evcs_route`

Request: `{ "business_id": "...", "facts": { "site_state": "Maharashtra" } }`
(`facts` optional, overrides stored facts for this evaluation).

Response `data`: `case_id`, full compact `route` object (`outcome`,
`outcome_label`, `summary`, `reasons`, `not_this_route_reasons`,
`human_review_reasons`, `warnings`, `missing_facts`, `next_actions`,
`not_this_route_explanation`, `de_licensed_distinction`,
`tariff_category_note`, `requires_official_confirmation`, `official_sources`)
and `must_not_claim` reminders.

### 3. `get_application_requirements`

Request: `{ "business_id": "..." }`

Response `data`: `route_code`, `route_title`, `fields` (key, label, section,
type, required, options, help, question, source_id, technical_confirmation,
conditional_on, max_length — excluding `declaration_accepted`), `documents`
(code, title, description, stage, stage_label, required_for_application,
required_for_release, accepted_examples, question, source_id,
verification_required), `declaration` (paragraphs, source_note, source_id,
manual_acceptance_required, note), `validation_summary`,
`official_application_url`, `banner`, `disclaimer`.

### 4. `save_business_answer`

Request:

```json
{
  "business_id": "...",
  "answers": { "state": "Maharashtra", "district": "Pune", "occupancy_type": "leased" },
  "confirmed": true,
  "idempotency_key": "optional-key"
}
```

- `confirmed` must be `true`; the backend returns 422 otherwise ("Agent must
  confirm the answer with the user before saving...").
- `answers` must be non-empty; keys are canonical field keys or route-fact keys
  (`state`, `jurisdiction_confirmed`, `occupancy_type`, `new_dedicated_connection_required`, ...).
- `declaration_accepted` is **rejected** with 403; the agent cannot accept it.
- Invalid values return 422 with a clear message; nothing is silently guessed.

Response `data`: `saved_fields`, `idempotent_replay`, `business_id`,
`route_outcome`, `route_summary`, `progress`, `next_question` (`kind`, `field`,
`label`/`requirement_code`/`readiness_status`, `question`) and the compact
`profile`. Saving re-evaluates the route and validation.

### 5. `get_missing_information`

Request: `{ "business_id": "...", "limit": 3 }` (`limit` 1–15, default 3).

Response `data`: `route_outcome`, `missing_route_facts_count`,
`missing_field_count`, `items` (limited list of route facts and fields),
`document_questions` (pending application documents with stage),
`declaration_pending`, `pre_release_pending` (e.g. D-1), `d1_stage_note`,
`next_question`, `completeness`, and `instruction` ("Ask only the
next_question...").

### 6. `get_document_checklist`

Request: `{ "business_id": "..." }`

Response `data`: `cards` (code, title, short_title, description, help, question,
accepted_examples, stage, stage_label, required_for_application,
required_for_release, status, status_label, missing_or_pending, document_count,
best_document_id, mismatch_count, verification_required, source_id,
official_url, trust_note), `summary` (application_documents_confirmed/required,
initial_documents_complete, pre_release_documents_pending, d1_stage_note,
mismatch_count, all_mismatches, is_verified, trust_note),
`unassigned_document_count`, and `instruction`.

### 7. `validate_application_data`

Request: `{ "business_id": "..." }`

Response `data`: `business_id`, `is_valid`, `has_missing_fields`,
`has_errors`, `missing_fields`, `errors`, `warnings`,
`technical_confirmations`, `completeness`, `unverified_requirements`,
`needs_official_confirmation`.

### 8. `generate_application_draft`

Request: `{ "business_id": "...", "idempotency_key": "optional" }`

Response `data`: `application_id` (RAASTA draft ID, not an official ID),
`business_id`, `version`, `status` (`DRAFT_ONLY`), `banner`
(`DRAFT ONLY — NOT SUBMITTED TO MSEDCL`), `is_submitted: false`,
`official_application_id: null`, `reused`, `missing_count`, `error_count`,
`warning_count`, `missing_fields`, `technical_confirmations`,
`official_application_url`, `submission_note`, `disclaimer`, `instruction`.

### 9. `generate_readiness_report`

Request: `{ "business_id": "...", "idempotency_key": "optional" }`

Response `data`: `case_id`, `business_id`, `readiness_status`,
`readiness_label`, `ready_for_human_review`, `is_approval: false`,
`idempotent_replay`, `route`, `missing_field_labels`,
`route_missing_questions`, `document_statuses`, `pre_release_pending`,
`technical_requirements`, `unverified_requirements`, `mismatches`,
`human_review_actions`, `official_application_url`, `disclaimer`,
`instruction`. Status is one of `READY_FOR_HUMAN_REVIEW`, `ACTION_REQUIRED`,
`HUMAN_REVIEW_REQUIRED`, `NOT_THIS_ROUTE`.

### 10. `get_regulatory_source`

Request: `{ "source_id": "SRC-MOP-EVCI-2024" }` or
`{ "topic": "de-licensed" }` (or `"document"`, `"tariff"`, `"declaration"`,
`"load"`, `"sdk"`, `"http tool"`, etc.).

Response `data`: the full source object (`id`, `title`, `authority`,
`official_url`, `document_type`, dates, `relevant_section`,
`supports_summary`, `version_notes`, `confidence`, `status`, `is_available`,
`needs_verification`) and `instruction` to quote only what the source supports
and to say "needs official confirmation" when it is not `VERIFIED_LIVE`.

Errors: 404 for unknown source/topic, 422 when neither `source_id` nor `topic`
is given.

## Idempotency

Pass the same `idempotency_key` when retrying `save_business_answer`,
`generate_application_draft` or `generate_readiness_report` for the same user
turn. Replays return the original result with `idempotent_replay: true` (or
`reused: true` for drafts when nothing changed). Keys are stored as
`tool_idempotency` audit events.

## Example `curl` / PowerShell test

```powershell
$headers = @{ "X-RAASTA-Tool-Key" = "raasta-local-demo-tool-key-change-me" }
$body = @{ business_id = "<business-id-from-demo-session>"; session_id = "<session-id>" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/tools/get_business_profile -Headers $headers -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 6
```

Configure each tool in the Sarvam dashboard using auth type **api_key**, header
name `X-RAASTA-Tool-Key`, and the secret matching `TOOL_API_KEY`. Pass
`business_id` and `session_id` from the agent variables in the JSON body; add
`interaction_id` from the Interaction ID call-context variable if desired.
