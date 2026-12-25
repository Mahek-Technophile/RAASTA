# Sarvam Setup Guide

This guide connects the RAASTA web app and backend to a real Sarvam Voice Agent
(Samvaad). Live voice is optional for the demo; without these settings the app
shows an honest "Live voice needs Sarvam credentials on the backend" notice and
the text-guide workflow remains fully usable.

> **Important:** live voice was **not** exercised against a real Sarvam account
> during this build because no credentials were available. The SDK call shape,
> backend signed-URL proxy and tool endpoints are implemented and covered by
> tests using fakes. Follow the steps below and confirm in your own dashboard.
> Sarvam dashboard labels can change; use the official docs linked at the end.

## What you need

1. A Sarvam account with access to **Voice Agents (Samvaad)**.
2. A backend reachable from Sarvam's cloud for the **agent HTTP tools**. Live
   voice itself works with the backend on localhost because the browser fetches
   a signed URL through it, but Sarvam's servers must be able to call
   `/api/tools/*`. For local development expose the backend with an HTTPS tunnel
   (for example `cloudflared` or `ngrok`) or deploy it; do not use
   `http://127.0.0.1:8000` in the tool URLs.
3. Five values for `backend/.env`:
   - `SARVAM_API_KEY`
   - `SARVAM_ORG_ID`
   - `SARVAM_WORKSPACE_ID`
   - `SARVAM_APP_ID`
   - `TOOL_API_KEY` (the shared secret set in both backend and tool config)

## Architecture reminder

```text
Browser SDK --GET /api/sarvam/orgs/{org}/workspaces/{ws}/apps/{app}/url--> RAASTA backend
RAASTA backend --GET https://apps.sarvam.ai/api/app-runtime/... (X-API-Key)--> Sarvam
Browser <--signed WebSocket URL-- RAASTA backend proxy response
Sarvam agent --POST https://<public-backend>/api/tools/<tool> (X-RAASTA-Tool-Key)--> RAASTA backend
```

- The browser uses `apiKey: ""`, `baseUrl: "/api/sarvam/"`.
- The backend only signs the configured org/workspace/app IDs; it is not an
  open proxy.
- `SARVAM_API_KEY` never reaches the browser.

## Step 1 — Start RAASTA locally and expose the tools endpoint if needed

```powershell
cd C:\path\to\RAASTA
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Verify:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

If you are using a tunnel, start it (example with cloudflared):

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Use the resulting `https://...` base URL when configuring tools in Step 3.
Remember that the tunnel only forwards `/api/tools/*`; it exposes the whole
backend, so change `TOOL_API_KEY` from the default before sharing the URL.

## Step 2 — Create and configure the agent in the Sarvam dashboard

Open <https://indus.sarvam.ai/> and go to **Agents** (under **Build**).

1. Click **Create from Scratch** (or use Genie only as a drafting aid, then
   verify every instruction manually).
2. Name it `RAASTA EVCS Navigator` and open the Canvas.
3. **Greeting:** use the greeting from
   [`docs/sarvam-agent/agent-instructions.md`](sarvam-agent/agent-instructions.md).
4. **Instructions:** paste the full system instructions from the same file.
5. **Languages / Settings:** configure English, Hindi and Marathi as allowed
   languages and the voice and conversation settings from
   [`agent-configuration.md`](sarvam-agent/agent-configuration.md).
6. **Variables:** add input variables `business_id`, `session_id` and
   `raasta_tool_base_url` (string), as seeded by `useSarvamVoice.ts`. They are
   passed to tools in request bodies.
7. **Tools:** add the 10 API tools (Step 3).

Detailed notes, including versioning and tips: [`sarvam-agent/dashboard-setup.md`](sarvam-agent/dashboard-setup.md).

## Step 3 — Add the 10 API tools

For each tool in [`sarvam-agent/agent-tools.md`](sarvam-agent/agent-tools.md):

1. On the Canvas, open **Tools** → add an **API tool** (real integration).
2. **Name:** the snake_case tool name exactly, e.g. `get_business_profile`.
3. **Description:** copy the purpose text from `agent-tools.md`; the agent uses
   the description to decide when to call it.
4. **Method and URL:** `POST` to `https://<your-public-backend>/api/tools/<name>`
   (for local-only testing, tools cannot reach localhost from Sarvam's cloud).
5. **Auth:** choose **api_key**. Header name: `X-RAASTA-Tool-Key`. When asked
   for the secret value (secure masked input / workspace secret), enter the same
   value as `TOOL_API_KEY` in `backend/.env`. Never paste the secret into the
   agent instructions or repository.
6. **Body:** JSON. At minimum pass `business_id` and `session_id` from the
   agent variables, e.g.

   ```json
   {
     "business_id": "{{business_id}}",
     "session_id": "{{session_id}}"
   }
   ```

   Add the tool-specific fields shown in `agent-tools.md` (for
   `save_business_answer`: `answers` and `confirmed`; for
   `evaluate_evcs_route`: optional `facts`; for `get_missing_information`:
   optional `limit`; for `get_regulatory_source`: `source_id` or `topic`; for
   write-like tools: optional `idempotency_key`).

   Use the editor's variable picker (`@`) to insert agent variables and call
   context (e.g. **Interaction ID** → `interaction_id`) so the syntax matches
   the current Sarvam editor. The double-brace syntax above is the documented
   variable substitution style; if your editor produces a different token when
   you pick a variable, keep the editor's token.
7. **Response template / usage:** tell the agent to read the returned JSON
   fields (for example `{{next_question.question}}` or the `data` object) and
   not invent values. On `save_business_answer`, set `confirmed: true` only
   after reading back and getting the user's agreement.
8. **Max wait / failure message:** keep timeout tight (5–10 s). Failure line:
   "I could not reach the RAASTA backend just now. Please try again, or use the
   text guide on screen."
9. Press **Test** in the tool editor. Without a real `business_id` the backend
   returns a 404/422 JSON error — that proves connectivity/auth. A 401 means the
   `X-RAASTA-Tool-Key` value does not match `TOOL_API_KEY`.

Checklist of tool names:

`get_business_profile`, `evaluate_evcs_route`,
`get_application_requirements`, `save_business_answer`,
`get_missing_information`, `get_document_checklist`,
`validate_application_data`, `generate_application_draft`,
`generate_readiness_report`, `get_regulatory_source`.

## Step 4 — Commit the agent (required)

On the Canvas, open the version selector next to the agent name (for example
`v4 · Draft`) → **Commit agent**. Optionally test in the dashboard test panel
first. The Web SDK uses the latest committed version when `version` is omitted,
and the connection fails if the agent has no committed version. If you want to
pin a version, put its number in `SARVAM_AGENT_VERSION`.

## Step 5 — Copy identifiers and API key

1. Agent menu (**···** in the top bar) → **Copy agent ID** →
   `SARVAM_APP_ID`.
2. Organisation ID and workspace ID: copy from the dashboard/workspace settings
   for the agent (the IDs used in the SDK config) →
   `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`.
3. **Settings → API Key** → create or view the workspace key →
   `SARVAM_API_KEY`.
4. Set `TOOL_API_KEY` in `backend/.env` to a long random value and use the same
   value in every tool's `api_key` secret.

```powershell
cd C:\path\to\RAASTA
notepad backend\.env
```

```ini
SARVAM_API_KEY=...
SARVAM_ORG_ID=...
SARVAM_WORKSPACE_ID=...
SARVAM_APP_ID=...
SARVAM_AGENT_VERSION=
SARVAM_BASE_URL=https://apps.sarvam.ai/api/app-runtime/
TOOL_API_KEY=replace-with-a-long-random-secret
```

If you change `TOOL_API_KEY`, update the secret value in all 10 Sarvam tools.

## Step 6 — Restart backend and test

```powershell
# stop and restart the backend window (Ctrl+C), or rerun scripts\start.ps1
Invoke-RestMethod http://127.0.0.1:8000/api/config/status | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:8000/api/voice/config | ConvertTo-Json -Depth 5
```

Expected when configured:

- `config.sarvam.configured = true`, `missing_variables = []`,
  `proxy_ready = true`;
- `/api/voice/config` returns `available: true` with `proxy_base`,
  `org_id`, `workspace_id`, `app_id`, `agent_version`, `api_key_exposed: false`.

Then open <http://127.0.0.1:5173/workspace>, tick the microphone consent box
and click the orb. The browser asks `/api/sarvam/.../url`, which forwards with
`X-API-Key`. Speak a test question and confirm that:
- the state indicator moves connecting → listening → speaking;
- the live transcript shows both sides;
- tool calls update the profile/checklist after bot turns;
- mute and end controls work;
- the transcript is persisted after the call.

## Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| Voice stage still shows "Live voice needs Sarvam credentials" | Backend `.env` missing values or backend not restarted. Check `/api/config/status`. |
| `/api/sarvam/.../url` returns 503 | Sarvam not configured on backend. |
| Returns 404 "Configured Sarvam agent not found" | Org/workspace/app IDs in `.env` do not match the request. |
| Returns 401/403 "Sarvam rejected the server credentials" | Wrong `SARVAM_API_KEY` or key revoked. Create/rotate under Settings → API Key. |
| Returns 404/502 "agent has no committed version" / "did not return a signed URL" | Commit the agent (Step 4); check IDs; optionally set `SARVAM_AGENT_VERSION`. |
| Returns 429 | Sarvam rate limit; wait and retry. |
| Voice connects but tools fail | Tool URLs point at localhost (unreachable from Sarvam) or `X-RAASTA-Tool-Key` secret does not match `TOOL_API_KEY`, or public URL is not HTTPS. |
| Tool returns 404 with `business_id` | Agent variable `business_id` was not seeded/substituted; check the variable setup in the dashboard and the body mapping. |
| Browser asks for microphone but nothing happens | Use Chrome/Edge, allow microphone permission, ensure you clicked from a user gesture and ticked consent. On non-localhost production, serve over HTTPS. |
| Audio does not play in Firefox | Call start from a click gesture; Chrome/Edge are recommended. |

## Official Sarvam documentation

- Voice Agents overview: <https://docs.sarvam.ai/voice-agents/overview>
- Web SDK: <https://docs.sarvam.ai/voice-agents/deploy/sdks/web>
- API tool: <https://docs.sarvam.ai/voice-agents/build/tools/https-tool>
- Agent versioning: <https://docs.sarvam.ai/voice-agents/build/agent/versioning>
- API keys: <https://docs.sarvam.ai/voice-agents/settings/api-key>
- Variables: <https://docs.sarvam.ai/voice-agents/build/variables-personalization>
