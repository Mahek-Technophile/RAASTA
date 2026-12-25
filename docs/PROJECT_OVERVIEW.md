# Project Overview

**RAASTA — Regulatory Assistance & Smart Trade Access** is a multilingual,
voice-first regulatory navigator for Indian small businesses. This repository
implements one complete, honest journey: the **MSEDCL Electric Vehicle Charging
Station (EVCS) New Connection** application in Maharashtra.

- **Voice platform:** Sarvam Voice Agents (Samvaad) through
  `@sarvam/voice-agents-sdk/browser` 0.0.42, with a backend signed-URL proxy.
- **Deterministic core:** a Python rules engine owns the route, missing facts,
  validation and readiness. The language model explains; it does not decide.
- **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS with an editorial
  landing page, a sidebar workspace, a custom voice orb and a five-language
  selector.
- **Backend:** FastAPI + SQLAlchemy + Pydantic, SQLite by default with
  PostgreSQL supported through `docker-compose.yml`.
- **Documents:** PyMuPDF text layer, RapidOCR (ONNX) for images, safe upload
  storage, extracted-field confirmation, mismatch checks, prompt-injection
  screening.
- **Outputs:** watermarked working draft (PDF/JSON) and source-linked readiness
  report (PDF), both explicitly "not submitted" and "not an approval".

## What is delivered

| Deliverable | Location |
| --- | --- |
| Complete source code | `RAASTA/frontend`, `RAASTA/backend` |
| Seed / source / fixture snapshots | `RAASTA/data` |
| 20 project documents + 6 Sarvam agent files | `RAASTA/docs` |
| Windows PowerShell scripts | `RAASTA/scripts` (setup, start, test, package) |
| Automated tests | `RAASTA/backend/tests`, `RAASTA/frontend/src/test` |
| Environment template | `RAASTA/.env.example` |
| Optional PostgreSQL service | `RAASTA/docker-compose.yml` |
| Build report | `RAASTA/BUILD_REPORT.md` |
| Project archive | `RAASTA_COMPLETE_PROJECT.zip` (next to `RAASTA/`) |

## Fictional demonstration business

**VoltForge ChargePoint Pvt. Ltd.** is a fictional public EV charging station
operator (MSME) planning a public EV charging station on a leased commercial
plot in Pune, Maharashtra, with four charging points combining CCS DC fast
charging and Type-2 AC charging. It is clearly labelled synthetic in the UI,
the database (`is_synthetic=true`) and every generated sample document.

No real address, consumer number, requested load, contract demand, GST, PAN,
Aadhaar, email, mobile number, lease or application ID is invented. Unknown
values remain `NULL` in the database and display as `TO_BE_CONFIRMED`.

## Honest boundaries

1. **Not a government portal.** RAASTA never claims to be MSEDCL, MERC, the
   Ministry of Power or a government officer.
2. **Not an approval.** `READY_FOR_HUMAN_REVIEW` means the pack is complete
   enough for a person to review. It never means approved, eligible or accepted.
3. **No submission.** RAASTA does not submit, take payments, complete OTP
   verification or issue an application ID. Those stay on the official MSEDCL
   portal.
4. **No invented regulation.** Fees, deadlines, tariff values, load limits,
   document rules and timelines are never fabricated. Unavailable or outdated
   sources produce `Needs official confirmation`.
5. **De-licensed does not mean no requirements.** The Ministry of Power 2024
   de-licensing statement is shown with its caveat and separate steps.
6. **Documents are never auto-verified.** Extraction is assistive; confirmed
   fields still produce `MATCHED_NEEDS_HUMAN_REVIEW`.

## Working demo without credentials

The full workflow runs with no external accounts: open the synthetic demo,
talk or type, fill the profile with synthetic values, auto-extract sample
documents, confirm fields, accept the declaration yourself, generate the draft,
export PDFs and evaluate readiness. Live voice activates only when all four
Sarvam identifiers and the API key are configured on the backend.

See `README.md` for setup, `docs/DEMO_SCRIPT.md` for the walkthrough and
`BUILD_REPORT.md` for the exact checks that were run.
