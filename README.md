# RAASTA — Regulatory Assistance & Smart Trade Access

**Your voice. Your business. Your way through regulation.**

RAASTA is a multilingual, voice-first regulatory navigator for Indian small
businesses. This build handles **one official journey**: the **MSEDCL Electric
Vehicle Charging Station (EVCS) New Connection** application in Maharashtra.
It uses **Sarvam Voice Agents (Samvaad)** as the live voice platform, with a
deterministic rules engine, document extraction, working draft generation,
readiness reporting and a full text-guide fallback that works without any
external credentials.

> RAASTA is an independent preparation assistant. It is **not MSEDCL**, not a
> government portal, not a consultant and not a substitute for a qualified
> electrical professional or lawyer. It never submits applications, takes
> payments, performs OTP verification or grants approvals.
> **READY_FOR_HUMAN_REVIEW is not an approval.**

---

## 1. The problem it solves

A small business setting up a public EV charging station has to understand a
long MSEDCL form, a separate document checklist, a de-licensing statement from
the Ministry of Power, and tariff categories from MERC. The information is
spread across PDFs and web pages, written in English, and easy to misread.
Generic chatbots make it worse by inventing fees, deadlines, load values or
approval promises.

RAASTA separates the work cleanly:

- The **voice agent / language model** talks to the user in their language.
- A **deterministic rules engine** decides the route, missing fields, route
  blockers and readiness status from explicit facts and official sources.
- **Documents** are read with PyMuPDF or OCR, but are never called "verified".
- A human stays in control of the declaration, technical values, review and
  final submission on the official MSEDCL portal.

## 2. The fictional demonstration scenario

**VoltForge ChargePoint Pvt. Ltd.** is a fictional MSME that wants to set up a
public EV charging station on a leased commercial plot in Pune, Maharashtra,
with **four charging points** (CCS DC fast charging + Type-2 AC).

The synthetic demo is seeded with:

- establishing an EV charging station: Yes
- facility type: public; site state: Maharashtra; district: Pune
- occupancy: leased; jurisdiction confirmed: Yes (a synthetic assumption)
- new dedicated connection required: Yes
- four charging points, **per-type split left as `TO_BE_CONFIRMED`**

It deliberately does **not** invent an exact address, consumer number,
requested load, contract demand, email, mobile number, GST, PAN, Aadhaar,
lease terms or application ID. Those stay `TO_BE_CONFIRMED` until a user enters
synthetic values or real values in a real deployment. See
[`data/seed/voltforge_demo_profile.json`](data/seed/voltforge_demo_profile.json).

## 3. Exact regulatory journey and scope

**Route code:** `MSEDCL_EVCS_NEW_CONNECTION`

In scope:

- New dedicated electricity connection for a public/semi-public EV charging
  station in MSEDCL's licensed distribution area in Maharashtra.
- The live MSEDCL EVCS form fields, dropdown options and declaration.
- The four MSEDCL checklist document categories (occupancy/ownership proof,
  identity proof, D-1 test report, undertaking on Rs 200 stamp paper).
- A review-ready draft, a source-linked readiness report and PDF exports.

Out of scope (and flagged for human review or refused):

- GST, company incorporation, subsidy, fire NOC, municipal or other permissions.
- Existing-connection load enhancement / change of contract demand (flagged for
  human review; it is a different MSEDCL process).
- Public/semi-public outside Maharashtra, Mumbai City/Suburban or outside the
  confirmed MSEDCL area (`NOT_THIS_ROUTE`).
- Private or captive charging, unclear occupancy, existing-connection load
  change (`HUMAN_REVIEW_REQUIRED`).
- OTP verification, payments and final submission on the MSEDCL portal.

**De-licensed does not mean "no requirements".** The Ministry of Power 2024
guidelines describe setting up and operating EV charging stations as a
de-licensed activity, subject to those guidelines. The MSEDCL connection
application, technical and safety requirements, D-1 test report and other
permissions remain separate.

## 4. Main features

| Area | What is implemented |
| --- | --- |
| Live voice | Sarvam Web SDK (`@sarvam/voice-agents-sdk/browser` v0.0.42): `ConversationAgent`, `BrowserAudioInterface`, `InteractionType.CALL`, pointed at a **backend signed-URL proxy** (`/api/sarvam/...`) with an empty browser API key. Mute, end, consent, live transcript and state indicators. |
| Text guide fallback | Deterministic multilingual text conversation (English, Hindi, Marathi, Hinglish, Marathi-English) with the same backend tools and rules. Works with **no credentials**. |
| Business profile | All 40 MSEDCL form fields, route facts, chargers table, declaration tab, missing-field navigation and a "Fill synthetic demo values" button for the demo. |
| Route engine | Explicit-fact evaluation: `EVCS_ROUTE_IDENTIFIED`, `ACTION_REQUIRED`, `NOT_THIS_ROUTE`, `HUMAN_REVIEW_REQUIRED`. Never assumes jurisdiction from a city name; never calculates load. |
| Documents | PDF text layer + RapidOCR PNG/JPG extraction, document classification, extracted fields with confidence, user confirmation/corrections, mismatch checks, prompt-injection flags. Four honest states; never auto-verified. |
| Application draft | Watermarked `DRAFT ONLY — NOT SUBMITTED TO MSEDCL` working draft with version, missing fields, validation errors, warnings, technical confirmations, source map, PDF and JSON export. |
| Readiness report | Status, reasons, mandatory fields, collected values, missing information, document extraction results, contradictions, human review actions, applicable sources, PDF export. `READY_FOR_HUMAN_REVIEW` is never approval. |
| Sources | 7-source official register with availability flags and "Needs official confirmation" behavior; source IDs shown next to fields, documents and route statements. |
| Sarvam tools | 10 authenticated `POST /api/tools/*` endpoints for the Sarvam agent, with confirmation and idempotency rules. |
| Demo & tests | Synthetic demo session, 3 (+ optional D-1) synthetic PDFs, 36 backend pytest tests and 6 frontend Vitest tests. |

## 5. Architecture

```text
Browser (React + TypeScript + Vite + Tailwind)
  |-- pages: Landing, Voice workspace, Profile, Route, Documents, Draft, Readiness, Sources, Demo
  |-- AppContext (state) + useSarvamVoice (real Sarvam browser SDK)
  |
  |  /api/sarvam/...  (signed URL proxy, API key added server-side)
  |  /api/...         (JSON, multipart upload, PDF/JSON download)
  v
FastAPI backend (Python)
  |-- api/           sessions, demo, businesses, regulatory, documents, applications, readiness, tools, voice
  |-- regulatory/    field schema, document requirements, source registry, rules engine, validation
  |-- documents/     safe storage, PyMuPDF text layer, RapidOCR, classifier, extractor, injection scan, checklist
  |-- services/      profile, regulatory, draft, readiness, text agent, demo, audit, registry
  |-- reports/       ReportLab PDFs (watermarked draft + readiness report)
  |-- models/        SQLAlchemy entities
  v
Database: SQLite (default, zero setup) or PostgreSQL (docker-compose.yml)
```

Sarvam Voice Agent (Samvaad), once configured in your dashboard, calls the
backend HTTP tools (`/api/tools/*`) with `X-RAASTA-Tool-Key`. The browser never
sees `SARVAM_API_KEY`.

More detail: [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md).

## 6. Technology stack

- **Frontend:** React 19, TypeScript 5.8, Vite 6, Tailwind CSS 3, React Router 7,
  Lucide icons, Fontsource (Fraunces + Manrope), `@sarvam/voice-agents-sdk` 0.0.42.
- **Backend:** Python 3.11+ (tested on 3.14), FastAPI, Uvicorn, SQLAlchemy 2,
  Pydantic v2 + pydantic-settings, httpx, python-multipart.
- **Documents & PDF:** PyMuPDF, RapidOCR (ONNX Runtime), Pillow, optional
  pytesseract fallback, ReportLab.
- **Database:** SQLite fallback; PostgreSQL driver `psycopg[binary]` included.
- **Tests:** pytest, Vitest + Testing Library + jsdom.

## 7. Folder structure

```text
RAASTA/
├── README.md, LICENSE, .gitignore, .env.example, docker-compose.yml
├── frontend/            React + TypeScript + Vite app (src/, public/, config)
├── backend/             FastAPI app (app/), tests/, requirements.txt
├── data/                seed/, regulatory_sources/, fixtures/ (JSON snapshots)
├── docs/                20 project documents + sarvam-agent/ (6 files)
├── scripts/             setup.ps1, start.ps1, test.ps1, package.ps1
└── screenshots/         placeholder for your UI screenshots
```

`node_modules`, `.venv`, caches, local uploads and local databases are excluded
from the deliverable ZIP.

## 8. Prerequisites (Windows 11)

- Windows 11 with PowerShell 5.1 or PowerShell 7.
- **Python 3.11 or newer** (64-bit) with "Add python.exe to PATH" ticked.
  Tested with Python 3.14.
- **Node.js 20 or newer** (includes npm). Tested with Node 24.
- A modern browser (Chrome or Edge recommended) and a microphone for live voice.
- Internet access for the official source links and Sarvam (live voice only).
- Optional: Docker Desktop for PostgreSQL.

No Sarvam account or API key is needed to run the demo and the full text-guide
workflow.

## 9. Installation (PowerShell)

Open **PowerShell** and run:

```powershell
cd C:\path\to\RAASTA
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

The script:

1. creates `backend\.venv`,
2. installs `backend\requirements.txt`,
3. copies `.env.example` to `backend\.env` if missing,
4. runs `npm install` in `frontend`.

<details>
<summary>Manual installation commands (if you prefer not to use the script)</summary>

```powershell
cd C:\path\to\RAASTA

# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item ..\.env.example .env
cd ..

# Frontend
cd frontend
npm install --no-audit --no-fund
cd ..
```

If PowerShell blocks `Activate.ps1`, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current
window, or call `.\.venv\Scripts\python.exe` directly without activating.

</details>

## 10. Environment variables

Copy `.env.example` to `backend\.env`. All variables are optional for the
demo. Variables are read only by the backend; none are compiled into the
frontend.

| Variable | Required for demo? | Purpose |
| --- | --- | --- |
| `SARVAM_API_KEY` | No (needed for live voice) | Sarvam API key. Server-side only. |
| `SARVAM_ORG_ID` | No (needed for live voice) | Organisation ID from the Sarvam dashboard. |
| `SARVAM_WORKSPACE_ID` | No (needed for live voice) | Workspace ID that holds the agent. |
| `SARVAM_APP_ID` | No (needed for live voice) | Voice agent app ID ("Copy agent ID"). |
| `SARVAM_AGENT_VERSION` | No | Optional number of a committed version. Blank = latest committed version. |
| `SARVAM_BASE_URL` | No | Defaults to `https://apps.sarvam.ai/api/app-runtime/`. |
| `TOOL_API_KEY` | No | Shared secret for `/api/tools/*` (`X-RAASTA-Tool-Key`). Change before public exposure. |
| `DATABASE_URL` | No | Blank = SQLite `backend/data/raasta.db`. PostgreSQL example below. |
| `UPLOAD_DIR` | No | Blank = `backend/data/uploads`. |
| `CORS_ORIGINS` | No | Comma-separated allowed browser origins. |
| `MAX_UPLOAD_MB` | No | Upload size limit (default 10 MB). |
| `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE` | No | In-memory rate limit (default on, 300/min). |
| `ENVIRONMENT`, `DEMO_MODE`, `LOG_LEVEL` | No | Basic app settings. |

**Optional PostgreSQL** (Docker Desktop):

```powershell
docker compose up -d
# then in backend\.env:
# DATABASE_URL=postgresql+psycopg://raasta:raasta_demo_password@127.0.0.1:5432/raasta
```

Restart the backend after changing `.env`.

## 11. How to run frontend and backend

### One command (opens two PowerShell windows)

```powershell
cd C:\path\to\RAASTA
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

- App: <http://127.0.0.1:5173>
- Backend health: <http://127.0.0.1:8000/health>
- Swagger API docs: <http://127.0.0.1:8000/docs>

### Or two terminals manually

**Terminal 1 — backend:**

```powershell
cd C:\path\to\RAASTA\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — frontend:**

```powershell
cd C:\path\to\RAASTA\frontend
npm run dev
```

The Vite dev server binds to `127.0.0.1:5173` and proxies `/api`, `/health`,
`/docs` and `/openapi.json` to `http://127.0.0.1:8000`.

Production frontend build (optional):

```powershell
cd frontend
npm run build
npm run preview
```

## 12. How to run in demo mode

1. Open <http://127.0.0.1:5173>.
2. Press **Start with Voice** to open the synthetic VoltForge workspace in the
   workspace. (Live voice needs Sarvam; the workspace, text fallback and full
   workflow still work. **Continue with Text** opens a blank profile instead.)
3. In **Voice workspace**, type in the fallback box (e.g. "Switch to Marathi",
   "I am setting up a public EV charging station in Pune, Maharashtra"). Or
   connect Sarvam and use the voice orb.
4. Open **Business profile** → press **Fill synthetic demo values** → review →
   **Save changes**. Then open the **Declaration** tab, tick the box, enter a
   place and accept it yourself.
5. Open **Document centre** → press **Create synthetic samples** (optionally tick
   **Include D-1 sample**). The samples are auto-extracted. Review each field
   and press **Confirm selected fields**. Try changing the profile pincode and
   re-confirming to see a mismatch.
6. Open **Application draft** → **Generate working draft** → export the
   watermarked PDF or JSON.
7. Open **Readiness report** → **Evaluate readiness**. With everything complete
   and confirmed the status is **READY_FOR_HUMAN_REVIEW** — not approved.
   Export the PDF report.
8. Open **Demo mode** in the sidebar for the 12 required test scenarios. Full
   walkthrough: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).

The DB and uploads persist locally until you delete `backend/data/raasta.db`
and `backend/data/uploads/`. Starting the demo again creates a fresh synthetic
session/profile.

## 13. How to connect Sarvam (live voice)

You need a Sarvam account with access to **Voice Agents (Samvaad)**. The agent
must be created, configured with the RAASTA instructions and the 10 API tools,
**committed**, and its credentials placed in `backend\.env`.

### Step A — Build and commit the agent in the Sarvam dashboard

1. Sign in at <https://indus.sarvam.ai/> and open **Agents** (under **Build**).
2. Create an agent from scratch. Name it e.g. `RAASTA EVCS Navigator`.
3. Paste the **Greeting** and **Instructions** from
   [`docs/sarvam-agent/agent-instructions.md`](docs/sarvam-agent/agent-instructions.md).
4. Configure languages (English, Hindi, Marathi), voice, variables and
   conversation settings as described in
   [`docs/sarvam-agent/agent-configuration.md`](docs/sarvam-agent/agent-configuration.md).
   Add agent variables `business_id`, `session_id`, `raasta_tool_base_url`.
5. Add the **10 API tools** from
   [`docs/sarvam-agent/agent-tools.md`](docs/sarvam-agent/agent-tools.md):
   method `POST`, URL `<public-backend-base>/api/tools/<tool_name>`,
   auth type **api_key** with header name **`X-RAASTA-Tool-Key`** and the secret
   value matching `TOOL_API_KEY` in `backend\.env`. The Sarvam cloud must be
   able to reach the backend, so for local development expose it through an
   HTTPS tunnel or deploy it; `http://127.0.0.1:8000` is not reachable from
   Sarvam's servers.
6. Use **Test** in each tool editor to confirm the response, then test the
   agent in the dashboard test panel.
7. Open the version selector next to the agent name (for example `v4 · Draft`)
   → **Commit agent**. The Web SDK fails to connect if the agent has no
   committed version.
8. From the agent's **···** menu, **Copy agent ID** (`SARVAM_APP_ID`). Copy the
   organisation ID and workspace ID for the agent (see the dashboard URL /
   workspace settings) for `SARVAM_ORG_ID` and `SARVAM_WORKSPACE_ID`.
9. Open **Settings → API Key** → create an API key (`SARVAM_API_KEY`).

Exact click-by-click notes, caveats and troubleshooting:
[`docs/sarvam-agent/dashboard-setup.md`](docs/sarvam-agent/dashboard-setup.md).

### Step B — Put the values in `backend\.env` and restart

```powershell
cd C:\path\to\RAASTA
notepad backend\.env
```

Fill in:

```ini
SARVAM_API_KEY=...
SARVAM_ORG_ID=...
SARVAM_WORKSPACE_ID=...
SARVAM_APP_ID=...
# Optional; leave blank for latest committed version
SARVAM_AGENT_VERSION=
# Change from the demo default before exposing the backend publicly
TOOL_API_KEY=<same value configured in the Sarvam tool secret>
```

Restart the backend, then open <http://127.0.0.1:5173/workspace>. When
configured, the voice stage shows the consent checkbox and microphone orb
instead of the "Live voice needs Sarvam credentials" notice. The browser asks
the backend for a signed URL; the backend adds `X-API-Key` server-side. The
browser never receives `SARVAM_API_KEY`.

Check configuration status:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/config/status | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:8000/api/voice/config | ConvertTo-Json -Depth 5
```

If the agent is missing a committed version, or an ID is wrong, the backend
returns a clear error. Further reading:
[`docs/SARVAM_SETUP_GUIDE.md`](docs/SARVAM_SETUP_GUIDE.md) and
[`docs/sarvam-agent/integration.md`](docs/sarvam-agent/integration.md).

### Sarvam agent setup files

All six files live in [`docs/sarvam-agent/`](docs/sarvam-agent/):

- `agent-instructions.md`
- `agent-configuration.md`
- `agent-tools.md`
- `dashboard-setup.md`
- `test-cases.md`
- `integration.md`

## 14. How to run tests

```powershell
cd C:\path\to\RAASTA
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

Or manually:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q

cd ..\frontend
npm run typecheck
npm test
npm run build
```

Last build results are recorded in [`BUILD_REPORT.md`](BUILD_REPORT.md).
Backend tests cover route rules, the full API flow, document upload/extraction/
validation, prompt injection, unavailable sources, PDF generation, tool
authentication/idempotency, OCR on a PNG and the voice proxy (against a fake
upstream). Frontend tests cover the landing page, session gate, demo boot,
voice-unavailable state, text-fallback turn, readiness wording, language
switching and API error reporting.

## 15. Known limitations (summary)

- **Live Sarvam voice was not exercised against a real Sarvam account** in this
  build because no credentials were available. The SDK call shape, backend
  proxy and tool endpoints are implemented and tested against fakes/unit tests;
  the dashboard agent must be created and committed by you.
- **PostgreSQL was not live-tested** in this build; SQLite is the tested
  default. The SQLAlchemy models, `psycopg` driver and `docker-compose.yml` are
  included.
- RAASTA never submits to MSEDCL, pays fees or completes OTP verification; there
  is no official application ID.
- OCR extraction is assistive and never proves authenticity or legal validity.
- Only PDF, JPG and PNG uploads are accepted; only the MSEDCL EVCS
  new-connection journey is supported.
- Source register content must be re-checked against official pages; when a
  source is marked unavailable/outdated, affected items show "Needs official
  confirmation".
- No database migration tool is wired; tables are created with SQLAlchemy
  `create_all` and reference data is upserted on startup.

Full list: [`docs/KNOWN_LIMITATIONS.md`](docs/KNOWN_LIMITATIONS.md).

## 16. Official sources

| Source | Link |
| --- | --- |
| MSEDCL EVCS new-connection form | <https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS> |
| MSEDCL EVCS required documents checklist (PDF) | <https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf> |
| Ministry of Power EV charging guidelines 2024 (PDF, via BEE EV Yatra) | <https://evyatra.beeindia.gov.in/wp-content/uploads/2024/08/2024%20Guidelines_and_Standards_for_EVCI_dated_17_09_2024.pdf> |
| MERC MSEDCL MYT order (Case 75 of 2025, post-remand tariff schedule) | <https://www.mahadiscom.in/wp-content/uploads/2026/07/Tariff-Order_Case-No.-75-of-2025-dated-25th-March-2026.pdf> |
| MSEDCL Tariff Details index | <https://www.mahadiscom.in/en/consumer/tariff-details> |
| Sarvam Voice Agents docs | <https://docs.sarvam.ai/voice-agents/overview> |
| Sarvam Web SDK docs | <https://docs.sarvam.ai/voice-agents/deploy/sdks/web> |
| Sarvam API tool docs | <https://docs.sarvam.ai/voice-agents/build/tools/https-tool> |

The full register with IDs, dates and status: [`docs/OFFICIAL_SOURCE_REGISTER.md`](docs/OFFICIAL_SOURCE_REGISTER.md).

## 17. Documentation index

Project documents in [`docs/`](docs/):

1. [PROJECT_OVERVIEW](docs/PROJECT_OVERVIEW.md)
2. [PROBLEM_STATEMENT](docs/PROBLEM_STATEMENT.md)
3. [SOLUTION_APPROACH](docs/SOLUTION_APPROACH.md)
4. [SYSTEM_ARCHITECTURE](docs/SYSTEM_ARCHITECTURE.md)
5. [USER_JOURNEY](docs/USER_JOURNEY.md)
6. [REGULATORY_SCOPE](docs/REGULATORY_SCOPE.md)
7. [OFFICIAL_SOURCE_REGISTER](docs/OFFICIAL_SOURCE_REGISTER.md)
8. [MSEDCL_APPLICATION_FIELD_MAPPING](docs/MSEDCL_APPLICATION_FIELD_MAPPING.md)
9. [DOCUMENT_CHECKLIST](docs/DOCUMENT_CHECKLIST.md)
10. [REGULATORY_DECISION_RULES](docs/REGULATORY_DECISION_RULES.md)
11. [SARVAM_AGENT_INSTRUCTIONS](docs/SARVAM_AGENT_INSTRUCTIONS.md)
12. [SARVAM_SETUP_GUIDE](docs/SARVAM_SETUP_GUIDE.md)
13. [SARVAM_TOOL_CONFIGURATION](docs/SARVAM_TOOL_CONFIGURATION.md)
14. [API_DOCUMENTATION](docs/API_DOCUMENTATION.md)
15. [DATABASE_SCHEMA](docs/DATABASE_SCHEMA.md)
16. [SECURITY_AND_PRIVACY](docs/SECURITY_AND_PRIVACY.md)
17. [TEST_PLAN](docs/TEST_PLAN.md)
18. [DEMO_SCRIPT](docs/DEMO_SCRIPT.md)
19. [KNOWN_LIMITATIONS](docs/KNOWN_LIMITATIONS.md)
20. [FUTURE_ROADMAP](docs/FUTURE_ROADMAP.md)

Sarvam agent set: [docs/sarvam-agent/](docs/sarvam-agent/).

## 18. License

MIT License — see [`LICENSE`](LICENSE). The license covers the RAASTA software
and documentation only; it does not grant rights to third-party regulatory
documents, government forms, logos or trademarks.
