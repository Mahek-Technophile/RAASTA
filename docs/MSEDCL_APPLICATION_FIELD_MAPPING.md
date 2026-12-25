# MSEDCL Application Field Mapping

The schema mirrors the live MSEDCL EVCS new-connection form
(`SRC-MSEDCL-EVCS-FORM`) inspected for this build. It is defined in
`backend/app/regulatory/fields.py` (`FIELD_SPECS`) and snapshotted in
`data/fixtures/field_requirements.json`.

**40 fields** across five sections: applicant, connection, site, station and
declaration. Every field has a stable `key`, label, type, options, required
flag, help text, voice question and `source_id`.

Legend: **Req** = required when applicable; **Tech** = needs qualified
electrical professional confirmation; **Cond** = required only when a
conditional parent is true.

## Applicant details (11 fields)

| Key | Label | Type | Req | Notes / options |
| --- | --- | --- | --- | --- |
| `salutation` | First Name prefix / applicant type | select | Req | Mr / Mrs / Ms / M/S / Smt / MahaNet |
| `first_name` | First Name | text | Req | Official 50-character style limit applied where defined |
| `middle_name` | Middle Name | text | Optional | |
| `last_name` | Last Name | text | Optional | |
| `consumer_full_name` | Consumer Full Name | text | Req | Used for document name-mismatch checks |
| `email` | Email | email | Req | Format validated; use synthetic values in demo |
| `mobile` | Mobile | tel | Req | Numeric/length validated |
| `phone` | Phone | tel | Optional | |
| `application_date` | Application Date | date | Optional | |
| `aadhaar_number` | Aadhaar Number | text | Optional | Sensitive; leave blank in demo. Never seeded |
| `gst_number` | GST Number | text | Optional | Validated only if entered; never seeded |

## Electricity connection details (7 fields)

| Key | Label | Type | Req | Notes / options |
| --- | --- | --- | --- | --- |
| `consumer_category` | Consumer Category | select | Req | `1-LT-SUPPLY` / `2-HT-SUPPLY/EHV` |
| `supply_type` | Supply Type | select | Req | `SINGLE-SINGLE PHASE` / `THREE-THREE PHASE` / `HT-HT SUPPLY` |
| `requested_load` | Requested Load | number | Req | **Tech**; KW or HP per `load_unit`; never derived from chargers |
| `load_unit` | Load Unit | select | Req | `KW` / `HP` |
| `contract_demand` | Contract Demand | number | Req | **Tech**; never derived from chargers |
| `contract_demand_unit` | Contract Demand Unit | select | Req | `KVA` |
| `nearest_consumer_number` | Nearest Consumer No. | text | Req | Must be provided by user; never invented |

## Site details (10 fields)

| Key | Label | Type | Req | Notes / options |
| --- | --- | --- | --- | --- |
| `plot_flat_survey_house_building` | Plot / Flat No / Survey No / House No / Building Name | text | Req | Exact address left blank in synthetic seed |
| `society_name` | Society Name | text | Req | Use "Not applicable" only as a deliberate synthetic entry |
| `street_landmark` | Street / Landmark | text | Optional | |
| `district` | District | text | Req | Must match a recognised Maharashtra district for route clarity |
| `taluka` | Taluka | text | Req | |
| `village` | Village | text | Req | |
| `pincode` | Pincode | text | Req | 6-digit Indian pincode; used for mismatch checks |
| `highway_milestone` | Name of Highway and milestone (if any) | text | Req | Official form requires the field; enter "Not applicable" when none |
| `ownership_details` | Ownership Details | select | Req | Public Charging Station / Private Charging Station |
| `state` | State (site record) | text | Route fact | Must be Maharashtra for this route |

Route-only site facts in the `sites` table (not on the MSEDCL form itself):
`jurisdiction_confirmed` (boolean or unknown), `jurisdiction_notes`,
`occupancy_type` (owned / leased / licensed / unclear), `occupancy_notes`.
These drive route evaluation and the occupancy check; they are collected in
the **Site & occupancy** tab.

## Charging station details (11 fields)

| Key | Label | Type | Req | Notes / options |
| --- | --- | --- | --- | --- |
| `operation_timings_hours` | Operation timings — hours per day (except holidays) | number | Req | 0–24 validated |
| `operation_timings_minutes` | Operation timings — minutes | number | Req | 0–59 validated |
| `mode_of_payment` | Mode of payment for charging | select | Optional | Cash / Debit / Credit Card / Wallet / UPI / Net Banking |
| `advance_booking_available` | Whether facility of advance booking available | boolean | Req | |
| `manned_unmanned` | Manned / unmanned | select | Optional | Manual / Automatic / Manual + Automatic |
| `chargers` | Charger Type and No. of Chargers | charger_table | Req | Types: Combined Charging System CCS, CHAdeMO, Type-2 AC, Bharat DC-001, Bharat AC-001, Other type Charger. Each row needs a positive whole-number quantity. "Other type Charger" requires a description. Duplicate types are a validation error. Stored in the `chargers` table. |
| `vehicle_types` | Charging vehicle type (Wheeler) | multiselect | Req | 2-Wheeler / 3-Wheeler / 4-Wheeler / Bus / Multi-Axle Vehicle |
| `multiparty_secondary_consumers` | Is Multiparty / Triparty Secondary Consumers | boolean | Req | |
| `multiparty_group` | Multiparty Group | select | Cond | LT Group / HT Group; applicable only when multiparty is Yes |
| `primary_consumer_number` | Primary Consumer Number | text | Cond | Applicable only when multiparty is Yes |
| `payment_option` | Please select option for payment | select | Req | Only Processing Fees / Provisional Estimate alongwith Processing Fees |

Route-only business fields in the `businesses` table (not on the form):
`is_establishing_ev_station`, `station_facility_type` (public / semi_public /
private / captive), `has_existing_electricity_connection`,
`new_dedicated_connection_required`, `existing_connection_notes`,
`proposed_charger_count` (overview only, never converted to load),
`charger_configuration_note`. Collected in the **Route context** card.

## Declaration (2 fields)

| Key | Label | Type | Req | Notes |
| --- | --- | --- | --- | --- |
| `declaration_accepted` | I / we agree to the terms and conditions and the official declaration | declaration | Req | **Only** accepted via the human-only endpoint `POST /api/businesses/{id}/declaration/accept` (`confirmed_by_user=true`). Tools cannot set it. |
| `declaration_place` | Place | text | Req | Recorded with the acceptance timestamp |

## Derived application data

`collect_application_data()` merges business fields, site fields and charger
rows into one canonical 40-key dictionary used by validation, draft and
readiness. Boolean fields distinguish `false` (answered No) from `null`
(unknown, shown as `TO_BE_CONFIRMED`).

## Validation summary (`validation.py`)

- **Missing required fields** are listed with key, label, section, voice
  question and source ID.
- **Option errors:** a non-empty select value not in the official list.
- **Format checks:** email regex, mobile/phone digits, pincode `^[1-9][0-9]{5}$`,
  optional GST regex, numeric ranges (load/demand > 0, operation hours 0–24,
  minutes 0–59), max lengths where the official form applies them.
- **Chargers:** valid type, no duplicates, positive whole-number quantity,
  description required for "Other type Charger".
- **Conditional fields:** `multiparty_group` and `primary_consumer_number` are
  applicable only when `multiparty_secondary_consumers` is true; they are not
  counted as missing otherwise. The profile clears them when the answer is not
  Yes.
- **Technical confirmations:** `requested_load` and `contract_demand` always
  produce a technical confirmation item; D-1 timing is added in the readiness
  technical list.
- **Source availability:** missing or invalid fields whose source is
  unavailable/outdated are tagged `verification_required` and listed under
  `unverified_requirements`, setting `needs_official_confirmation`.

## Mapping to the UI

| UI area | Fields shown |
| --- | --- |
| Route context card | business name/type, route facts, charger count note |
| Profile → Applicant | Applicant details |
| Profile → Connection | Electricity connection details |
| Profile → Site & occupancy | Route site facts + site details (state and site fields) |
| Profile → Station & chargers | Charging station details |
| Profile → Declaration | Official declaration paragraphs, manual acceptance, place |
| Draft preview | All fields grouped by section, with source IDs |
| Readiness mandatory fields | All applicable required fields with filled/missing status |
