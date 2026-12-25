# Future Roadmap

This build deliberately completes one journey honestly. The roadmap below
extends it without weakening the core rule: deterministic decisions, official
sources, no invented regulation, human-controlled submission.

## Near-term (pilot hardening)

- **Live Sarvam verification:** run the dashboard agent in a real Sarvam account
  for all five language modes, tune voice/latency, add evaluation scripts for
  tool-calling accuracy and interruption handling.
- **Authentication and multi-tenancy:** user accounts, per-business access
  control, secure session tokens, audit log viewer. Required before any public
  deployment.
- **PostgreSQL production path:** live test with `docker-compose.yml` or a
  managed Postgres, add Alembic migrations, connection pooling and backups.
- **Storage hardening:** encryption at rest, retention/deletion controls, virus
  scan hook, signed preview URLs, document deletion from the UI.
- **Screenshot and E2E coverage:** add Playwright runs for the full demo path
  and capture the screenshots listed in `screenshots/README.md`.
- **PDF visual polish:** page-by-page layout review, header/footer pagination,
  bilingual labels, accessible tagged PDFs.

## Product improvements

- **Full UI localisation:** translate all page chrome, help text, validation
  messages and PDF labels into Hindi and Marathi, with RTL/i18n infrastructure
  and number/date formatting.
- **Guided voice forms on screen:** highlight the active tab/field while the
  voice agent asks about it; click-to-focus from the transcript.
- **Document classification improvements:** more robust extraction from
  scanned/rotated pages, table extraction, low-confidence highlighting, clearer
  field-suggestion UI, duplicate-document detection.
- **Profile completeness assistant:** inline why-this-field-matters help,
  examples of accepted occupancy documents, state/district autocomplete from an
  official list.
- **Source change monitoring:** scheduled checks of official URLs, diff alerts
  for operators, versioned source snapshots, and a "last checked" badge in the
  UI. Never auto-apply a scraped regulation without human approval.
- **Admin console:** safe UI to update source availability/status and the
  field/document schema, with audit trail and rollback.
- **Offline/low-bandwidth mode:** cached official source summaries and a
  downloadable application pack for areas with weak connectivity.

## Regulatory expansion (only with official sources)

Each new journey must be added as its own route code, source registry set,
field schema, document set, rules and tests — never as an extra prompt in the
existing route:

- other distribution licensees / states (e.g. Adani, Tata Power, BEST) with
  their own official sources;
- MSEDCL existing-connection **change of load / contract demand** journey;
- other MSEDCL connection categories relevant to MSMEs;
- municipal/local-body permissions, fire NOC, and subsidy applications only
  where an official source and submission handoff exist.

Explicitly out of scope until a separate compliant design: automated submission,
OTP automation, fee payment, or claiming approval on behalf of MSEDCL.

## Platform and scale

- Background job queue for OCR/PDF and scheduled source checks.
- Shared rate limiting and abuse protection (Redis/API gateway).
- Observability: structured request IDs, tool-call metrics, latency traces,
  privacy-preserving error reporting.
- Deployment packaging: Dockerfiles for backend/frontend, reverse proxy config,
  HTTPS and secret manager integration.
- Accessibility audit (WCAG), keyboard navigation for the voice orb/transcript,
  screen-reader labels and reduced-motion support.
- Evaluation harness: bilingual conversation regression suite, red-team prompts
  and document injection corpus.
- Export integrations: downloadable MSEDCL field cheat-sheet PDF, CSV/JSON
  handoff for a human reviewer, optional client-side autofill helper on the
  official portal (only if permitted and safe).

## How to contribute safely

1. Add or update official sources first (`SOURCE_SEED` + JSON snapshot) with an
   honest `last_verified_date`.
2. Update the field/document schema and rules; add unit tests for every new
   rule and edge case.
3. Update both text-guide templates and Sarvam agent instructions/tools.
4. Keep all the guardrails: no auto-acceptance of declarations, no approval
   language, no invented fees/deadlines/load, no auto-verification of documents,
   and no submission to any portal.
