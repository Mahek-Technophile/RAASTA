# System Architecture

## High-level view

```text
+------------------------------ Browser (127.0.0.1:5173) ------------------------------+
| React 19 + TypeScript + Vite + Tailwind                                             |
|                                                                                     |
|  LandingPage   VoiceWorkspacePage (text fallback + VoiceOrb + transcript)           |
|  ProfilePage   RoutePage   DocumentsPage   DraftPage   ReadinessPage   SourcesPage  |
|  DemoPage                                                                            |
|                                                                                     |
|  AppContext (sessions, detail, route, checklist, draft, report, language, toast)    |
|  useSarvamVoice --> @sarvam/voice-agents-sdk/browser                                |
|       apiKey: ""  |  baseUrl: "/api/sarvam/"                                        |
+-------------------------------------------+-----------------------------------------+
                                            | Vite dev proxy (or same-origin in prod)
                                            v
+----------------------------- FastAPI backend (127.0.0.1:8000) ----------------------+
| main.py: CORS, rate limit, error handlers, routers                                  |
|                                                                                     |
|  api/                                                                               |
|   health.py       /health, /api/config/status                                       |
|   sessions.py     /api/sessions, messages, transcript                               |
|   demo.py         /api/demo/session, /api/demo/sample-documents                     |
|   businesses.py   /api/businesses, site, chargers, declaration, documents           |
|   regulatory.py   /requirements, /sources, /evaluate-route, /validate-case          |
|   documents.py    /upload, /checklist, /{id}, /extract, /validate                   |
|   applications.py /draft, /{id}, /export/pdf, /export/json                          |
|   readiness.py    /evaluate, /{case_id}/report, /export/pdf                         |
|   tools.py        10 POST tools protected by X-RAASTA-Tool-Key                      |
|   voice.py        GET /api/sarvam/orgs/{org}/workspaces/{ws}/apps/{app}/url        |
|                                                                                     |
|  regulatory/   fields.py, checklist.py, sources.py, rules.py, validation.py,        |
|                jurisdiction.py, constants.py                                        |
|  documents/    storage.py (validation), ocr.py (PyMuPDF + RapidOCR + optional       |
|                pytesseract), classifier.py, extractor.py, safety.py, checklist.py   |
|  services/     profile_service, regulatory_service, draft_service,                  |
|                readiness_service, text_agent, demo_service, registry, audit         |
|  reports/      pdf.py (ReportLab draft PDF + readiness PDF)                         |
|  models/       SQLAlchemy entities                                                  |
+-------------------------------------------+-----------------------------------------+
                                            |
                    +-----------------------+-----------------------+
                    v                                               v
       SQLite backend/data/raasta.db               uploads: backend/data/uploads
       (default; PostgreSQL optional)              (random names, validated bytes)

External (optional / live voice only):
  Sarvam app-runtime  <-- backend signed-URL proxy adds X-API-Key
  Sarvam agent tools  --> POST <public backend>/api/tools/*  (X-RAASTA-Tool-Key)
  Official regulator URLs (links only; no scraping at runtime)
```

## Request paths

### 1. App start

1. Vite serves the React app. `AppProvider` calls `/api/config/status`,
   `/api/voice/config`, `/api/regulatory/requirements`, `/api/regulatory/sources`
   with `Promise.allSettled`; failures do not crash the app.
2. A stored session ID (localStorage `raasta_session_id`) is restored by
   `GET /api/sessions/{id}`, followed by the business profile, checklist, draft
   and readiness report if they exist.
3. If no workspace is open, workspace routes show `SessionGate`, which can
   create the synthetic demo (`POST /api/demo/session`) or a blank profile.

### 2. Demo session

`POST /api/demo/session` creates a `user_sessions` row, a synthetic `businesses`
row, a `sites` row, the seeded route facts and a bilingual welcome transcript.
`GET /api/businesses/{id}` returns the profile plus `route_preview`,
`route_facts`, `application_progress`, `missing_fields` and `declaration`.

### 3. Text conversation

`POST /api/sessions/{id}/messages` runs `text_agent.handle_message`:
language-switch detection -> prompt-injection screening -> false-approval
refusal -> pending field handling -> fact extraction -> `apply_data` (profile
service) -> route/validation refresh -> bilingual reply with next question.
`application_data` and the route are always recomputed from the database, not
from chat history.

### 4. Live voice

1. User ticks microphone consent and clicks the orb.
2. `useSarvamVoice` creates `BrowserAudioInterface` and `ConversationAgent`
   with `apiKey: ""`, `baseUrl: "/api/sarvam/"`, `interaction_type: CALL`,
   16 kHz input/output, the configured org/workspace/app IDs and the start
   language. `agent_variables` seed `business_id`, `session_id` and
   `raasta_tool_base_url`.
3. The SDK requests
   `GET /api/sarvam/orgs/{org}/workspaces/{ws}/apps/{app}/url?interaction_type=call[&version=N]`.
4. `api/voice.py` checks that the IDs equal the configured ones (it is not an
   open proxy), validates `interaction_type` and numeric `version`, then
   forwards to `SARVAM_BASE_URL` with `X-API-Key` server-side. Errors map to
   clear messages (401/403 credentials, 404 agent/commit, 429 rate limit,
   502/504 upstream).
5. Transcripts arrive through `transcriptCallback`, update the live transcript
   and are persisted with `POST /api/sessions/{id}/transcript`.
6. During the call, the Sarvam agent calls the backend HTTP tools with
   `X-RAASTA-Tool-Key`. Tools return structured decisions; they never return
   raw document text. The browser refreshes detail/checklist when a bot
   transcript arrives so tool side-effects show up.

### 5. Documents

1. `POST /api/documents/upload` (multipart: `business_id`, optional
   `requirement_code`, `file`) validates and stores bytes.
2. `POST /api/documents/{id}/extract` reads PyMuPDF text or OCR, classifies
   the document, extracts fields, scans for prompt injection, saves fields.
3. `POST /api/documents/{id}/validate` applies corrections, marks selected
   fields confirmed, compares name/pincode/address with the profile and sets
   `MATCHED_NEEDS_HUMAN_REVIEW`. `is_verified` stays `false`.
4. Synthetic sample generation (`POST /api/demo/sample-documents`) uploads
   ReportLab-generated PDFs and extracts them immediately.

### 6. Draft and readiness

- `POST /api/applications/draft` builds field data, validation and source map,
  reuses an unchanged draft, or creates the next version with the banner
  `DRAFT ONLY — NOT SUBMITTED TO MSEDCL`. Draft edits through `PATCH` update
  the profile and re-validate.
- PDF exports use ReportLab with a diagonal draft watermark and disclaimer.
- `POST /api/readiness/evaluate` evaluates the route, builds the full report,
  stores it on the business's `readiness_cases` row and records an audit event.
  PDF export renders the report with the non-approval disclaimer on every page.

## Frontend structure

```text
frontend/src/
  main.tsx, App.tsx, index.css
  types/index.ts            API response types, language list, style maps, official links
  services/api.ts           typed fetch client, multipart upload, blob downloads, ApiError
  context/AppContext.tsx    session/profile/checklist/draft/report state and actions
  hooks/useSarvamVoice.ts   real Sarvam SDK lifecycle, callbacks, mute/stop, persistence
  components/               Logo, LanguageSelector, VoiceOrb, ChargerEditor, SessionGate, ui
  layouts/AppShell.tsx      sidebar, mobile drawer, utility strip, toast, footer
  pages/                    Landing, VoiceWorkspace, Profile, Route, Documents, Draft,
                            Readiness, Sources, Demo
  test/                     setup + Vitest/Testing Library tests
```

The visual system uses a warm sand/paper canvas, deep ink navy, teal and
saffron accents, Fraunces display type and Manrope body type, with custom
paper-grid, dot-road and voice-orb animations.

## Backend module rules

- Routers are thin: they parse requests, call services and map domain errors
  (`FieldError` 422, `UploadValidationError` 422, `LookupError` 404,
  `PermissionError` 403) in `main.py`.
- `regulatory/` never imports the database or FastAPI; it is pure and unit
  testable. `validation.py` takes data and a source map.
- `services/` owns transactions and audit events. `audit_events` records
  session, document, draft, readiness and tool events with no raw document text.
- `tools.py` reuses the same services as the UI, so voice and screen can never
  disagree about rules.
