# Known Limitations

## Unverified external integrations

1. **Live Sarvam voice was not exercised against a real Sarvam account.**
   No `SARVAM_API_KEY`, `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`, `SARVAM_APP_ID`
   or committed dashboard agent were available in the build environment.
   What *is* implemented and tested:
   - real SDK v0.0.42 usage (`ConversationAgent`, `BrowserAudioInterface`,
     `InteractionType.CALL`, 16 kHz, callbacks, mute/unmute/stop);
   - the backend signed-URL proxy with the documented request path, query
     parameters, server-side `X-API-Key`, configured-ID restriction and error
     mapping, tested against a fake upstream;
   - the 10 tool endpoints tested end-to-end in the backend test suite.
   What is **not** verified: a real signed URL, real audio, real transcription,
   real agent tool calls from Sarvam's cloud. You must create and commit the
   agent in the Sarvam dashboard, set `TOOL_API_KEY`, and expose `/api/tools/*`
   at a public HTTPS URL for Sarvam to call.
2. **Sarvam dashboard UI labels can change.** The setup steps are based on the
   official docs at the time of the build (Voice Agents / Agents / Canvas /
   Commit agent / Settings → API Key / API tool with `api_key` auth). If a label
   differs, follow the linked official docs.
3. **PostgreSQL was not live-tested.** SQLite is the tested default. The models,
   `psycopg[binary]` dependency and `docker-compose.yml` are included; run it
   once in your environment before relying on it. There is no Alembic migration
   history — tables are created with `create_all`.
4. **Tesseract binary is not installed** in the build environment.
   `pytesseract` is an optional fallback; RapidOCR (ONNX) handles images and is
   tested with a PNG upload. OCR accuracy on poor-quality scans is not
   guaranteed.
5. **Official source content can change.** The MSEDCL form, checklist, MoP
   guidelines and MERC tariff order were snapshotted with a last-verified date
   of 2026-12-24. Always confirm the live pages before submission. When a source
   is marked unavailable/outdated, RAASTA shows "Needs official confirmation";
   it does not automatically scrape or detect official page changes.

## Functional boundaries by design

6. **One journey only.** MSEDCL EVCS new connection. GST, incorporation,
   subsidy, fire NOC, municipal permissions, other states/licensees and
   existing-connection load changes are out of scope and are refused or flagged
   for human review.
7. **No submission, payment, OTP or official application ID.** The draft is
   always `DRAFT ONLY — NOT SUBMITTED TO MSEDCL`; the readiness status is never
   approval. Official application ID is always null.
8. **No load calculation or tariff recommendation.** Requested load and
   contract demand must be entered and confirmed by a qualified electrical
   professional. Tariff category/supply type are never selected for the user.
9. **D-1 timing** follows the checklist wording "before release of the
   connection" and is tracked separately. Confirm current timing with MSEDCL;
   RAASTA records it from the official source.
10. **Semi-public facility** produces an option-confirmation warning because the
    form's Ownership Details dropdown lists Public/Private Charging Station;
    the user is asked to confirm which official option applies.
11. **Documents are never verified.** Extraction, classification, field
    confirmation and matching are assistive. `is_verified` is always false.
    No signature, forgery or legal-validity check exists.
12. **Upload types:** PDF, JPG and PNG only (max 10 MB default). No DOCX, WEBP,
    TXT or scanned TIFF. Prompt-injection manual testing needs a PDF or image.
13. **No account system / multi-tenancy.** Sessions are local browser IDs stored
    in localStorage; there is no login, role control or per-user isolation.
    Do not expose the backend publicly without authentication.
14. **Rate limiting is in-memory per process.** Not suitable for multi-worker
    production; restart resets counters.
15. **SQLite concurrency** is suitable for a single local demo process, not a
    multi-user deployment.
16. **Source map to reference rules:** changing `fields.py`,
    `checklist.py` or `sources.py` does not automatically rewrite the JSON
    snapshots in `data/`; regenerate them if you need consistency for review.
17. **`SEED_DEMO_ON_STARTUP` is not used**; demo workspaces are created on
    demand by `POST /api/demo/session` (the seeded reference data is always
    initialised).

## Frontend / UX limitations

18. **Translation coverage.** The text-guide replies, language switch, welcome
    and refusal templates exist in five modes; the full page chrome (labels,
    help text, PDFs) is in English, with language-specific reply content. The
    Sarvam voice agent handles spoken languages as configured in its dashboard.
19. **Live voice state labels** depend on SDK callbacks; exact latency and voice
    quality depend on network and Sarvam agent settings.
20. **Browser support:** Chrome/Edge recommended. Firefox may require a user
    gesture for audio; Safari/iOS were not tested. Production microphone access
    requires HTTPS.
21. **Screenshots folder** contains guidance only; UI screenshots were not
    captured automatically in this build.
22. **No end-to-end browser automation** (Playwright/Cypress) is included;
    frontend coverage is component/flow tests plus manual smoke.
23. **PDF visual layout** was generated and checked for non-empty output but not
    reviewed page-by-page visually; complex long values may wrap.

## Operational limitations

24. **Local uploads on disk** are unencrypted and have no retention policy.
    Use synthetic documents only in the demo; real document handling needs
    encryption, access control, retention and deletion rules.
25. **Tunnels expose the whole backend.** Use a tunnel only temporarily and with
    a strong `TOOL_API_KEY`.
26. **No background jobs/queues.** OCR and PDF generation run synchronously in
    the request; large files may be slow.
27. **No admin UI** for editing the source register. Runtime availability tests
    use a small SQL/Python command documented in `OFFICIAL_SOURCE_REGISTER.md`.

## Honest claims

RAASTA is a preparation and navigation assistant. It is not a government
portal, not a law firm, not an electrical consultant and not a compliance
certificate. Any statement about legal requirements should be checked against
the official sources listed in this repository.
