# Agent Configuration

Configuration guidance for the Sarvam Voice Agent (Samvaad) used by RAASTA.
Sarvam adds or renames fields over time; where a specific dashboard control is
not described here, use the official docs linked at the bottom. No live agent
was created in this build; these are the settings that match the web app and
backend.

## Agent identity

| Setting | Recommended value |
| --- | --- |
| Agent name | `RAASTA EVCS Navigator` |
| Agent ID (`app_id`) | Your generated ID → `SARVAM_APP_ID` |
| Description | Multilingual AI assistant helping MSMEs prepare the MSEDCL EVCS New Connection application in Maharashtra. Explains rules and uses backend tools. Never approves or submits. |
| First message / Greeting | From `agent-instructions.md` (English, Hindi or Marathi) |
| Instructions | Full system instructions from `agent-instructions.md` |
| Role | AI assistant / preparation navigator. **Not** a government officer, lawyer or consultant. |
| Version | Commit a version before connecting; optionally pin `SARVAM_AGENT_VERSION` |

## Languages

Allow these three languages in the agent settings so the SDK can send
`initial_language_name`:

- **English** (`"English"`) — for `en` and as the base for Hinglish
- **Hindi** (`"Hindi"`) — for `hi` and Hinglish
- **Marathi** (`"Marathi"`) — for `mr` and Marathi-English

The RAASTA frontend maps language modes to SDK start language as follows:

| RAASTA language | `initial_language_name` |
| --- | --- |
| `en` | `English` |
| `hi` | `Hindi` |
| `mr` | `Marathi` |
| `hinglish` | `Hindi` |
| `marathi-english` | `Marathi` |

If `initial_language_name` is not in the agent's allowed languages, the SDK
connection fails. Keep the agent instructions' language-switching rules so
users can switch mid-call. Do not force formal Hindi/Marathi; Hinglish and
Marathi-English are expected.

## Voice, speech and conversational settings

- **Voice / speaker:** choose an available natural voice in the dashboard that
  supports English, Hindi and Marathi. Prefer a clear, calm, non-bureaucratic
  tone that sounds like a helpful assistant, not a government officer. Voice
  names/latency vary by Sarvam account and region; confirm in the dashboard and
  test all three languages.
- **ASR language handling:** enable automatic/multi-language recognition where
  available so code-mixed speech works. Greet in the seeded language, but allow
  the user to switch at any time.
- **Interruptions / barge-in:** enable so users can interrupt the agent. The
  web app handles the `server.event.user_interrupt` event and clears streaming
  text.
- **Turn-taking:** natural VAD; keep replies short. Latency matters because
  tools are mid-call HTTP calls; instruct the agent to say a short filler before
  calling a tool.
- **Max call length:** set a reasonable limit (e.g. 15–20 minutes) or leave the
  platform default; this application is collected over multiple turns and can
  resume across sessions using the stored profile.
- **Silence / no-input prompts:** short and polite, in the active language;
  after repeated silence, offer to continue later and end.
- **End-of-call behaviour:** polite summary; never claim submission/approval.

## Required agent variables

The browser seeds these in `agent_variables` when starting a voice session:

| Variable | Type | Default | Purpose |
| --- | --- | --- | --- |
| `business_id` | string | (required in browser) | RAASTA business profile UUID. Pass in every tool body. |
| `session_id` | string | (required in browser) | RAASTA session UUID. Pass in tool bodies for transcript/audit correlation. |
| `raasta_tool_base_url` | string | `${window.location.origin}/api/tools` | Informational base URL of the local app origin. **Do not use localhost URLs in Sarvam tool config**; Sarvam's cloud cannot reach them. Configure tools with your public HTTPS base URL. |

Create `business_id` and `session_id` as input variables in the dashboard so
the tool body editor can reference them. Turn off "send to LLM" for
`session_id`/`raasta_tool_base_url` if you do not want them in the prompt
context; the agent still needs `business_id` in its tool calls.

Optional call-context usage: map Sarvam's **Interaction ID** to the tool field
`interaction_id` for audit correlation. Add `idempotency_key` when retrying a
save/draft/readiness call.

Output variables are not required: the agent can read tool responses directly
from the response template. If you map fields into variables, map only
structured fields returned by the tool (e.g. `next_question.question`,
`readiness_status`, `route.outcome`). Never map or speak raw document text —
tools never return it.

## Tools to enable

Enable all 10 API tools described in `agent-tools.md`:

`get_business_profile`, `evaluate_evcs_route`,
`get_application_requirements`, `save_business_answer`,
`get_missing_information`, `get_document_checklist`,
`validate_application_data`, `generate_application_draft`,
`generate_readiness_report`, `get_regulatory_source`.

Do **not** create a tool that accepts the declaration, submits, pays, or
overrides rules. `save_business_answer` rejects `declaration_accepted` with 403
and requires `confirmed: true`.

Recommended run timing:

- All 10 tools: **During conversation** (default `run`).
- No `on_start`/`on_end` hooks are required; `get_business_profile` is called
  as the first conversational action.

## Suggested conversation settings summary

| Setting | Value |
| --- | --- |
| One question at a time | Yes (instruction rule) |
| Reply length | Short, 1–3 sentences, speech-friendly |
| Confirm numbers/names/addresses | Yes, read back |
| Language switching | Allowed mid-call |
| Interruptions | Allowed |
| Identity | AI assistant, not MSEDCL officer |
| Approval language | Forbidden |
| Declaration acceptance | Forbidden (screen only) |
| Load calculation | Forbidden |
| Fees/deadlines/tariff values | Only if returned by verified source; otherwise "Needs official confirmation" |
| Timeouts on tools | 5–10 seconds; clear failure line |
| Secrets | Tool secret in Sarvam workspace secret / masked auth field; never in prompt |

## Instructions maintenance

When `agent-instructions.md` or tool descriptions change:

1. Update the draft in the Sarvam Canvas.
2. Test the key flows from `test-cases.md` in the dashboard test panel.
3. **Commit agent** to create a new version.
4. Optionally update `SARVAM_AGENT_VERSION` in `backend/.env` to pin it, or
   leave blank to use the latest committed version.
5. Restart the backend only if `.env` changed; the browser fetches a fresh
   signed URL per session.

## Official references

- Voice Agents overview: <https://docs.sarvam.ai/voice-agents/overview>
- Build interface: <https://docs.sarvam.ai/voice-agents/build/navigating-workspace>
- Versioning: <https://docs.sarvam.ai/voice-agents/build/agent/versioning>
- Variables: <https://docs.sarvam.ai/voice-agents/build/variables-personalization>
- Conversation settings: <https://docs.sarvam.ai/voice-agents/build/conversation-settings>
