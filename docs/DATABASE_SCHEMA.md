# Database Schema

SQLAlchemy 2 models are defined in `backend/app/models/entities.py`; the engine
and session are in `backend/app/database/session.py` and base in
`backend/app/database/base.py`.

## Engine and bootstrap

- **Default (zero setup):** SQLite at `backend/data/raasta.db`.
  `DATABASE_URL` blank -> `sqlite:///<backend>/data/raasta.db`.
- **PostgreSQL (optional):** set
  `DATABASE_URL=postgresql+psycopg://raasta:raasta_demo_password@127.0.0.1:5432/raasta`
  with the included `docker-compose.yml`. `psycopg[binary]` is in
  `requirements.txt`.
- **Initialisation:** `init_db()` runs during the FastAPI lifespan:
  1. `Base.metadata.create_all(bind=engine)` creates missing tables.
  2. `seed_reference_data()` upserts 7 `regulatory_sources`, 40 FIELD rules and
     4 DOCUMENT rules in `requirement_rules`. Runtime edits to a source's
     `status` and `is_available` are preserved across restarts; descriptive
     fields are refreshed.
- There is **no migration tool** wired (no Alembic). For schema changes in a
  real deployment, add migrations or recreate the local SQLite file.

Uploads live in `backend/data/uploads` (or `UPLOAD_DIR`), not in the database.

## Entity relationship overview

```text
user_sessions 1---0..1 businesses 1---0..1 sites 1---* chargers
                         | 1---* documents 1---* extracted_document_fields
                         | 1---* readiness_cases
                         | 1---* application_drafts
user_sessions 1---* conversation_transcripts
audit_events (standalone log; optional session_id)
regulatory_sources 1---* requirement_rules (source_id FK)
```

All primary keys are UUID strings (`String(36)`) except reference tables
(`regulatory_sources.id` string ID, `requirement_rules.id` like `FIELD-email`).
Timestamps are timezone-aware-ish UTC values; serializers normalise naive
datetimes with `_as_utc` helpers.

## Tables

### `user_sessions`
| Column | Type | Notes |
| --- | --- | --- |
| id | String(36) PK | Session UUID |
| user_identifier | String(120) | `local-user` or `demo-voltforge` etc. |
| mode | String(20) | `text`, `voice`, `demo` |
| language | String(30) | `en`, `hi`, `mr`, `hinglish`, `marathi-english` |
| status | String(20) | default `active` |
| context | JSON | `pending_field`, `is_demo`, language state |
| created_at, updated_at, last_active_at | DateTime | |

Relationships: one `business` (cascade delete), many `conversation_transcripts`.

### `businesses`
One row per workspace/business; holds the applicant, connection and station
form fields plus route facts.

Key columns:
- identity: `id`, `session_id` (FK unique), `is_synthetic`, `name`,
  `business_type`, `entity_type`, `description`
- route facts: `is_establishing_ev_station`, `station_facility_type`,
  `has_existing_electricity_connection`, `new_dedicated_connection_required`,
  `existing_connection_notes`, `proposed_charger_count`,
  `charger_configuration_note`
- applicant: `salutation`, `first_name`, `middle_name`, `last_name`,
  `consumer_full_name`, `email`, `mobile`, `phone`, `application_date`,
  `aadhaar_number`, `gst_number`
- connection: `consumer_category`, `supply_type`, `requested_load`,
  `load_unit`, `contract_demand`, `contract_demand_unit`,
  `nearest_consumer_number`
- station: `vehicle_types` (JSON list), `multiparty_secondary_consumers`,
  `multiparty_group`, `primary_consumer_number`, `payment_option`
- declaration: `declaration_accepted` (default false), `declaration_accepted_at`,
  `declaration_place`
- pointers: `latest_case_id`, `latest_application_id`
- timestamps: `created_at`, `updated_at`

Unknown values are `NULL`. Demo seed rows are `is_synthetic=true`.

### `sites`
One row per business (`business_id` FK unique).

- address: `plot_flat_survey_house_building`, `society_name`,
  `street_landmark`, `village`, `taluka`, `district`, `state`, `pincode`,
  `highway_milestone`
- route/occupancy facts: `ownership_details`, `occupancy_type`,
  `occupancy_notes`, `jurisdiction_confirmed`, `jurisdiction_notes`
- station operation: `operation_timings_hours`, `operation_timings_minutes`,
  `mode_of_payment`, `advance_booking_available`, `manned_unmanned`
- timestamps

Relationships: `business`, many `chargers`.

### `chargers`
| Column | Type | Notes |
| --- | --- | --- |
| id | String(36) PK | |
| site_id | FK sites.id | indexed, cascade |
| charger_type | String(60) | one of the official form options |
| quantity | Integer nullable | positive whole number when valid |
| other_description | String(200) | required for "Other type Charger" |
| notes | Text | |
| created_at, updated_at | DateTime | |

### `regulatory_sources`
| Column | Type | Notes |
| --- | --- | --- |
| id | String(80) PK | e.g. `SRC-MSEDCL-EVCS-FORM` |
| title, authority | String | |
| official_url | String(600) | |
| document_type | String(80) | |
| publication_date, effective_date | String(40) nullable | |
| last_verified_date | String(40) | 2026-12-24 for this build |
| relevant_section | String(300) | |
| supports_summary, version_notes | Text | |
| confidence | String(40) | HIGH for all current entries |
| status | String(40) | `VERIFIED_LIVE` etc.; unavailable statuses: `UNAVAILABLE`, `OUTDATED`, `NEEDS_VERIFICATION`, `SUPERSEDED` |
| is_available | Boolean | false marks the source unavailable |
| created_at, updated_at | DateTime | |

### `requirement_rules`
Rules seeded from the field schema and document requirements.

| Column | Notes |
| --- | --- |
| id (PK, e.g. `FIELD-email`, `DOC-UNDERTAKING`), code (unique) | |
| rule_type | `FIELD` or `DOCUMENT` |
| route_code | `MSEDCL_EVCS_NEW_CONNECTION` |
| field_key | nullable; form key for FIELD rules |
| label, description, question | |
| required, technical_confirmation, active | booleans |
| stage | `APPLICATION` or `BEFORE_CONNECTION_RELEASE` |
| category | section uppercase or `DOCUMENT` |
| source_id | FK `regulatory_sources.id` |
| sort_order | display/order value |

### `readiness_cases`
| Column | Type | Notes |
| --- | --- | --- |
| id | String(36) PK | case UUID (not an official ID) |
| business_id | FK businesses.id | indexed |
| route_code | String(60) | |
| route_outcome | String(40) nullable | |
| readiness_status | String(40) nullable | latest evaluated status |
| facts | JSON | facts snapshot when evaluated |
| evaluation | JSON | `{route: {...}, readiness: {...}}` full stored bundle |
| created_at, updated_at | DateTime | |

`business.latest_case_id` points at the current case. `evaluate_readiness`
updates it; `GET /api/readiness/{case_id}/report` returns `evaluation.readiness`.

### `documents`
| Column | Notes |
| --- | --- |
| id (UUID PK), business_id (FK, indexed) | |
| requirement_code | `OCCUPANCY_PROOF`, `IDENTITY_PROOF`, `D1_TEST_REPORT`, `UNDERTAKING`, or null for unassigned |
| requirement_stage | `APPLICATION` / `BEFORE_CONNECTION_RELEASE` |
| original_filename, safe_filename (unique) | |
| storage_path, content_type, file_size, sha256 | |
| status | `UPLOADED`, `EXTRACTED_NEEDS_CONFIRMATION`, `MATCHED_NEEDS_HUMAN_REVIEW` |
| doc_type, classification_confidence | classifier result |
| readability_score, readability_label | |
| page_count, ocr_engine | `PyMuPDF`, `RapidOCR`, `pytesseract`, etc. |
| extracted_text_excerpt | sanitised, truncated excerpt for review |
| prompt_injection_flags | JSON list of `{code, label, handling, matched_excerpt}` |
| extraction_notes | JSON list of strings |
| validation_result | JSON `{validated_at, confirmed_field_keys, mismatches, warnings, prompt_injection_flags, authenticity_note, status, status_label, is_verified, human_review_required}` |
| is_synthetic | boolean |
| created_at, updated_at | |

There is no `is_verified` column: `is_verified` is always serialized as `false`.

### `extracted_document_fields`
| Column | Notes |
| --- | --- |
| id (UUID PK), document_id (FK, indexed) | |
| field_key | e.g. `holder_name`, `address`, `pincode`, document-specific keys |
| label | display label |
| value | Text nullable; verbatim extracted/corrected value |
| confidence | Float 0–1 |
| confirmed | Boolean, default false; only user confirmation sets true |
| source_snippet | Text nullable; short excerpt around the value |
| created_at | DateTime |

### `application_drafts`
| Column | Notes |
| --- | --- |
| id (UUID PK), business_id (FK, indexed), case_id (UUID string nullable) | |
| version | Integer, increments when content changes |
| status | always `DRAFT_ONLY` |
| banner | `DRAFT ONLY — NOT SUBMITTED TO MSEDCL` |
| data | JSON canonical 40-key field data |
| missing_fields, errors, warnings, technical_confirmations | JSON lists from validation |
| source_map | JSON per-field source mapping |
| completeness | JSON completeness summary |
| content_hash | SHA-256 of data + declaration state; drives reuse/versioning |
| generated_at, created_at, updated_at | DateTime |

No `submitted` flag, no official application ID column: submission is out of
scope by design.

### `conversation_transcripts`
| Column | Notes |
| --- | --- |
| id (UUID PK), session_id (FK, indexed) | |
| role | `user`, `bot`, `system` |
| content | Text |
| language | language code |
| interaction_id | Sarvam interaction ID when from live voice |
| source | `text_guide`, `sarvam_voice`, `text_fallback`, etc. |
| created_at | DateTime |

### `audit_events`
| Column | Notes |
| --- | --- |
| id (UUID PK), session_id (nullable, indexed) | |
| entity_type, entity_id | e.g. `document`, `application_draft`, `readiness_case`, `sarvam_tool` |
| event_type | `demo_session_created`, `document_uploaded`, `document_extracted`, `document_validated`, `draft_generated`, `draft_updated`, `readiness_evaluated`, `tool_called`, `tool_idempotency`, ... |
| detail | JSON; never raw document text or secrets |
| created_at | DateTime |

## Reset and backup

- Reset local demo data: stop backend, delete `backend/data/raasta.db` and the
  files in `backend/data/uploads`, restart backend. Tables and reference data
  are recreated automatically.
- The JSON snapshots in `data/` are not read at runtime; they document the
  seeded reference data and the synthetic demo scenario.
