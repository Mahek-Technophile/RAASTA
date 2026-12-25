# API Documentation

Base URL (local): `http://127.0.0.1:8000`  
Interactive docs: `/docs` (Swagger UI), `/redoc`, OpenAPI JSON `/openapi.json`.

- JSON requests use `Content-Type: application/json` unless noted.
- Uploads use `multipart/form-data`.
- Errors return `{"detail": "..."}` (or FastAPI validation arrays).
- No API key is required for UI endpoints; `/api/tools/*` requires
  `X-RAASTA-Tool-Key`.
- Session/business IDs are UUIDs. RAASTA application/case IDs are **not**
  official MSEDCL IDs.

## System

| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | Service name, docs link, banner and disclaimer. |
| GET | `/health` | `{status, service, version}`. |
| GET | `/api/config/status` | Public config: demo mode, DB backend, Sarvam configured/missing variables, tool API default flag, OCR engines, limits, official URLs, route code/title, privacy notice. |
| GET | `/api/voice/config` | `{available:true, proxy_base, org_id, workspace_id, app_id, agent_version, api_key_exposed:false, initial_language_names, note}` or `{available:false, reason, missing_variables}`. Never returns the API key. |

## Sessions & demo

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/sessions` | Create a session. Body: `{language, mode: "voice"\|"text"\|"demo", profile: "blank"\|"demo", user_identifier?}`. |
| GET | `/api/sessions/{id}` | Session info, optional business and transcript. |
| PATCH | `/api/sessions/{id}` | Update `language` and/or `mode`. |
| POST | `/api/sessions/{id}/messages` | Text-guide turn. Body: `{content, language?}`. Returns reply, language, pending_field, next_question, route_outcome, route_summary, progress, transcript. |
| GET | `/api/sessions/{id}/transcript` | List transcript entries. |
| POST | `/api/sessions/{id}/transcript` | Append transcript. Body: `{role: "user"\|"bot"\|"system", content, language?, interaction_id?, source?}`. |
| POST | `/api/demo/session` | Create the synthetic VoltForge demo session. Body: `{language?, mode?, user_identifier?}`. Returns `SessionInfo` with `business_id`, `welcome_message`, `synthetic: true`. |
| POST | `/api/demo/sample-documents` | Generate and auto-extract synthetic sample PDFs. Body: `{business_id, include_d1?: false, auto_extract?: true}`. Returns `created[]`, `synthetic: true`, `notice`, `checklist`, `profile_progress`. |

Languages: `en`, `hi`, `mr`, `hinglish`, `marathi-english`.

## Business profile

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/businesses` | Create business. Body: `{name, session_id?, is_synthetic?}`. Returns full detail. |
| GET | `/api/businesses/{id}` | Full detail: `business`, `site`, `chargers`, `application_data`, `route_facts`, `route_preview`, `application_progress`, `missing_fields`, `declaration`, `disclaimer`. |
| PATCH | `/api/businesses/{id}` | Save arbitrary profile patch: business fields, site fields, route facts, canonical form keys, `chargers` rows. Returns updated full detail. Invalid values -> 422. |
| POST | `/api/businesses/{id}/site` | Create/replace site. |
| PATCH | `/api/sites/{site_id}` | Update site fields. |
| POST/PUT | `/api/sites/{site_id}/chargers` | Add or replace charger rows. |
| DELETE | `/api/sites/{site_id}/chargers/{charger_id}` | Delete a charger row. |
| POST | `/api/businesses/{id}/declaration/accept` | **Human-only** declaration acceptance. Body: `{accepted: true\|false, place?, confirmed_by_user: true}`. Returns updated detail. |
| GET | `/api/businesses/{id}/documents` | Business documents + checklist. |

`PATCH /api/businesses/{id}` example:

```json
{
  "state": "Maharashtra",
  "jurisdiction_confirmed": true,
  "occupancy_type": "leased",
  "requested_load": 60,
  "load_unit": "KW",
  "contract_demand": 75,
  "contract_demand_unit": "KVA",
  "chargers": [
    { "charger_type": "Combined Charging System CCS", "quantity": 2 },
    { "charger_type": "Type-2 AC", "quantity": 2 }
  ],
  "vehicle_types": ["2-Wheeler", "4-Wheeler"]
}
```

## Regulatory

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/regulatory/requirements?business_id=` | Route code/title, all fields, documents, sources, declaration, rules, banner, disclaimer, official URL. |
| GET | `/api/regulatory/sources` | `{items, total, last_verified_date, governance_note, official_links}`. |
| POST | `/api/regulatory/evaluate-route` | Body: `{business_id, persist?: true}`. Returns `RouteResult` (`outcome`, reasons, warnings, missing facts, next actions, de-licensed distinction, tariff note, official sources). |
| POST | `/api/regulatory/validate-case` | Body: `{business_id}`. Returns validation result for current data. |

## Documents

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/documents/upload` | Multipart: `business_id`, optional `requirement_code`, `file` (PDF/JPG/PNG ≤ 10 MB). Returns document; runs extraction or leaves `UPLOADED`. |
| GET | `/api/documents/checklist?business_id=` | Cards for the 4 requirements, unassigned documents, summary. |
| GET | `/api/documents/{id}` | One document with fields, flags and validation. |
| POST | `/api/documents/{id}/extract` | Run text-layer/OCR extraction, classification, field extraction and injection scan. |
| POST | `/api/documents/{id}/validate` | Body: `{confirmed_fields: string[] \| null, corrections?: {field_key: value}, confirmation_note?}`. Marks fields confirmed, recomputes mismatches, sets `MATCHED_NEEDS_HUMAN_REVIEW`; `is_verified` always false. |

Document statuses: `UPLOADED`, `EXTRACTED_NEEDS_CONFIRMATION`,
`MATCHED_NEEDS_HUMAN_REVIEW` (and `NOT_UPLOADED` at checklist-card level).

## Drafts

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/applications/draft` | Body: `{business_id}`. Generate or reuse the working draft. |
| GET | `/api/applications/{id}` | Serialized draft: version, banner, data, missing fields, errors, warnings, technical confirmations, source map, content hash, declaration, submission note, disclaimer. |
| PATCH | `/api/applications/{id}` | Body: `{data: {...}}`. Edit profile-backed fields through the draft, re-validate. Declaration keys are rejected. |
| GET | `/api/applications/{id}/export/pdf` | Watermarked working-draft PDF (`Content-Disposition` attachment). |
| GET | `/api/applications/{id}/export/json` | Draft JSON download. |

## Readiness

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/readiness/evaluate` | Body: `{business_id}`. Evaluates route + report, stores on `readiness_cases`. |
| GET | `/api/readiness/{case_id}/report` | Latest stored report for the case. |
| GET | `/api/readiness/{case_id}/export/pdf` | Readiness report PDF with non-approval disclaimer. |

## Sarvam agent tools (`/api/tools/*`)

All are `POST`, JSON, header `X-RAASTA-Tool-Key` required (401 otherwise):

`get_business_profile`, `evaluate_evcs_route`,
`get_application_requirements`, `save_business_answer`,
`get_missing_information`, `get_document_checklist`,
`validate_application_data`, `generate_application_draft`,
`generate_readiness_report`, `get_regulatory_source`.

See [`SARVAM_TOOL_CONFIGURATION.md`](SARVAM_TOOL_CONFIGURATION.md) for every
request and response field.

## Sarvam voice proxy

```http
GET /api/sarvam/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url
    ?interaction_type=call[&version=N]
```

- Matches the request made by `@sarvam/voice-agents-sdk/browser` when
  `baseUrl: "/api/sarvam/"` and `apiKey: ""`.
- Only the configured org/workspace/app IDs are accepted (404 otherwise).
- Allowed query keys: `interaction_type` (`call` or `chat`; 422 otherwise) and
  numeric `version` (422 otherwise).
- Forwards to `SARVAM_BASE_URL` + the configured IDs with server-side
  `X-API-Key`; returns the upstream JSON `{url, reference_id, ...}`.
- Errors: 503 not configured; 401/403 credentials; 404 agent/version not found;
  429 rate limited; 504 timeout; 502 upstream/network/unexpected response.

## Status codes

| Code | Meaning |
| --- | --- |
| 200/201 | Success. |
| 401 | Missing/wrong tool key, or upstream Sarvam auth failure. |
| 403 | Declaration acceptance attempted through a non-human path. |
| 404 | Unknown session/business/document/application/case/source/charged path, or unconfigured Sarvam agent IDs. |
| 422 | Field/upload/validation error with a readable `detail`. |
| 429 | Rate limit (in-memory middleware) or upstream Sarvam rate limit. |
| 502/504 | Upstream Sarvam/network error or timeout. |
| 500 | Generic unexpected error; check backend log for error type (no request body or document text is logged). |

## CORS and rate limiting

- Allowed origins come from `CORS_ORIGINS` (defaults include localhost/127.0.0.1
  ports 5173 and 4173). Allowed headers include `Content-Type`,
  `X-RAASTA-Tool-Key`, `Authorization`; exposed header `Content-Disposition`.
- `RATE_LIMIT_ENABLED=true` by default with `RATE_LIMIT_PER_MINUTE=300`; the
  limiter is in-memory per process (suitable for local demo, not multi-worker
  production).
