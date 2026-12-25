"""MSEDCL EVCS document checklist.

The D-1 test report is a pre-release requirement, not a precondition for
drafting the application. The official checklist says it is "to be submitted
before the release of connection".
"""
from __future__ import annotations

from app.regulatory.constants import OFFICIAL_CHECKLIST_URL

DOC_SOURCE = "SRC-MSEDCL-EVCS-DOCS"

DOCUMENT_REQUIREMENTS: list[dict] = [
    {
        "code": "OCCUPANCY_PROOF",
        "title": "Occupancy / ownership proof",
        "short_title": "Occupancy proof",
        "stage": "APPLICATION",
        "stage_label": "Application document",
        "required_for_application": True,
        "required_for_release": True,
        "accepted_examples": [
            "Form 8",
            "Form 7/12",
            "Tax document",
            "Lease issued by the local competent authority",
        ],
        "description": "Proof of occupancy or ownership of the premises. The official checklist lists Form 8, Form 7/12, a tax document, or a lease issued by the local competent authority.",
        "help": "A lease is one accepted example. RAASTA can read it and extract fields, but it does not certify that the lease is legally valid or issued by the competent authority.",
        "source_id": DOC_SOURCE,
        "question": "Please upload one occupancy or ownership proof: Form 8, Form 7/12, a tax document, or a lease issued by the local competent authority.",
        "official_url": OFFICIAL_CHECKLIST_URL,
        "sort_order": 1,
    },
    {
        "code": "IDENTITY_PROOF",
        "title": "Identity proof (any one accepted option)",
        "short_title": "Identity proof",
        "stage": "APPLICATION",
        "stage_label": "Application document",
        "required_for_application": True,
        "required_for_release": True,
        "accepted_examples": [
            "Collector / Government-authorised photo ID",
            "Aadhaar",
            "PAN",
            "Driving licence",
            "Passport",
        ],
        "description": "Any one of the identity proofs listed by MSEDCL: Collector/Government-authorised photo ID, Aadhaar, PAN, driving licence or passport.",
        "help": "For the demo, upload a synthetic sample. Never upload a real identity document unless you are ready to store it locally.",
        "source_id": DOC_SOURCE,
        "question": "Please upload any one accepted identity proof: Collector or Government-authorised photo ID, Aadhaar, PAN, driving licence or passport.",
        "official_url": OFFICIAL_CHECKLIST_URL,
        "sort_order": 2,
    },
    {
        "code": "D1_TEST_REPORT",
        "title": "D-1 test report",
        "short_title": "D-1 test report",
        "stage": "BEFORE_CONNECTION_RELEASE",
        "stage_label": "Before connection release",
        "required_for_application": False,
        "required_for_release": True,
        "accepted_examples": [
            "D-1 form test report of the consumer's premises from a Government-authorised contractor",
        ],
        "description": "Test of the consumer's premises from a Government-authorised contractor. The official checklist says it must be submitted before release of the connection.",
        "help": "This is not shown as a precondition for drafting the application. It is needed before release of the connection according to the official checklist. Confirm timing with MSEDCL.",
        "source_id": DOC_SOURCE,
        "question": "The D-1 test report from a Government-authorised contractor is listed as required before release of the connection. Do you already have it?",
        "official_url": OFFICIAL_CHECKLIST_URL,
        "sort_order": 3,
    },
    {
        "code": "UNDERTAKING",
        "title": "Undertaking on Rs 200 stamp paper",
        "short_title": "Undertaking",
        "stage": "APPLICATION",
        "stage_label": "Application document",
        "required_for_application": True,
        "required_for_release": True,
        "accepted_examples": [
            "Undertaking on Rs 200 stamp paper for using the electricity supply only for EV charging",
        ],
        "description": "Undertaking on Rs 200 stamp paper for using the electricity supply only for EV charging, as described in the MSEDCL checklist.",
        "help": "The checklist also refers to consequences under sections 126 and 135 of the Electricity Act 2003 for misuse. RAASTA does not add any other mandatory documents without an official source.",
        "source_id": DOC_SOURCE,
        "question": "Please prepare the undertaking on Rs 200 stamp paper for using the electricity supply only for EV charging, and confirm the stamp paper requirement with MSEDCL.",
        "official_url": OFFICIAL_CHECKLIST_URL,
        "sort_order": 4,
    },
]

DOC_REQUIREMENT_BY_CODE = {item["code"]: item for item in DOCUMENT_REQUIREMENTS}
DOC_REQ_BY_CODE = DOC_REQUIREMENT_BY_CODE

DOC_TYPE_LABELS = {
    "LEASE": "Lease / rent document",
    "FORM_8": "Form 8 (mutation / occupancy record)",
    "FORM_7_12": "Form 7/12 (record of rights)",
    "TAX_DOCUMENT": "Property tax document",
    "GOVT_PHOTO_ID": "Government-authorised photo ID",
    "AADHAAR": "Aadhaar",
    "PAN": "PAN card",
    "DRIVING_LICENCE": "Driving licence",
    "PASSPORT": "Passport",
    "D1_TEST_REPORT": "D-1 test report",
    "UNDERTAKING": "EV charging use undertaking",
    "UNKNOWN": "Unclassified document",
}

DOC_TYPE_TO_REQUIREMENT = {
    "LEASE": "OCCUPANCY_PROOF",
    "FORM_8": "OCCUPANCY_PROOF",
    "FORM_7_12": "OCCUPANCY_PROOF",
    "TAX_DOCUMENT": "OCCUPANCY_PROOF",
    "GOVT_PHOTO_ID": "IDENTITY_PROOF",
    "AADHAAR": "IDENTITY_PROOF",
    "PAN": "IDENTITY_PROOF",
    "DRIVING_LICENCE": "IDENTITY_PROOF",
    "PASSPORT": "IDENTITY_PROOF",
    "D1_TEST_REPORT": "D1_TEST_REPORT",
    "UNDERTAKING": "UNDERTAKING",
}

IDENTITY_DOC_TYPES = {"GOVT_PHOTO_ID", "AADHAAR", "PAN", "DRIVING_LICENCE", "PASSPORT"}
OCCUPANCY_DOC_TYPES = {"LEASE", "FORM_8", "FORM_7_12", "TAX_DOCUMENT"}


def get_document_requirements() -> list[dict]:
    return [dict(item) for item in DOCUMENT_REQUIREMENTS]
