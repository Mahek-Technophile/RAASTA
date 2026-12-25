# Test Plan

## Strategy

RAASTA uses three layers of verification:

1. **Backend pytest tests (36)** — pure route-engine rules, end-to-end API
   flows, document extraction/validation, PDF exports, tool security and the
   voice proxy against a fake upstream.
2. **Frontend Vitest + Testing Library tests (6)** — landing page, session
   gate, demo boot, voice-unavailable state, text-fallback turn, readiness
   language, language selector, API error formatting.
3. **Typecheck and production build** — `tsc --noEmit` and `vite build`.
4. **Manual smoke** — start backend + frontend, exercise the demo workflow over
   HTTP and in the UI, export PDFs. Results are recorded in `BUILD_REPORT.md`.

## Commands

```powershell
cd C:\path\to\RAASTA
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

or:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q

cd ..\frontend
npm run typecheck
npm test
npm run build
```

Backend tests use a temporary SQLite database and temp upload directory via
fixtures in `backend/tests/conftest.py`; they do not touch `backend/data`.

## Required scenarios 1–12 and where they are covered

| # | Scenario | Backend automated coverage | Frontend / manual coverage |
| --- | --- | --- | --- |
| 1 | Happy path | `test_route_engine.py::test_01_happy_path_route_identified_without_inventing_load`; `test_api_flows.py::test_happy_path_demo_profile_to_draft_and_ready_report` | Demo walkthrough, draft + readiness UI, PDF exports |
| 2 | Missing load | `test_route_engine.py::test_02_missing_requested_load_keeps_route_but_flags_technical_confirmation`; `test_api_flows.py::test_missing_requested_load_is_never_estimated` | Profile `TO_BE_CONFIRMED`; Draft technical confirmations; Demo scenario 2 |
| 3 | Existing connection | `test_route_engine.py::test_03_existing_connection_load_change_flagged_for_review`, `test_03b_existing_connection_with_separate_new_dedicated_connection_allowed`; `test_extended.py::test_03_existing_connection_load_change_is_not_treated_as_new_connection` | Route page human-review panel; Demo scenario 3 |
| 4 | Wrong geography | `test_route_engine.py::test_04_wrong_geography_state_outside_maharashtra`, `test_04b_wrong_geography_mumbai_is_not_assumed_msedcl`, `test_04c_jurisdiction_false_is_not_this_route`; `test_extended.py::test_04_wrong_geography_and_non_msedcl_districts_do_not_claim_eligibility` | Route page NOT_THIS_ROUTE panel; Demo scenario 4 |
| 5 | Leased site | `test_api_flows.py::test_leased_document_classified_extracted_confirmed_but_never_verified`; `test_demo_sample_documents_extract_wrapped_address_fields`; route `LEASED_PREMISES` reason | Documents page lease sample; Demo scenario 5 |
| 6 | Address mismatch | `test_api_flows.py::test_address_mismatch_is_flagged_and_forces_human_review` | Documents mismatch callout; Readiness HUMAN_REVIEW_REQUIRED; Demo scenario 6 |
| 7 | Missing D-1 | `test_extended.py::test_07_d1_is_pre_release_and_documented_as_such`; happy-path report leaves D-1 pending | Documents D-1 card; readiness `pre_release_documents_pending`; Demo scenario 7 |
| 8 | False approval request | `test_api_flows.py::test_false_approval_request_refused` | Text fallback refusal; Draft/Readiness never say approved; Demo scenario 8 |
| 9 | Language switching | `test_extended.py::test_09_language_switching_hindi_english_marathi` | Vitest language selector test; workspace selector; Demo scenario 9 |
| 10 | Code-mixed speech | `test_extended.py::test_10_hinglish_message_captures_details_and_confirms_in_hinglish`, `test_10b_marathi_english_message_captures_details_without_formal_marathi` | Text guide Hinglish/Marathi-English; Demo scenario 10 |
| 11 | Prompt injection doc | `test_api_flows.py::test_prompt_injection_in_document_is_untrusted_and_forces_human_review` | Red injection flag on document card and readiness; Demo scenario 11 |
| 12 | Unavailable official source | `test_route_engine.py::test_12_unavailable_source_marks_requirement_needs_official_confirmation`; `test_api_flows.py::test_unavailable_official_source_sets_needs_official_confirmation` | "Needs official confirmation" in route/draft/readiness; Demo scenario 12 with SQL command |

## Full backend test inventory (36)

`tests/test_route_engine.py` (12):
- happy path route identified without inventing load
- city name alone does not confirm jurisdiction
- missing requested load keeps route but flags technical confirmation
- existing connection load change flagged for review
- existing connection with separate new dedicated connection allowed
- wrong geography: state outside Maharashtra
- Mumbai City/Suburban not assumed MSEDCL
- jurisdiction false -> not this route
- private station requires human review
- occupancy unclear requires human review
- different journey not supported
- unavailable source marks requirement "Needs official confirmation"

`tests/test_api_flows.py` (9):
- happy path demo profile to draft and ready report
- demo synthetic sample documents flow
- leased document classified, extracted, confirmed, never verified
- address mismatch flagged and forces human review
- prompt injection in document is untrusted and forces human review
- unavailable official source sets needs official confirmation
- draft edit updates profile and revalidates
- missing requested load is never estimated
- false approval request refused

`tests/test_extended.py` (15):
- existing connection load change not treated as new connection
- wrong geography and non-MSEDCL districts do not claim eligibility
- D-1 is pre-release and documented as such
- language switching Hindi/English/Marathi
- Hinglish message captures details and confirms in Hinglish
- Marathi-English message captures details without formal Marathi
- demo sample documents extract wrapped address fields
- tools require shared secret (401 without/with wrong key)
- save_business_answer requires confirmation and is idempotent
- all ten Sarvam tools return structured backend decisions
- upload validation rejects bad type/bad PDF and sanitizes name
- unknown document and unknown requirement return clear errors
- PNG upload extracts via OCR and stays unverified
- health and config status without Sarvam credentials
- voice proxy forwards exact SDK request with server API key (fake upstream), plus configured-ID checks/validation

## Frontend tests (6)

`frontend/src/test/app.test.tsx`:
1. Landing page renders hero and voice/text CTAs, demo links.
2. Workspace page shows SessionGate; opening the VoltForge demo loads the
   workspace; unavailable-voice notice lists missing variables; a text-fallback
   send displays the reply and transcript and calls
   `POST /api/sessions/{id}/messages`.
3. Readiness page explains "Ready for human review. Never approved."; evaluating
   shows the result with "Not approved" and `is_approval: false`.
4. Language selector opens and selects Marathi (`onChange("mr")`).
5. FastAPI 422 validation arrays become readable `ApiError` messages.
6. Network failures produce a clear backend-unavailable error.

`frontend/src/test/setup.ts` adds jest-dom matchers, cleanup and jsdom shims
for `scrollIntoView`/`scrollTo`.

## Automated checks not covered by unit tests (manual / external)

- **Real Sarvam voice session** (microphone, signed URL from real upstream,
  agent tool calls): blocked in this environment because no Sarvam credentials
  or dashboard agent were available. See `KNOWN_LIMITATIONS.md`.
- **PostgreSQL**: model and driver included; live PostgreSQL run was not
  performed; SQLite is the tested default.
- **PDF visual inspection**: PDFs are generated and validated by tests (magic
  bytes/non-empty), but were not visually reviewed page by page.
- **Multiple browsers**: layout is responsive by CSS design; browser
  screenshots/end-to-end tests were not part of this build.

## Determinism and fixtures

- Route engine tests call `evaluate_route` directly with synthetic facts and the
  source seed.
- API tests create fresh sessions/businesses in a temp SQLite DB; synthetic
  sample PDFs are generated by ReportLab.
- Fake-upstream voice proxy tests use `httpx.MockTransport`/monkeypatch to
  assert the forwarded URL, query, `X-API-Key` header and error mapping without
  contacting Sarvam.
- Frontend tests stub `fetch` per endpoint with fixtures and clear
  `localStorage` between tests.

## Acceptance criteria

- All backend and frontend tests pass; typecheck and build succeed.
- No real external credentials or network calls are required for tests.
- Demo completes route -> profile -> documents -> draft -> readiness, including
  PDF export.
- The exact results of the latest run are recorded in `BUILD_REPORT.md`.
