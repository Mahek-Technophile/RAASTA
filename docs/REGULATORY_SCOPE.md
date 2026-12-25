# Regulatory Scope

## One journey only

**Route code:** `MSEDCL_EVCS_NEW_CONNECTION`  
**Title:** MSEDCL — Electric Vehicle Charging Station New Connection

RAASTA prepares an application pack for a **new dedicated electricity
connection** for an Electric Vehicle Charging Station (EVCS) in the area served
by Maharashtra State Electricity Distribution Co. Ltd. (MSEDCL / Mahavitaran).

The route is anchored to four normative sources (plus supporting pages):

| Source ID | Use |
| --- | --- |
| `SRC-MSEDCL-EVCS-FORM` | Fields, options, required markers, declaration, OTP handoff. |
| `SRC-MSEDCL-EVCS-DOCS` | Four document categories and their stage. |
| `SRC-MOP-EVCI-2024` | De-licensed statement and its caveat. |
| `SRC-MERC-MYT-2025` | Existence of separate LT VIII / HT IX EV tariff categories. |
| `SRC-MSEDCL-TARIFF-PAGE` | Index of latest MSEDCL tariff orders. |

## In scope

- Public and semi-public EV charging stations (semi-public has an option
  confirmation warning).
- New dedicated connection applications, including a site that already has a
  different connection but explicitly needs a separate new dedicated connection.
- All 40 live MSEDCL form fields and the official declaration.
- Four document requirements from the official checklist.
- Working draft, readiness report, PDF/JSON export and human-review handoff.
- Five communication modes: English, Hindi, Marathi, Hinglish,
  Marathi-English.

## Out of scope — not built as second journeys

RAASTA does **not** complete, and flags as outside this journey:

- GST registration, company incorporation, Udyam/MSME registration;
- subsidies or incentives;
- fire NOC, municipal/local-body permissions, building or planning approvals;
- existing-connection **change of load / contract demand** (load enhancement);
- new connections for non-EV purposes or other states/licensees;
- private or captive charging facility applications;
- electrical design, load calculation, safety certification or D-1 testing.

When a user asks for another journey, the rules engine returns
`NOT_THIS_ROUTE` (for a different journey or wrong geography) or
`HUMAN_REVIEW_REQUIRED` (for existing-connection load change, private/captive
facility, unclear occupancy). The text guide refuses out-of-scope requests and
redirects to the right authority or a qualified professional.

## Jurisdiction logic

- State must be **Maharashtra**; any other state -> `NOT_THIS_ROUTE`.
- **Mumbai City** and **Mumbai Suburban** are not treated as MSEDCL territory by
  the engine -> `NOT_THIS_ROUTE`.
- A city name alone never confirms jurisdiction. The user must explicitly
  confirm that the exact site is inside MSEDCL's licensed distribution area
  (`jurisdiction_confirmed = true`) after checking a recent bill or the nearest
  MSEDCL office. That confirmation is recorded as a **user confirmation, not a
  verification by RAASTA**.
- An unrecognised Maharashtra district produces a missing fact so the district
  and taluka are clarified rather than guessed.

## "De-licensed" is not "no requirements"

The Ministry of Power's 2024 guidelines describe setting up and operating EV
charging stations as a de-licensed activity, subject to those guidelines.
RAASTA shows this statement with the caveat that it does **not** remove:

1. the separate MSEDCL EVCS new-connection application;
2. technical and safety requirements, including load, contract demand and the
   D-1 premises test report from a Government-authorised contractor;
3. occupancy/ownership proof, identity proof and the undertaking on Rs 200
   stamp paper from the MSEDCL checklist;
4. other applicable municipal, fire, subsidy or operational permissions.

## Tariff and commercial values

The MERC/MSEDCL tariff order includes separate **LT VIII — Electric Vehicle
Charging Station** and **HT IX — Electric Vehicle Charging Station** categories.
RAASTA uses the source only to say that a dedicated EV charging category
exists. It does **not**:

- choose a consumer category, supply type or tariff;
- calculate bills, fees, processing charges or estimates;
- state tariff values or slabs as current unless read from the source; the UI
  links to the official tariff page instead.

## Technical values and load

- `requested_load` (KW or HP) and `contract_demand` (KVA) are user/technical
  inputs flagged `technical_confirmation`.
- RAASTA never converts charger count or charger type into load or demand.
- User-entered values are still recorded as needing a qualified electrical
  professional's written confirmation.

## Declaration, OTP and submission

- The declaration is shown from the live form and must be accepted personally
  by the user on screen (tick box + place + button).
- The voice agent, text guide and all 10 backend tools are blocked from
  accepting the declaration (`allow_declaration=False`; tool schema has no
  declaration acceptance tool).
- OTP verification, any payment and final submission remain on the official
  MSEDCL portal. RAASTA does not issue or display an official application ID.
- Drafts are watermarked `DRAFT ONLY — NOT SUBMITTED TO MSEDCL`; readiness is
  `READY_FOR_HUMAN_REVIEW`, never "approved".

## Source-change policy

The live form and checklist are inspected snapshots; MSEDCL can change fields,
options or documents at any time. The source register records a last-verified
date and version notes. If a source is marked `UNAVAILABLE`, `OUTDATED`,
`NEEDS_VERIFICATION` or `SUPERSEDED`, or `is_available` is false, affected
requirements show **Needs official confirmation** and readiness cannot be clean.
No fee, deadline, load limit, tariff or document rule is invented to fill a gap.

## Official links

- EVCS application form: <https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS>
- Required documents checklist PDF: <https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf>
- Ministry of Power 2024 guidelines (BEE EV Yatra PDF): <https://evyatra.beeindia.gov.in/wp-content/uploads/2024/08/2024%20Guidelines_and_Standards_for_EVCI_dated_17_09_2024.pdf>
- MERC MYT order Case 75 of 2025 (PDF): <https://www.mahadiscom.in/wp-content/uploads/2026/07/Tariff-Order_Case-No.-75-of-2025-dated-25th-March-2026.pdf>
- MSEDCL tariff page: <https://www.mahadiscom.in/en/consumer/tariff-details>
