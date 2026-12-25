# BUILD_REPORT.md

## Project

RAASTA — Regulatory Assistance & Smart Trade Access. Multilingual, voice-first
preparation assistant for the **MSEDCL Electric Vehicle Charging Station New
Connection** journey. Built for the AI for Every Business track.

- Project folder: `RAASTA/`
- ZIP archive: `RAASTA_COMPLETE_PROJECT.zip` (next to this file)
- GitHub: https://github.com/Mahek-Technophile/RAASTA (branch `main`)

## What is implemented

- **Backend (FastAPI, Python 3.14 venv):** 44 routes, deterministic rules
  engine, 40-field MSEDCL schema, 4-document checklist, 7 official sources,
  OCR pipeline (PyMuPDF + RapidOCR, optional pytesseract), PDF generation
  (ReportLab), SQLite default with optional PostgreSQL, tool-key-protected
  `/api/tools/*` (10 tools), Sarvam signed-URL proxy, audit events.
- **Frontend (React + TypeScript + Vite + Tailwind):** landing page, voice
  workspace, profile, route, documents, draft, readiness, sources, demo pages;
  text fallback; voice UI with consent and honest offline state.
- **Voice:** real `@sarvam/voice-agents-sdk/browser` usage (v0.0.42) with
  `ConversationAgent`, `BrowserAudioInterface`, `InteractionType.CALL`,
  16 kHz, mute/end/transcript persistence. Backend proxy adds `X-API-Key`.
- **Documents:** PDF/JPG/PNG only, magic-byte checks, safe storage, extraction,
  classification, field confirmation, mismatch detection, prompt-injection scan.
- **Drafts/readiness:** watermarked draft PDFs, JSON export, readiness report
  PDF, non-approval disclaimer, `READY_FOR_HUMAN_REVIEW` is never approval.
- **Demo:** synthetic VoltForge ChargePoint Pvt. Ltd. profile, synthetic
  sample documents, 12 demo scenarios.
- **Docs:** 20 files in `RAASTA/docs/` and 6 in `RAASTA/docs/sarvam-agent/`.
- **Scripts:** `setup.ps1`, `start.ps1`, `test.ps1`, `package.ps1`.
- **Docker:** `docker-compose.yml` for PostgreSQL only.

## Commands run and results

- Backend tests: `RAASTA/backend/.venv/Scripts/python.exe -m pytest -q`
  -> **36 passed, 1 warning** (deprecation only), ~6.4 s.
- Frontend typecheck: `npm run typecheck` -> **exit 0**.
- Frontend tests: `npm test` -> **6 passed**.
- Frontend build: `npm run build` -> **exit 0**, built in ~2.7 s
  (`dist/assets/index-DMNhvZqx.js` 595.62 kB / gzip 161.60 kB; chunk-size
  warning only).
- Live smoke: backend started on `127.0.0.1:8000`, frontend on
  `127.0.0.1:5173`; `/health` and `/api/config/status` returned OK; landing
  page and demo workspace loaded in the browser; no console errors.

## Unverified integrations

1. **Live Sarvam voice** — not exercised; no Sarvam account credentials or
   committed dashboard agent were available. SDK usage, proxy shape and tools
   are implemented and tested with fakes.
2. **PostgreSQL** — not run live; SQLite is the tested default. Driver and
   `docker-compose.yml` are included.
3. **Real Sarvam dashboard tool calls** — require a public HTTPS URL for
   `/api/tools/*`; local tool tests pass.
4. **PDF visual layout** — generated and non-empty; not reviewed page by page.
5. **Screenshots** — folder contains guidance only; no images were captured.

## Environment variables

`RAASTA/.env.example` (copy to `backend/.env`):

- `DATABASE_URL` (blank -> SQLite)
- `CORS_ORIGINS`
- `MAX_UPLOAD_MB` (default 10)
- `UPLOAD_DIR`
- `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE`
- `TOOL_API_KEY` (default local demo value; change before public use)
- `SARVAM_API_KEY`, `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`,
  `SARVAM_APP_ID`, `SARVAM_AGENT_VERSION`, `SARVAM_BASE_URL`
- `SEED_DEMO_ON_STARTUP`

Frontend optional: `VITE_API_BASE` (leave blank for same-origin proxy).

## Exact PowerShell commands

```powershell
cd C:\path\to\RAASTA
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1
```

Manual:

```powershell
cd C:\path\to\RAASTA\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

cd C:\path\to\RAASTA\frontend
npm run dev
```

## Sarvam dashboard steps (summary)

1. Open https://indus.sarvam.ai/ -> Agents (Build). Create from Scratch.
2. Name `RAASTA EVCS Navigator`. Paste greeting and instructions from
   `docs/sarvam-agent/agent-instructions.md`.
3. Allow English, Hindi, Marathi. Configure voice and conversation settings.
4. Add input variables `business_id`, `session_id`, `raasta_tool_base_url`.
5. Add all 10 API tools (POST, `https://<public-backend>/api/tools/<name>`,
   auth type `api_key`, header `X-RAASTA-Tool-Key`, secret = `TOOL_API_KEY`).
6. Test tools in the editor. Commit the agent (version selector -> Commit agent).
7. Copy agent ID -> `SARVAM_APP_ID`; org/workspace IDs -> `SARVAM_ORG_ID`,
   `SARVAM_WORKSPACE_ID`; Settings -> API Key -> `SARVAM_API_KEY`.
8. Set `TOOL_API_KEY` in `backend/.env` and restart backend.

Full steps: `docs/SARVAM_SETUP_GUIDE.md` and `docs/sarvam-agent/dashboard-setup.md`.

## Demo-mode capabilities

- Synthetic VoltForge profile, sample document generation and auto-extraction.
- Text-guide workflow in 5 language modes.
- Route evaluation, profile save, declaration acceptance (human only), draft
  generation and PDF export, readiness report and PDF export.
- Document upload/extract/confirm, mismatch and prompt-injection flags.
- Source register with "Needs official confirmation" state.

## Credential-only features

- Live Sarvam voice session, real transcription and agent tool calls.
- Real signed WebSocket URL from Sarvam.

## Failures

- None in automated tests. Live voice and PostgreSQL were not run (no
  credentials / server in this environment).