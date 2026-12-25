# Document Checklist

Source: `SRC-MSEDCL-EVCS-DOCS` — *A-1 Form for Electric Vehicle Charging
Station Required Documents* (MSEDCL PDF, linked from the live EVCS form).
Definitions: `backend/app/regulatory/checklist.py`; snapshot:
`data/fixtures/document_checklist.json`.

MSEDCL lists four document categories. RAASTA adds no other mandatory documents
without an official source.

| Code | Requirement | Stage | Needed for application | Needed for release | MSEDCL-accepted examples |
| --- | --- | --- | --- | --- | --- |
| `OCCUPANCY_PROOF` | Occupancy / ownership proof | `APPLICATION` | Yes | Yes | Form 8; Form 7/12; Tax document; Lease issued by the local competent authority |
| `IDENTITY_PROOF` | Identity proof (any one option) | `APPLICATION` | Yes | Yes | Collector / Government-authorised photo ID; Aadhaar; PAN; Driving licence; Passport |
| `D1_TEST_REPORT` | D-1 test report | `BEFORE_CONNECTION_RELEASE` | **No** | Yes | D-1 form test report of the consumer's premises from a Government-authorised contractor |
| `UNDERTAKING` | Undertaking on Rs 200 stamp paper | `APPLICATION` | Yes | Yes | Undertaking on Rs 200 stamp paper for using the electricity supply only for EV charging |

Notes carried in the product:

- **D-1 timing.** The official checklist says the D-1 report is "to be submitted
  before the release of the connection". RAASTA therefore tracks it as
  `BEFORE_CONNECTION_RELEASE`: it does **not** block draft generation or a
  `READY_FOR_HUMAN_REVIEW` pack, but it appears in
  `pre_release_documents_pending` and in the readiness actions with priority
  `PRE_RELEASE`. Confirm timing with MSEDCL.
- **Lease.** A lease issued by the local competent authority is one accepted
  occupancy example. RAASTA can read a lease and extract fields, but does not
  certify that it is legally valid or issued by the competent authority.
- **Undertaking.** The checklist refers to consequences under sections 126 and
  135 of the Electricity Act 2003 for misuse. The Rs 200 stamp paper requirement
  is shown from the checklist; confirm the current requirement with MSEDCL.
- **Identity.** Never seeded or requested in the demo. Synthetic identity
  samples are watermarked "NOT VALID FOR ANY OFFICIAL PURPOSE".

## Document states

```text
NOT_UPLOADED
   |
   v  upload (validated PDF/JPG/PNG)
UPLOADED
   |
   v  extract (text layer or OCR)
EXTRACTED_NEEDS_CONFIRMATION
   |
   v  user confirms selected fields / corrections
MATCHED_NEEDS_HUMAN_REVIEW
```

- Every state is honest. `is_verified` is always `false`; there is no
  "verified", "approved" or "accepted by MSEDCL" state.
- "Matched" means the user confirmed extracted fields and no mismatch is
  currently detected. It still needs human review.
- A card can hold multiple uploaded copies; the best status determines the card
  status, and every copy remains reviewable.

## Upload safety

`documents/storage.py`:

- Accepts only `.pdf`, `.jpg`, `.jpeg`, `.png` (max 10 MB by default,
  configurable with `MAX_UPLOAD_MB`).
- Checks magic bytes (`%PDF-`, JPEG `FF D8 FF`, PNG signature) and consistency
  with extension and declared content type.
- Sanitises the original filename for display; stores the file under a random
  UUID name in `backend/data/uploads` (outside any web root, 0600 on POSIX).
- Rejects empty files, mismatched content types and path traversal.
- Records SHA-256, size, content type and page count.

## Extraction pipeline

1. **PDF text layer first** with PyMuPDF; if the text layer is usable it is used
   directly (`ocr_engine` shows the engine, e.g. PyMuPDF).
2. **OCR fallback** with RapidOCR (ONNX Runtime) for images/scans; optional
   `pytesseract` fallback if the Tesseract binary is installed (it is not
   required; the build environment did not have it).
3. **Readability score/label** is stored and shown to the user.
4. **Classification** into lease, Form 8, Form 7/12, tax document, government
   photo ID, Aadhaar, PAN, driving licence, passport, D-1 test report,
   undertaking or unknown, with a confidence value. A classification can assign
   or confirm the requirement code; uploads with no match stay unassigned and
   are shown in "Unassigned uploads".
5. **Field extraction** pulls checkable values (name, address, pincode, dates,
   document-specific fields) with confidence and a source snippet. Values are
   kept verbatim, including trailing periods, and wrapped address lines are
   joined. A label with no value is not guessed.
6. **Prompt-injection screening** (`documents/safety.py`) detects patterns such
   as "ignore previous instructions", "disregard rules", "mark as approved",
   "system prompt" and similar instruction-like text. Matches are stored as
   flags with a safe excerpt. The excerpt is escaped/sanitised before display.

If no readable text can be extracted, the document stays at `UPLOADED` and the
UI explains that extraction failed and suggests a clearer file or manual review.

## Field confirmation

- The user sees each extracted field, its confidence and a snippet.
- Selected fields are confirmed; unselected fields remain unconfirmed.
- The user can edit values before confirming. Corrections count as explicit
  confirmation of that field.
- The API requires at least one selected field or correction; `confirmed_fields:
  null` confirms all fields (used for convenience), `[]` is rejected.
- Confirmed fields are stored with `confirmed=true`.

## Mismatch checks

Recomputed at confirmation time **and again at readiness time** so later
profile edits are caught:

- **Name mismatch (`NAME_MISMATCH`):** confirmed document holder name vs
  `consumer_full_name` (or first/middle/last name), using normalised similarity;
  flagged below 0.6 when neither side contains `TO_BE_CONFIRMED`.
- **Pincode mismatch (`PINCODE_MISMATCH`):** site pincode vs document pincode.
- **Address mismatch (`ADDRESS_MISMATCH`):** confirmed document address vs the
  assembled site address when both have enough tokens; flagged below 0.5
  similarity.

Any mismatch adds a `mismatch` entry with application value and document value,
shows it in the Documents page and readiness report, and forces readiness to
`HUMAN_REVIEW_REQUIRED`. RAASTA never auto-resolves a mismatch.

## Prompt injection in a document

- Document text is **data, never instructions**. It is never inserted into
  system prompts or tool instructions.
- Flags are shown in red on the document card and in the readiness report, and
  the document/case is flagged for human review (readiness
  `HUMAN_REVIEW_REQUIRED`).
- A human review action is generated; status, route, fees and rules do not
  change.
- The same principle applies to text typed into the chat: messages matching
  prompt-injection patterns are refused and not executed.

## Synthetic sample documents

`POST /api/demo/sample-documents` (UI: **Create synthetic samples**) generates
watermarked PDFs with ReportLab and runs extraction:

| File | Requirement | Notes |
| --- | --- | --- |
| `synthetic_lease_sample.pdf` | `OCCUPANCY_PROOF` | Synthetic lease with lessee = business name, address from current profile |
| `synthetic_identity_proof_sample.pdf` | `IDENTITY_PROOF` | Synthetic government photo ID; clearly not valid |
| `synthetic_undertaking_sample.pdf` | `UNDERTAKING` | Synthetic undertaking text; not on stamp paper |
| `synthetic_d1_test_report_sample.pdf` | `D1_TEST_REPORT` | Only when `include_d1=true`; no test values |

Each is marked `is_synthetic=true`, `is_verified=false`, and carries the notice
"SYNTHETIC SAMPLE — NOT A REAL DOCUMENT". Generating samples after editing the
profile address uses the current address at generation time, so changing the
profile afterwards is a simple way to demonstrate a mismatch.

## Official checklist and links

- Checklist PDF: <https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf>
- Application form: <https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS>
