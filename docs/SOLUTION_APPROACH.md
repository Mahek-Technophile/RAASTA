# Solution Approach

RAASTA combines five design choices. Each one removes a specific failure mode
of a naive "chatbot for government forms".

## 1. Voice-first, with a deterministic text guide as an equal fallback

- **Live voice:** the browser uses the official Sarvam Web SDK
  (`ConversationAgent` + `BrowserAudioInterface` + `InteractionType.CALL`).
  A backend proxy (`/api/sarvam/orgs/{org}/workspaces/{ws}/apps/{app}/url`)
  adds `X-API-Key` server-side, so the browser starts with `apiKey: ""` and
  `baseUrl: "/api/sarvam/"`.
- **Sarvam tools:** the agent calls 10 authenticated HTTP tools on the backend
  (`/api/tools/*`, `X-RAASTA-Tool-Key`). The agent can read the profile, save a
  confirmed answer, evaluate the route, inspect missing information, read the
  document checklist, validate data, generate a draft or readiness report, and
  fetch a regulatory source. It cannot accept the declaration, submit or approve.
- **Text fallback:** `text_agent.py` provides the same conversation flow with
  deterministic bilingual templates for English, Hindi, Marathi, Hinglish and
  Marathi-English. It detects language-switch commands, accepts code-mixed
  answers, asks one question at a time, saves facts through the same profile
  service and refuses false approval requests and prompt injection.
- When credentials are absent or invalid, the UI clearly shows that live voice
  is unavailable and lists the missing variables. It never pretends to listen.

## 2. Rules own the decision; language models own the conversation

The route decision is a pure function in `backend/app/regulatory/rules.py`:

1. Normalise explicit route facts from the business/site records.
2. Check whether required official sources are available.
3. Collect **not-this-route** reasons (different journey, not an EVCS, outside
   Maharashtra, non-MSEDCL district, jurisdiction explicitly false).
4. Collect **human-review** reasons (private/captive facility, existing
   connection with no new dedicated connection, unclear occupancy, unrecognised
   station type).
5. Collect **missing facts** (unanswered questions).
6. Apply precedence:
   `NOT_THIS_ROUTE > HUMAN_REVIEW_REQUIRED > ACTION_REQUIRED > EVCS_ROUTE_IDENTIFIED`.
7. Attach reasons, warnings, next actions, the de-licensed distinction, a tariff
   category note and the official sources used.

The LLM receives these structured results through tools and is instructed to
read them aloud rather than invent an outcome.

## 3. Truthful data handling: `TO_BE_CONFIRMED` and source IDs

- Every one of the 40 fields in the MSEDCL form schema has a `source_id`.
- Empty values are stored as `NULL` and rendered as `TO_BE_CONFIRMED`; nothing
  is back-filled with plausible-looking synthetic data unless the user presses
  the clearly labelled **Fill synthetic demo values** button.
- Drafts carry a `source_map`, so every field maps back to a source ID and URL.
- Fields requiring professional judgement (`requested_load`, `contract_demand`)
  are flagged `technical_confirmation`. RAASTA never converts charger counts
  into load or demand.

## 4. Documents with four honest states

```text
NOT_UPLOADED -> UPLOADED -> EXTRACTED_NEEDS_CONFIRMATION -> MATCHED_NEEDS_HUMAN_REVIEW
```

- Upload validation checks extension, content type, magic bytes and size;
  files are stored under random names outside the web root.
- Extraction tries the PDF text layer first, then RapidOCR for PNG/JPG (with an
  optional pytesseract fallback). The engine used is shown to the user.
- Extracted fields carry a confidence score and a source snippet. The user
  ticks fields to confirm and can correct any value.
- Validation compares confirmed name, pincode and address with the profile and
  reports mismatches; readiness re-runs the comparison so later profile edits
  are caught.
- Prompt-injection patterns inside document text produce flags and force human
  review. Document text is treated as data only and is never executed.
- `is_verified` is always `false`. No status says "verified" or "approved".

## 5. A human-review handoff instead of a fake submission

- The working draft is always `DRAFT ONLY — NOT SUBMITTED TO MSEDCL`, with a
  version, content hash, banner, watermark and `official_application_id: null`.
- The readiness report bundles route reasoning, mandatory fields, collected
  values, document results, contradictions, technical confirmations, human
  review actions and applicable sources.
- Readiness is `READY_FOR_HUMAN_REVIEW` only when the route fits, required
  fields and validation errors are clear, the three initial documents are
  confirmed, the declaration is accepted by the user, occupancy is known, there
  are no mismatches or injection flags, and no source needs official
  confirmation.
- D-1 is tracked as `BEFORE_CONNECTION_RELEASE` in `pre_release_documents_pending`
  and does not block a clean human-review pack.
- PDF exports (ReportLab) repeat the draft banner and non-approval disclaimer.

## Language strategy

| Code | Label | Voice start language | Text guide |
| --- | --- | --- | --- |
| `en` | English | English | English templates |
| `hi` | Hindi (Devanagari) | Hindi | Hindi templates |
| `mr` | Marathi (Devanagari) | Marathi | Marathi templates |
| `hinglish` | Hindi + English | Hindi | Hinglish templates |
| `marathi-english` | Marathi + English | Marathi | Marathi-English templates |

Technical terms, field names, company names and alphanumeric values are kept
verbatim. Users can switch mid-conversation from the selector or with phrases
such as "Switch to Marathi", "Marathi mein bolo" or "मराठीत बोला". Official
declaration text and legal wording are not paraphrased into promises; the user
reads and accepts the declaration on screen.
