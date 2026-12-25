# Dashboard Setup — Create, Configure and Commit the RAASTA Agent

Step-by-step instructions for the Sarvam Voice Agents (Samvaad) dashboard.
Dashboard labels and layout can change; the official docs at the end are the
source of truth. Live voice was **not** exercised against a real Sarvam account
during this build. No agent is live or configured until you complete these
steps and set the credentials in `backend/.env`.

## Before you start

- A Sarvam account with access to **Voice Agents**.
- RAASTA backend running on `http://127.0.0.1:8000` (for local tool tests).
- For the Sarvam agent to call your tools, the backend must be reachable from
  Sarvam's cloud over HTTPS. For local development, start an HTTPS tunnel to
  port 8000 and note its base URL, for example:

  ```powershell
  cloudflared tunnel --url http://127.0.0.1:8000
  # or: ngrok http 8000
  ```

  Sarvam's cloud cannot call `http://127.0.0.1:8000`. Also note Sarvam's
  documented network-access IPs (`4.213.167.70`, `35.154.84.150`) if you put
  the backend behind a firewall allowlist.
- A strong random value for `TOOL_API_KEY` (change it from the local demo
  default before using a tunnel).

## Step 1 — Open the Agents page

1. Sign in at <https://indus.sarvam.ai/>.
2. Open **Agents** (under **Build**). The direct page used in the docs is
   <https://indus.sarvam.ai/samvaad/build/my-agents>.
3. Click **Create from Scratch** (or use Genie as a drafting helper, then verify
   every instruction and tool yourself).
4. You land on the **Canvas** — left tabs typically include **Instruction**,
   **Variables**, **Tools**, **Settings**, **Tests**; the top bar has the agent
   name, version selector and the **···** menu.

## Step 2 — Name the agent and paste the greeting and instructions

1. Rename the agent to `RAASTA EVCS Navigator`.
2. Open the greeting / first-message setting and paste the English greeting from
   [`agent-instructions.md`](agent-instructions.md) (the agent can greet in
   Hindi/Marathi based on the starting language if your greeting supports that).
3. Open the **Instruction** editor and paste the full system instructions block
   from [`agent-instructions.md`](agent-instructions.md).
4. Keep it as a single-state conversational agent with the conversation-order
   rules; no complex state machine is required. The deterministic rules live in
   the backend tools.

## Step 3 — Configure languages, voice and variables

1. **Languages:** allow **English**, **Hindi** and **Marathi**. These match
   `initial_language_name` sent by the RAASTA browser for the five language
   modes (`hinglish` starts Hindi, `marathi-english` starts Marathi).
2. **Voice/speaker:** choose a clear, natural voice supporting all three
   languages in your account. Test each language in the dashboard test panel.
   Avoid a bureaucratic tone; the agent must identify itself as an AI assistant.
3. **Conversation settings:** enable interruptions/barge-in; allow natural
   code-mixed speech; pick a sensible max call length; configure polite silence
   handling. Keep replies short via the instructions.
4. **Variables:** open the **Variables** tab and add input variables:
   - `business_id` (string)
   - `session_id` (string)
   - `raasta_tool_base_url` (string, default `/api/tools`)

   These are seeded by the browser when a voice session starts. The agent must
   pass `business_id` and `session_id` in tool bodies. Optionally map
   call-context **Interaction ID** to the tool field `interaction_id`.

## Step 4 — Add the 10 API tools

Open **Tools** on the Canvas. For every tool in [`agent-tools.md`](agent-tools.md):

1. Add a new **API tool** (real integration, not a mock/canned response), and
   set **When should this tool run?** to **During conversation** (`run`).
2. **Name:** exact snake_case name, e.g. `get_business_profile`.
3. **Description:** copy the purpose from `agent-tools.md`; the agent uses the
   name and description to choose the tool.
4. **Method:** `POST`.
5. **URL:** `https://<public-backend-base>/api/tools/<tool_name>`
   (for example `https://raasta-demo.example.com/api/tools/get_business_profile`).
   Remember: do not use localhost.
6. **Auth:** select **api_key**.
   - Header name: `X-RAASTA-Tool-Key`
   - Credential/secret value: the exact value of `TOOL_API_KEY` in
     `backend/.env`. Sarvam stores authenticated credentials as workspace
     secrets through a secure masked input; do not type the secret into the
     instructions, tool description or a public repository.
7. **Body:** JSON. Use the editor's variable picker (`@`) to insert
   `business_id` and `session_id` (the editor may render them as
   `{{business_id}}` or its own token — keep the editor's token). Minimal body:

   ```json
   {
     "business_id": "{{business_id}}",
     "session_id": "{{session_id}}"
   }
   ```

   Add per-tool fields:
   - `evaluate_evcs_route`: optional `facts` object
   - `save_business_answer`: `answers` object (required, non-empty), `confirmed`
     (boolean, must be true), optional `idempotency_key`
   - `get_missing_information`: optional `limit` (1–15)
   - `get_regulatory_source`: `source_id` or `topic`
   - `generate_application_draft`, `generate_readiness_report`,
     `save_business_answer`: optional `idempotency_key`
   - any tool: optional `interaction_id` from Interaction ID call context
8. **Response handling:** write a response template or rely on the JSON
   returned under `data`; instruct the agent to read fields such as
   `route.outcome`, `next_question.question`, `summary.readiness_status` and
   never invent values. Example template for `get_business_profile`:
   `Route: {{route.outcome}}. Next missing: {{next_question}}` (pick actual
   fields with `@` in the editor).
9. **Advanced:** max wait 5–10 seconds. Failure line: "I could not reach the
   RAASTA backend just now. Please try again, or use the text guide on screen."
10. Press **Test** in the tool editor:
    - A connected, authenticated call with a bad/missing `business_id` returns a
      JSON 404/422 from RAASTA — this proves the URL and auth header work.
    - 401 means the `X-RAASTA-Tool-Key` secret does not match `TOOL_API_KEY`.
    - A network error usually means the URL is not reachable from Sarvam
      (localhost, no HTTPS, firewall, or tunnel down).

Tools list (enable all ten):

1. `get_business_profile`
2. `evaluate_evcs_route`
3. `get_application_requirements`
4. `save_business_answer`
5. `get_missing_information`
6. `get_document_checklist`
7. `validate_application_data`
8. `generate_application_draft`
9. `generate_readiness_report`
10. `get_regulatory_source`

Do not add a tool to accept the declaration or submit/approve anything.

## Step 5 — Test the agent in the dashboard

Use the **Tests** tab / test-agent panel and the conversations in
[`test-cases.md`](test-cases.md). At minimum verify:

- It identifies itself as an AI assistant, not MSEDCL.
- Greeting and replies work in English, Hindi, Marathi and mixed speech.
- It asks one question at a time and reads back names/numbers.
- It calls `get_business_profile` and `save_business_answer` and only saves
  after confirming.
- It refuses "mark my application approved" and does not invent an application
  number.
- It says it cannot accept the declaration and points to the screen.
- It does not calculate load from charger count.
- It calls `get_regulatory_source` for questions about de-licensed/tariff and
  says "Needs official confirmation" when a source is unavailable.
- Tool calls succeed with a real `business_id` (start a demo session in RAASTA
  and copy the `business_id` from the API response or browser network tab).

If tools fail, check the tunnel URL, `TOOL_API_KEY`, and that the body contains
a real `business_id`.

## Step 6 — Commit the agent (required)

On the Canvas top bar, open the version selector next to the agent name (for
example `v4 · Draft`) and choose **Commit agent**. Every version is listed as
Draft or Committed. Drafts are not live; the Web SDK connects to a committed
version (latest committed if `version` is omitted) and fails if the agent has
no committed version. Optionally deploy/test from the committed version.

Record the committed version number if you want to pin
`SARVAM_AGENT_VERSION`.

## Step 7 — Copy the identifiers and API key

1. **Agent ID:** top bar **···** menu → **Copy agent ID** → `SARVAM_APP_ID`.
2. **Organisation ID and Workspace ID:** find them in the workspace/agent
   context (dashboard URL or workspace settings; the IDs used by the SDK) →
   `SARVAM_ORG_ID`, `SARVAM_WORKSPACE_ID`.
3. **API key:** **Settings → API Key** → create a key (or rotate) →
   `SARVAM_API_KEY`. Never embed it in the browser, frontend code or public
   repository. Revoke unused keys.

## Step 8 — Put values in `backend/.env` and restart RAASTA

```powershell
cd C:\path\to\RAASTA
notepad backend\.env
```

```ini
SARVAM_API_KEY=your_sarvam_workspace_api_key
SARVAM_ORG_ID=your_org_id
SARVAM_WORKSPACE_ID=your_workspace_id
SARVAM_APP_ID=your_agent_id
SARVAM_AGENT_VERSION=
SARVAM_BASE_URL=https://apps.sarvam.ai/api/app-runtime/
TOOL_API_KEY=same-long-random-secret-used-in-all-10-sarvam-tools
```

Restart the backend window (Ctrl+C, then rerun `scripts\start.ps1` or the
uvicorn command). Confirm:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/config/status | ConvertTo-Json -Depth 5
Invoke-RestMethod http://127.0.0.1:8000/api/voice/config | ConvertTo-Json -Depth 5
```

Expect `sarvam.configured: true`, `proxy_ready: true`,
`missing_variables: []`, and `/api/voice/config` returning `available: true`
with `api_key_exposed: false`.

## Step 9 — Try a live session in RAASTA

1. Open <http://127.0.0.1:5173/workspace> in Chrome or Edge.
2. The voice stage should now show the microphone consent checkbox and active
   orb instead of the missing-credentials notice.
3. Tick consent and click the orb; allow microphone access.
4. Confirm states: connecting → listening → speaking; live transcript; mute and
   end controls; transcript persists after ending.
5. Watch the backend log and `/api/businesses/{id}` to confirm tool calls update
   the synthetic VoltForge profile. Stop the tunnel when finished.

## Troubleshooting quick table

| Where | Error | Meaning / fix |
| --- | --- | --- |
| RAASTA voice stage | "Live voice needs Sarvam credentials" | Missing env vars or backend not restarted. |
| `/api/sarvam/.../url` | 503 | Backend Sarvam settings incomplete. |
| `/api/sarvam/.../url` | 404 "Configured Sarvam agent not found" | Requested IDs differ from `.env`; reload the page after restarting backend. |
| `/api/sarvam/.../url` | 401/403 "Sarvam rejected the server credentials" | Wrong/revoked `SARVAM_API_KEY`; create/rotate under Settings → API Key. |
| `/api/sarvam/.../url` | 404/502 agent not found / no signed URL | Wrong org/workspace/app ID or **agent has no committed version**; commit it and check IDs. |
| `/api/sarvam/.../url` | 429 | Sarvam rate limit; wait and retry. |
| Sarvam tool Test | Network error/timeout | Tool URL not HTTPS/public or tunnel offline; firewall not allowing Sarvam IPs. |
| Sarvam tool Test | 401 | Secret value in auth does not equal `TOOL_API_KEY`. |
| Sarvam tool Test | 404 business | Body `business_id` not substituted; create a real demo session and use its ID for testing. |
| Browser | No audio / mic blocked | Use Chrome/Edge, allow microphone, click from a user gesture; HTTPS off localhost. |

## Official docs

- Quickstart / creating an agent: <https://docs.sarvam.ai/voice-agents/quickstart>
- Navigating the build interface (Canvas, variables, tools, commit): <https://docs.sarvam.ai/voice-agents/build/navigating-workspace>
- Agent versioning: <https://docs.sarvam.ai/voice-agents/build/agent/versioning>
- API tool authoring, auth and call-context variables: <https://docs.sarvam.ai/voice-agents/build/tools/https-tool>
- Variables: <https://docs.sarvam.ai/voice-agents/build/variables-personalization>
- API key settings: <https://docs.sarvam.ai/voice-agents/settings/api-key>
- Web SDK (backend proxy): <https://docs.sarvam.ai/voice-agents/deploy/sdks/web>
