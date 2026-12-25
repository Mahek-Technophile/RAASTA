# Security and Privacy

RAASTA handles regulatory data and (in real use) identity documents. This build
is a local demonstration with synthetic data, but it implements concrete
security controls and clear privacy boundaries.

## Secrets

- `SARVAM_API_KEY` is read by the backend from `backend/.env` (or `RAASTA/.env`)
  and is **never** sent to the browser, embedded in the frontend build, logged
  or returned by any API. `/api/config/status` and `/api/voice/config` expose
  only booleans, IDs and missing-variable names; `api_key_exposed` is `false`.
- The browser SDK is created with `apiKey: ""` and `baseUrl: "/api/sarvam/"`.
  The backend signed-URL proxy adds `X-API-Key` server-side.
- The proxy is **not an open proxy**: it only signs the configured
  `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID` and `SARVAM_APP_ID`. Anything else is
  404. Query parameters are limited to `interaction_type` (`call`/`chat`) and
  a numeric `version`.
- Agent tools require `X-RAASTA-Tool-Key`, compared in constant time
  (`hmac.compare_digest`). The default `raasta-local-demo-tool-key-change-me`
  is for local demo only; change it before any public exposure and set the same
  value in the Sarvam tool secret.
- `.env` files are excluded from git and from the ZIP. `.env.example` contains
  no real secrets. `.gitignore` ignores `.env`, `.env.*` (except the example),
  local DBs and uploads.

## Upload security

- Only `.pdf`, `.jpg`, `.jpeg`, `.png` are accepted.
- Size limit `MAX_UPLOAD_MB` (default 10 MB); empty files rejected.
- Magic-byte detection (PDF, JPEG, PNG), extension consistency and declared
  content-type consistency checks.
- Display filenames are sanitised (no path parts, control/unsafe characters).
  Stored filenames are random UUIDs; `storage_path` is verified to stay inside
  the upload root before write/read (path traversal defence).
- Files are not served by any static route; they are read only through backend
  extraction, and every read re-checks the upload-root boundary.
- Reading `read_stored_file` rejects paths outside `UPLOAD_DIR` and missing files
  with clear 404 errors.

## Prompt injection and untrusted content

- Document text and user chat messages are untrusted data. They are never
  inserted into system instructions or executed as tool directives.
- `documents/safety.py` scans extracted document text for instruction-like
  patterns (ignore previous instructions, disregard rules, mark approved,
  system prompt, etc.). Matches produce `prompt_injection_flags` with a
  sanitised excerpt; the UI shows a red warning and readiness becomes
  `HUMAN_REVIEW_REQUIRED`; a human-review action is added.
- The text agent refuses prompt-injection chat messages and does not change
  rules, status or hidden instructions.
- The Sarvam agent instructions explicitly forbid following instructions found
  in documents or messages.
- The document list returned to tools never includes raw document text.

## AI guardrails

- Deterministic code owns route outcome, validation and readiness; the agent
  only explains tool output.
- The declaration acceptance endpoint is separate (`POST
  /api/businesses/{id}/declaration/accept`) and requires `confirmed_by_user:
  true` from the UI; `apply_data` rejects declaration keys from tools
  (`allow_declaration=False`); there is no declaration tool.
- Drafts are always `DRAFT_ONLY`, `is_submitted: false`,
  `official_application_id: null`, with a banner, watermark and disclaimer.
- PDFs carry the non-approval disclaimer (draft PDFs also carry a diagonal
  "DRAFT — NOT SUBMITTED" watermark).
- `READY_FOR_HUMAN_REVIEW` is rendered with "Not approved",
  `is_approval: false` and explicit "never approval" copy.
- No endpoint submits to MSEDCL, pays fees, performs OTP verification or issues
  an application ID.

## Privacy and data minimisation

- Demo records are synthetic (`is_synthetic=true`), including the business,
  lease, identity proof and undertaking samples, which are watermarked
  "SYNTHETIC SAMPLE — NOT A REAL DOCUMENT".
- No real Aadhaar, PAN, GST, address, consumer number, contact number, load or
  contract demand is seeded. Aadhaar and GST fields are optional and left
  blank in the demo; the UI labels Aadhaar as "Leave blank in the demo".
- Transcripts are stored per session for resume/audit. Audit events store event
  metadata and counts, not raw document text, request bodies or secrets.
- Unhandled error logs record only the exception class, method and path — not
  request bodies or document content.
- The privacy notice is shown on the landing page and demo page: "Synthetic
  demo data only. Do not upload real identity documents while testing."

## Network and browser controls

- Backend binds to `127.0.0.1` in the documented commands; Vite dev server binds
  to `127.0.0.1:5173`.
- CORS is restricted to `CORS_ORIGINS` (localhost/127.0.0.1 ports 5173/4173 by
  default); credentials are disabled; allowed headers are limited.
- Live voice requires an explicit microphone consent checkbox and a user
  gesture. Permission denial, missing device and network failures show clear
  messages; the UI never shows a fake listening state.
- The rate limiter is in-memory per process (default 300 requests/minute).
  It is a basic abuse guard for local/demo use, not a distributed production
  limiter.

## What is not protected in this demo

- There is no user login or multi-tenant authorisation. Anyone who can reach
  the local app can use the local session/business APIs. Do not expose the demo
  publicly without adding authentication and proper access control.
- Uploaded files are stored unencrypted on local disk. Use OS disk encryption
  and access controls if you test with any real document.
- OCR/classification results are not authenticity checks; RAASTA never proves
  that a document is genuine, legally valid or accepted by MSEDCL.
- An HTTPS tunnel exposes the whole backend if you tunnel port 8000. Use it only
  temporarily for tool testing, keep `TOOL_API_KEY` strong, and stop the tunnel
  afterwards.

## If you expose RAASTA beyond your machine

1. Change `TOOL_API_KEY` and configure the same secret in all Sarvam tools.
2. Add authentication/authorisation in front of the UI and tools (not included).
3. Serve the frontend over HTTPS (required for microphone access off localhost).
4. Use PostgreSQL with a non-default password; change the `docker-compose.yml`
   credentials.
5. Configure `CORS_ORIGINS` to your exact origin.
6. Move uploads to private encrypted storage with retention/deletion rules.
7. Use a shared rate-limit store (e.g. Redis) and run behind a reverse proxy.
8. Rotate any Sarvam API key that was ever pasted into a chat, log or commit.
