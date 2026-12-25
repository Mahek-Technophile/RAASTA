# Official Source Register

The register is seeded at startup from `backend/app/regulatory/sources.py` into
the `regulatory_sources` table and exposed at `GET /api/regulatory/sources`
and on the **Sources & transparency** page. A JSON snapshot for review is in
`data/regulatory_sources/source_registry.json`.

**Register last verified date:** 2026-12-24  
**Total sources:** 7

| ID | Authority | Document | Published / effective | Status | Used for |
| --- | --- | --- | --- | --- | --- |
| `SRC-MSEDCL-EVCS-FORM` | MSEDCL / Mahavitaran | New Connection Request Electric Vehicle Charging Station — application form (live web form) | Live page; no publication date | `VERIFIED_LIVE` | All 40 fields, options, required markers, declaration, OTP handoff, route statements |
| `SRC-MSEDCL-EVCS-DOCS` | MSEDCL / Mahavitaran | A-1 Form for Electric Vehicle Charging Station Required Documents (PDF) | PDF dated 2021-07-15 (still linked from the live form) | `VERIFIED_LIVE` | Four document categories, accepted examples, D-1 stage, trust notes |
| `SRC-MOP-EVCI-2024` | Ministry of Power, Government of India | Guidelines for Installation and Operation of Electric Vehicle Charging Infrastructure-2024 (PDF on BEE EV Yatra) | 2024-09-17 | `VERIFIED_LIVE` | De-licensed statement, caveat, separate steps |
| `SRC-MERC-MYT-2025` | MERC / MSEDCL | MSEDCL Multi Year Tariff Order — Case No. 75 of 2025 (post-remand tariff schedule) | Published 2026-03-27; effective 2026-04-01 | `VERIFIED_LIVE` | Existence of LT VIII and HT IX EV charging categories only |
| `SRC-MSEDCL-TARIFF-PAGE` | MSEDCL / Mahavitaran | MSEDCL Tariff Details (index page) | Live page | `VERIFIED_LIVE` | Directing users to the latest tariff orders |
| `SRC-SARVAM-WEB-SDK` | Sarvam AI | Sarvam Voice Agents — Web SDK (TypeScript) | Live docs; SDK 0.0.42 inspected | `VERIFIED_LIVE` | Browser SDK usage and signed-URL proxy pattern |
| `SRC-SARVAM-HTTP-TOOL` | Sarvam AI | Call your APIs from a voice agent with the API tool | Live docs | `VERIFIED_LIVE` | HTTP tool registration and `api_key` header auth |

## URLs

| ID | Official URL |
| --- | --- |
| `SRC-MSEDCL-EVCS-FORM` | https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS |
| `SRC-MSEDCL-EVCS-DOCS` | https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf |
| `SRC-MOP-EVCI-2024` | https://evyatra.beeindia.gov.in/wp-content/uploads/2024/08/2024%20Guidelines_and_Standards_for_EVCI_dated_17_09_2024.pdf |
| `SRC-MERC-MYT-2025` | https://www.mahadiscom.in/wp-content/uploads/2026/07/Tariff-Order_Case-No.-75-of-2025-dated-25th-March-2026.pdf |
| `SRC-MSEDCL-TARIFF-PAGE` | https://www.mahadiscom.in/en/consumer/tariff-details |
| `SRC-SARVAM-WEB-SDK` | https://docs.sarvam.ai/voice-agents/deploy/sdks/web |
| `SRC-SARVAM-HTTP-TOOL` | https://docs.sarvam.ai/voice-agents/build/tools/https-tool |

## Source details and version notes

### SRC-MSEDCL-EVCS-FORM
- **Relevant section:** Application Details; Requested Load / Contract Demand /
  Supply Type; Address at which supply is required; Other Details; Declaration;
  OTP verification.
- **Supports:** source of truth for fields, dropdown options, required markers,
  declaration wording and the manual OTP-based submission handoff.
- **Version note:** MSEDCL can change fields or options. Re-check the live form
  before submission; the schema is not a frozen legal copy.

### SRC-MSEDCL-EVCS-DOCS
- **Relevant section:** Items 1–4: Occupancy/Ownership; Identity Proof; D-1
  form test report; Undertaking on Rs 200 stamp paper.
- **Supports:** occupancy/ownership examples (Form 8, Form 7/12, tax document,
  lease issued by the local competent authority); any one identity proof
  (Collector/Government-authorised photo ID, Aadhaar, PAN, driving licence,
  passport); D-1 premises test report from a Government-authorised contractor
  **to be submitted before release of the connection**; undertaking on Rs 200
  stamp paper for using the supply only for EV charging (with reference to
  sections 126 and 135 of the Electricity Act 2003).
- **Version note:** the PDF is still linked from the live form but carries a
  2021 date. Confirm the current checklist with MSEDCL before submission.

### SRC-MOP-EVCI-2024
- **Relevant section:** General Requirements; electricity connection
  provisions; tariff and de-licensing.
- **Supports:** setting up and operating EV charging stations is a de-licensed
  activity; charge point operators may apply for an electricity connection.
  Does not remove the separate licensee connection process, technical/safety
  requirements or other permissions.
- **Version note:** issued 17 September 2024; supersedes earlier Ministry of
  Power EV charging guidelines.

### SRC-MERC-MYT-2025
- **Relevant section:** LT VIII — Electric Vehicle Charging Station; HT IX —
  Electric Vehicle Charging Station; applicability notes.
- **Supports:** separate LT and HT tariff categories exist for EV charging
  stations. RAASTA does not calculate bills or recommend a tariff.
- **Version note:** latest order listed on the MSEDCL Tariff Details page when
  verified. Tariff values change by financial year.

### SRC-MSEDCL-TARIFF-PAGE
- **Relevant section:** MSEDCL Tariff Documents list.
- **Supports:** index of current tariff orders; directs users to the newest
  order before relying on any tariff value.

### SRC-SARVAM-WEB-SDK
- **Relevant section:** Install; Start a voice session; Callbacks;
  BrowserAudioInterface; Troubleshooting (backend proxy warning).
- **Supports:** `@sarvam/voice-agents-sdk/browser`, `ConversationAgent`,
  `BrowserAudioInterface`, `InteractionType.CALL`, and the documented
  `apiKey: ""` + `baseUrl` backend proxy pattern.
- **Version note:** package inspected at 0.0.42 during the build; use current
  official docs when installing or upgrading.

### SRC-SARVAM-HTTP-TOOL
- **Relevant section:** Authoring an API tool; Authentication; Call-context
  variables; Network access.
- **Supports:** registering backend HTTP tools; auth types include bearer,
  `api_key` and basic; secret values are stored as workspace secrets.
  RAASTA uses `api_key` header auth with header name `X-RAASTA-Tool-Key`.
- **Version note:** Sarvam docs (2026) describe network access allowlist IPs
  4.213.167.70 and 35.154.84.150 for firewalled endpoints. This is about
  Sarvam reaching your backend, not about browser access.

## Source governance rules

1. Every field, document requirement, route statement and valid readiness
   state maps to at least one source ID; the UI renders small source chips.
2. Normative claim types must not be invented: fees, deadlines, tariff values,
   load limits, approval timelines, extra mandatory documents.
3. When a source is unavailable (`is_available = false`) or its status is in
   `UNAVAILABLE`, `OUTDATED`, `NEEDS_VERIFICATION`, `SUPERSEDED`:
   - the route adds a `SOURCE_UNAVAILABLE` warning and sets
     `requires_official_confirmation: true` (if it is one of the four route
     sources);
   - affected fields get `verification_required: true` and missing/unverified
     entries in `unverified_requirements`;
   - affected document cards show `verify` markers and a warning;
   - the draft adds a warning and `needs_official_confirmation`;
   - readiness is `ACTION_REQUIRED`, not `READY_FOR_HUMAN_REVIEW`, and lists
     the unverified requirement with what it affects.
4. The UI displays **"Needs official confirmation"** for such items.
5. Refreshing startup/`init_db` preserves runtime edits to `status` and
   `is_available` while refreshing descriptive content, so availability can be
   toggled for QA and operations.

### How to simulate an unavailable source (QA / demo scenario 12)

With the backend venv active, from `RAASTA\backend`:

```powershell
.\.venv\Scripts\python.exe -c "from app.database.session import SessionLocal; from app.models import RegulatorySource; db=SessionLocal(); s=db.get(RegulatorySource,'SRC-MOP-EVCI-2024'); s.is_available=False; s.status='UNAVAILABLE'; db.commit(); print('MoP source marked unavailable')"
```

Re-evaluate the route/draft/readiness. To restore:

```powershell
.\.venv\Scripts\python.exe -c "from app.database.session import SessionLocal; from app.models import RegulatorySource; db=SessionLocal(); s=db.get(RegulatorySource,'SRC-MOP-EVCI-2024'); s.is_available=True; s.status='VERIFIED_LIVE'; db.commit(); print('MoP source restored')"
```

With MoP unavailable, the "De-licensed does not mean no requirements" panel shows
**Needs official confirmation**, affected routes/drafts carry warnings, and
readiness cannot reach `READY_FOR_HUMAN_REVIEW`.

## Additions and corrections

To add or change a source:

1. Edit `SOURCE_SEED` in `backend/app/regulatory/sources.py` (or run an SQL
   update for a runtime-only availability test) and update
   `data/regulatory_sources/source_registry.json`.
2. Keep `last_verified_date` honest; if a page could not be checked, do not mark
   it `VERIFIED_LIVE`.
3. If a field option changes on the live form, update the corresponding schema
   entry in `backend/app/regulatory/fields.py` and the JSON snapshot, then rerun
   the backend tests.
