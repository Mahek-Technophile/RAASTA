# Integration — Connect RAASTA to the Committed Sarvam Agent

This document explains how the RAASTA browser app and backend connect to the
Sarvam Voice Agent once it is created and committed. It matches the actual code
in `frontend/src/hooks/useSarvamVoice.ts`, `frontend/src/context/AppContext.tsx`
and `backend/app/api/voice.py`.

## 1. Configuration values

Backend (`backend/.env`):

```ini
SARVAM_API_KEY=...            # server-side only, never sent to the browser
SARVAM_ORG_ID=...
SARVAM_WORKSPACE_ID=...
SARVAM_APP_ID=...             # agent ID from dashboard
SARVAM_AGENT_VERSION=         # optional committed version number; blank = latest committed
SARVAM_BASE_URL=https://apps.sarvam.ai/api/app-runtime/
TOOL_API_KEY=...              # shared secret for /api/tools/*, same as tool secret in Sarvam
```

Frontend build-time variable (optional):

- `VITE_API_BASE` — leave empty for the default same-origin Vite proxy. Set it
  only if the frontend is served from a different origin than the backend, and
  make sure CORS and the Sarvam proxy path work from that origin.

No `VITE_*` variable holds any Sarvam secret.

## 2. How the browser gets a signed URL (no API key in browser)

`useSarvamVoice.ts` creates the real SDK objects from
`@sarvam/voice-agents-sdk/browser`:

```ts
const audioInterface = new BrowserAudioInterface();
const agent = new ConversationAgent({
  apiKey: "",                         // proxy adds the key server-side
  platform: "browser",
  baseUrl: "/api/sarvam/",            // browser -> RAASTA backend -> Sarvam
  audioInterface,
  config: {
    user_identifier_type: "custom",
    user_identifier: session.user_identifier || "raasta-web-user",
    org_id: voiceConfig.org_id,
    workspace_id: voiceConfig.workspace_id,
    app_id: voiceConfig.app_id,
    ...(voiceConfig.agent_version ? { version: voiceConfig.agent_version } : {}),
    interaction_type: InteractionType.CALL,
    input_sample_rate: 16000,
    output_sample_rate: 16000,
    initial_language_name: languageOption(language).sarvamName, // English | Hindi | Marathi
    agent_variables: {
      business_id: businessId,
      session_id: session.id,
      raasta_tool_base_url: `${window.location.origin}/api/tools`,
    },
  },
  transcriptCallback, textCallback, stateCallback, eventCallback,
  startCallback, endCallback,
});
await agent.start();
await agent.waitForConnect(15);
```

With those options the SDK sends:

```http
GET /api/sarvam/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url
    ?interaction_type=call[&version=N]
```

`backend/app/api/voice.py`:

1. returns 503 if Sarvam is not configured;
2. accepts only the configured org/workspace/app IDs (404 otherwise);
3. forwards only `interaction_type` (`call`/`chat`) and numeric `version`;
4. calls `SARVAM_BASE_URL + /orgs/{org}/workspaces/{ws}/apps/{app}/url` with
   server-side `X-API-Key`;
5. returns the upstream JSON (contains `url` and `reference_id`), or maps
   upstream 401/403/404/429/timeouts to readable errors.

The signed WebSocket URL goes back to the browser and audio streams directly
between the browser and Sarvam. The API key never leaves the server.

> Requirement: the agent must have a **committed** version. If no version is
> pinned, the SDK uses the latest committed version; without one the signed URL
> request fails and the voice stage shows the error with a retry/text-fallback
> option.

## 3. Launch flow in the app

1. `AppProvider` loads `/api/voice/config` on boot. It returns either:
   - `{available: true, proxy_base, org_id, workspace_id, app_id, agent_version,
     api_key_exposed: false, initial_language_names, note}`, or
   - `{available: false, reason, missing_variables}`.
2. On `/workspace`, if `available` is false, the UI shows the
   "Live voice needs Sarvam credentials on the backend" notice with missing
   variable chips and keeps the text fallback active. The voice orb cannot
   start; `handleStart` refuses without consent/availability and never fakes a
   connection.
3. If available, the UI shows the microphone consent checkbox. The user ticks
   consent and clicks the orb (a user gesture, required for browser audio).
4. `useSarvamVoice.start()` creates the SDK objects and connects. The language
   selector's current value sets `initial_language_name`. Mid-session language
   changes are handled by the agent's own language-switching instructions.
5. The session shows `AgentState` mapped to UI states: `connecting`,
   `connected`, `listening`, `speaking`, `error`. `VoiceOrb` and transcript
   indicators reflect these; `showLive` is only true when active/connected, so
   the UI never pretends to listen when disconnected.

## 4. Transcript and persistence

- `transcriptCallback({role, content})`: roles `user` / `bot`; non-empty
  messages are appended to the live transcript in the UI and persisted through
  `POST /api/sessions/{session_id}/transcript` with the real
  `interaction_id` from `agent.getInteractionId()`, `source: "sarvam_voice"`,
  and current language.
- `textCallback`: streams partial bot text into the "RAASTA is speaking…" area
  (capped at 2000 chars); cleared on a final transcript.
- `eventCallback`: clears streaming text on `server.event.user_interrupt`;
  marks disconnected on `server.action.interaction_end`.
- After a bot transcript, the hook calls the workspace's refresh callback
  (`refreshDetail` + `refreshChecklist`) after ~350 ms so any tool side-effects
  (saved fields, draft, readiness) appear on screen.
- Ending a call calls `agent.stop()`, resets state, and refreshes transcript and
  detail. Unmount/`beforeunload` cleanup stops the agent so the WebSocket and
  audio interface are released. On error, the UI shows a dismissible error
  callout and a "Use text fallback" link.

## 5. Agent tools connectivity

The dashboard tool URLs are configured in Sarvam (not read from the browser):

```text
POST https://<public-backend>/api/tools/<tool_name>
X-RAASTA-Tool-Key: <TOOL_API_KEY>
Content-Type: application/json
{
  "business_id": "{{business_id}}",
  "session_id": "{{session_id}}",
  ... tool-specific fields
}
```

- `business_id` and `session_id` come from the browser-seeded agent variables.
- `raasta_tool_base_url` is seeded for reference as the local origin plus
  `/api/tools`. **Do not use `http://127.0.0.1:8000` in Sarvam tool URLs**;
  Sarvam's cloud cannot reach your localhost. Use a public HTTPS tunnel or
  deployed backend, and pass that base when configuring the 10 tools.
- Auth type in the dashboard: **api_key**, header `X-RAASTA-Tool-Key`, secret
  value equal to `TOOL_API_KEY` (stored as a workspace secret, never in the
  prompt or repo).
- All tools return structured decisions; none returns raw document text. The
  declaration cannot be accepted through any tool. See
  [`../SARVAM_TOOL_CONFIGURATION.md`](../SARVAM_TOOL_CONFIGURATION.md) and
  [`agent-tools.md`](agent-tools.md).

## 6. Language mapping

| Frontend language | Sarvam start language | Behavior |
| --- | --- | --- |
| `en` | `English` | English replies; can switch |
| `hi` | `Hindi` | Hindi replies; can switch |
| `mr` | `Marathi` | Marathi replies; can switch |
| `hinglish` | `Hindi` | Natural Hindi-English mix |
| `marathi-english` | `Marathi` | Natural Marathi-English mix |

The agent's allowed languages must include English, Hindi and Marathi. If the
dashboard rejects the start language, the voice stage shows an error; check
language settings and the committed version.

## 7. What is verified vs. what you must verify

Verified in this build:
- Browser SDK usage compiles and builds against the real package v0.0.42.
- Backend proxy request shape matches the SDK's documented request (tested with
  a fake upstream: forwarded path, query, `X-API-Key` server header, error
  mapping, configured-ID restriction).
- All 10 tools work via HTTP with `X-RAASTA-Tool-Key` and are covered by tests.
- Without credentials, the app runs fully on the text fallback and shows the
  missing-variable notice.

Not verified in this build (requires your Sarvam account):
- A real signed URL and live audio session; real dashboard tool calls; voice
  quality and latency in each language; actual dashboard UI labels.

Follow `dashboard-setup.md`, then run the checks in `test-cases.md` with a real
microphone before relying on live voice.

## 8. Local end-to-end checklist

- [ ] `Invoke-RestMethod http://127.0.0.1:8000/api/config/status` shows
      `sarvam.configured: true`, `proxy_ready: true`.
- [ ] `/api/voice/config` shows `available: true`, `api_key_exposed: false`.
- [ ] Browser network tab shows `GET /api/sarvam/.../url` returning 200 with a
      URL; no request header contains `SARVAM_API_KEY`.
- [ ] Voice stage shows consent + orb; connecting -> listening -> speaking.
- [ ] Transcript live entries appear and persist after ending.
- [ ] Dashboard tool Test succeeds; backend log shows `tool_called` audit events
      and the profile updates after a `save_business_answer` call.
- [ ] Refusal tests pass: approval request, declaration acceptance, load
      calculation, prompt injection, out-of-scope journey.
- [ ] Stop the tunnel after testing; rotate any key that was exposed.
