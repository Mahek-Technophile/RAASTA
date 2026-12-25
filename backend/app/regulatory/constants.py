"""Shared regulatory constants. No values are invented here; every value maps
to a source in the registry."""
from __future__ import annotations

ROUTE_CODE = "MSEDCL_EVCS_NEW_CONNECTION"
ROUTE_TITLE = "MSEDCL — Electric Vehicle Charging Station New Connection"
ROUTE_SHORT_TITLE = "MSEDCL EVCS new connection"

OFFICIAL_APPLICATION_URL = (
    "https://wss.mahadiscom.in/wss/wss?Lang=English&uiActionName=getNewConnectionRequestEVCS"
)
OFFICIAL_CHECKLIST_URL = "https://wss.mahadiscom.in/wss/images/EVCS_required_documents-converted.pdf"
MOP_GUIDELINES_URL = (
    "https://evyatra.beeindia.gov.in/wp-content/uploads/2024/08/"
    "2024%20Guidelines_and_Standards_for_EVCI_dated_17_09_2024.pdf"
)
MERC_TARIFF_ORDER_URL = (
    "https://www.mahadiscom.in/wp-content/uploads/2026/07/"
    "Tariff-Order_Case-No.-75-of-2025-dated-25th-March-2026.pdf"
)
LAST_VERIFIED_DATE = "2026-12-24"

DRAFT_BANNER = "DRAFT ONLY — NOT SUBMITTED TO MSEDCL"
NOT_APPROVAL_DISCLAIMER = (
    "RAASTA is an independent preparation assistant. It is not MSEDCL or a government "
    "portal. This draft or readiness report is not an approval, licence, sanction, "
    "eligibility certificate or guarantee of connection. This is not government approval."
)
DEMO_BUSINESS_NAME = "VoltForge ChargePoint Pvt. Ltd."
TO_BE_CONFIRMED = "TO_BE_CONFIRMED"

ROUTE_OUTCOMES = {
    "EVCS_ROUTE_IDENTIFIED",
    "ACTION_REQUIRED",
    "NOT_THIS_ROUTE",
    "HUMAN_REVIEW_REQUIRED",
}
READINESS_STATUSES = {
    "READY_FOR_HUMAN_REVIEW",
    "ACTION_REQUIRED",
    "NOT_THIS_ROUTE",
    "HUMAN_REVIEW_REQUIRED",
}
DOCUMENT_STATUSES = {
    "NOT_UPLOADED",
    "UPLOADED",
    "EXTRACTED_NEEDS_CONFIRMATION",
    "MATCHED_NEEDS_HUMAN_REVIEW",
}
ROUTE_OUTCOME_LABELS = {
    "EVCS_ROUTE_IDENTIFIED": "MSEDCL EVCS route identified",
    "ACTION_REQUIRED": "More information required",
    "NOT_THIS_ROUTE": "This route does not apply",
    "HUMAN_REVIEW_REQUIRED": "Human review required",
}
READINESS_LABELS = {
    "READY_FOR_HUMAN_REVIEW": "Ready for human review — not an approval",
    "ACTION_REQUIRED": "Action required before human review",
    "NOT_THIS_ROUTE": "This route does not apply",
    "HUMAN_REVIEW_REQUIRED": "Human review required",
}
DOCUMENT_STATUS_LABELS = {
    "NOT_UPLOADED": "Not uploaded",
    "UPLOADED": "Uploaded — OCR not run",
    "EXTRACTED_NEEDS_CONFIRMATION": "Extracted — needs your confirmation",
    "MATCHED_NEEDS_HUMAN_REVIEW": "Matched — needs human review",
}

SOURCE_UNAVAILABLE_STATUSES = {"UNAVAILABLE", "OUTDATED", "NEEDS_VERIFICATION", "SUPERSEDED"}
