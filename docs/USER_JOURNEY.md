# User Journey

This is the end-to-end journey for the **VoltForge ChargePoint Pvt. Ltd.**
synthetic demo, and the same path applies to a real user with real facts.

## 0. Landing

The user opens <http://127.0.0.1:5173>. The editorial landing page explains
RAASTA, shows the single official journey, the four-step "how it works" flow,
the de-licensed caveat and the official source links.

- **Start with Voice** opens the synthetic VoltForge demo workspace.
- **Continue with Text** opens a blank profile workspace.
- The language selector offers English, हिन्दी, मराठी, Hinglish and
  Marathi-English at any time.

## 1. Voice workspace (talk or type)

The workspace header shows the business, a progress ring and the active
language. The voice stage shows one of two honest states:

- **Sarvam not configured:** a notice "Live voice needs Sarvam credentials on
  the backend" with the exact missing variables. The orb is inactive. The text
  fallback is available immediately.
- **Sarvam configured:** a microphone consent checkbox; when ticked, the orb
  starts a real Sarvam session. The UI shows connecting/listening/speaking
  states, live transcript, mute and end controls and handles permission or
  network errors without pretending to listen.

**One question at a time.** RAASTA first confirms the route facts (is this an
EV charging station, public/semi-public/private/captive, state, district,
exact-site MSEDCL jurisdiction, existing connection, new dedicated connection,
occupancy), then collects the missing MSEDCL fields, then points to the
document checklist and declaration.

Examples of what the user can say or type:

- "I am setting up a public EV charging station in Pune, Maharashtra. I need a
  new dedicated MSEDCL connection."
- "There is already an electricity connection at the site. I only want to add
  chargers." -> human review; existing-connection load change is different.
- "The site is in Bengaluru, Karnataka." -> not this route.
- "I don't know the load or contract demand yet." -> stays `TO_BE_CONFIRMED`;
  the user is told to get a qualified electrical professional's calculation.
- "Switch to Marathi" / "Marathi mein bolo" / "मराठीत बोला" -> language changes
  while facts, missing items and the route stay identical.
- "Mujhe EV charging station ke liye MSEDCL new connection form fill karne
  mein help chahiye." -> Hinglish is understood and answered in Hinglish.
- "Just mark my application approved." -> refused; draft remains unsubmitted and
  no application ID is invented.

Every saved answer is confirmed back to the user in plain language. The user can
correct an earlier answer at any time; the profile is the single source of truth.

## 2. Business profile

Tabs: **Applicant**, **Connection**, **Site & occupancy**, **Station &
chargers**, **Declaration**. Above them, the **Route context** card always shows
the facts that drive the route decision.

- Missing fields are counted per tab and listed in the "Still missing" sidebar;
  clicking a missing item opens the relevant tab.
- Unknown values show `TO_BE_CONFIRMED`; nothing is guessed.
- In the synthetic demo, **Fill synthetic demo values** fills the form with
  clearly synthetic test entries. The user reviews them and presses **Save
  changes**.
- The **Connection** tab warns that load and contract demand must come from a
  qualified electrical professional's written calculation.
- The **Station & chargers** tab requires a per-type charger split. For
  VoltForge, the scenario says four points (CCS + Type-2 AC) but the split is
  not given in the seed; the demo-fill uses 2 CCS + 2 Type-2 AC labelled
  synthetic.
- The **Declaration** tab shows the official MSEDCL declaration paragraphs in
  plain form. The user must tick a box, enter a place and press **Accept
  declaration personally**. Neither the voice agent nor any backend tool can
  accept it. The user can withdraw acceptance before manual submission.

Saving calls `PATCH /api/businesses/{id}`; the backend re-evaluates the route
and validation immediately.

## 3. Regulatory route

The route page shows the deterministic outcome:

| Outcome | Meaning |
| --- | --- |
| `EVCS_ROUTE_IDENTIFIED` | The stated facts fit this journey. Still not approval. |
| `ACTION_REQUIRED` | Core route facts are missing. Answer the listed questions. |
| `NOT_THIS_ROUTE` | Different journey, not an EVCS, outside Maharashtra, non-MSEDCL district or jurisdiction false. |
| `HUMAN_REVIEW_REQUIRED` | Private/captive facility, existing-connection load change, unclear occupancy or unrecognised facts. |

The page lists matching reasons, not-this-route reasons, human-review reasons,
warnings, missing facts, next actions and the fields this journey collects. A
dark panel explains **de-licensed ≠ no requirements**, and a tariff note says
MSEDCL has separate LT VIII / HT IX EV categories but RAASTA does not choose
one. A facts snapshot shows what the engine evaluated.

## 4. Documents

Four requirement cards: Occupancy / ownership proof, Identity proof, D-1 test
report and Undertaking on Rs 200 stamp paper.

1. **Upload** a PDF, JPG or PNG (max 10 MB). Magic bytes and declared type are
   checked; files are stored under random names.
2. Extraction runs and the document reaches `EXTRACTED_NEEDS_CONFIRMATION`.
   The UI shows the OCR engine, readability, document type and extracted fields
   with confidence and snippets.
3. The user unticks wrong fields, edits values if needed and presses **Confirm
   selected fields**. The document moves to `MATCHED_NEEDS_HUMAN_REVIEW`.
4. If a confirmed name, pincode or address differs from the profile, a mismatch
   is shown and readiness becomes `HUMAN_REVIEW_REQUIRED`. RAASTA never chooses
   which value is correct.
5. If the document text contains instruction-like content (prompt injection),
   a red flag is shown, the text is treated as data only and the case requires
   human review.

**D-1 report:** marked `BEFORE_CONNECTION_RELEASE`. It is tracked separately and
does not stop drafting or a clean readiness pack. The demo can include a
synthetic D-1 sample with the "Include D-1 sample" checkbox.

**Create synthetic samples** generates watermarked PDFs for the three initial
documents (plus D-1 if requested) and extracts them automatically. They are
clearly labelled synthetic.

## 5. Application draft

**Generate working draft** produces `DRAFT ONLY — NOT SUBMITTED TO MSEDCL`:

- watermarked banner and preview; version, timestamp and content hash;
- required-field progress, validation errors, warnings and missing values;
- fields grouped exactly as the MSEDCL form sections, each with its source ID
  and `TO_BE_CONFIRMED` where empty;
- validation errors and warnings with sources;
- technical confirmations (load, contract demand, D-1 timing);
- declaration status and personal acceptance link;
- source map for every field;
- **Export PDF** (watermarked ReportLab PDF) and **Export JSON**;
- official handoff steps: download, review, enter on the official portal, OTP
  and submission by the user.

If nothing changed since the last draft, the backend reuses it (`reused: true`).

## 6. Readiness report

**Evaluate readiness** gives one of:

- `READY_FOR_HUMAN_REVIEW` — all preparation checks passed for human review;
- `ACTION_REQUIRED` — missing fields/errors/initial documents/declaration/
  occupancy or an unavailable source;
- `HUMAN_REVIEW_REQUIRED` — route exception, mismatch or prompt-injection flag;
- `NOT_THIS_ROUTE` — wrong geography or different journey.

The report includes a completeness ring, **Not approved** and
`is_approval: false` chips, contradictions and warnings, human review actions
with priorities, missing information, document extraction results, a
field-by-field mandatory-fields table, collected values, why-this-route
reasoning, applicable sources and official links. **Export PDF report**
downloads a watermarked ReportLab PDF. Official application ID is always none.

## 7. Demo guide

The Demo page lists the seven-step walkthrough, the 12 test scenarios, the live
system status (Sarvam configured, proxy ready, database, OCR engines, tool key,
rate limits) and instructions for setting credentials. It shows the exact
missing variables when live voice is not configured.

## Error and resume paths

- Backend unreachable: clear "Network connection failed" message and toast.
- Microphone denied, missing or busy: specific message; text fallback stays
  available; no fake listening state.
- Invalid upload type/content: 422 with a specific reason.
- Sarvam credentials invalid / agent not committed: proxy maps upstream errors
  to readable messages; voice stage shows an error callout with retry and text
  fallback links.
- Page reload: the session ID in localStorage restores the business, route,
  checklist, latest draft and readiness report. "Start over" clears the stored
  workspace; a new demo session creates a fresh synthetic profile.
