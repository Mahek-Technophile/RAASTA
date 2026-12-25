"""Official source registry seed data.

Last verified date reflects the live pages/PDFs inspected for this build. Values
that cannot be verified are not filled in; the UI shows "Needs official
confirmation".
"""
from __future__ import annotations

from app.regulatory.constants import (
    LAST_VERIFIED_DATE,
    MERC_TARIFF_ORDER_URL,
    MOP_GUIDELINES_URL,
    OFFICIAL_APPLICATION_URL,
    OFFICIAL_CHECKLIST_URL,
)

SOURCE_SEED: list[dict] = [
    {
        "id": "SRC-MSEDCL-EVCS-FORM",
        "title": "New Connection Request Electric Vehicle Charging Station — application form",
        "authority": "Maharashtra State Electricity Distribution Co. Ltd. (MSEDCL / Mahavitaran)",
        "official_url": OFFICIAL_APPLICATION_URL,
        "document_type": "Official web application form",
        "publication_date": None,
        "effective_date": None,
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "Application Details; Requested Load / Contract Demand / Supply Type; Address at which supply is required; Other Details; Declaration; OTP verification",
        "supports_summary": (
            "Source of truth for the MSEDCL EVCS new-connection application fields, "
            "dropdown options, required markers, the official declaration and the "
            "manual OTP-based submission handoff."
        ),
        "version_notes": (
            "Live WSS form inspected on the last verified date. MSEDCL can change fields "
            "or options. Re-check the live form before submission; do not treat this "
            "schema as a frozen legal copy."
        ),
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
    {
        "id": "SRC-MSEDCL-EVCS-DOCS",
        "title": "A-1 Form for Electric Vehicle Charging Station Required Documents",
        "authority": "Maharashtra State Electricity Distribution Co. Ltd. (MSEDCL / Mahavitaran)",
        "official_url": OFFICIAL_CHECKLIST_URL,
        "document_type": "Official document checklist (PDF)",
        "publication_date": "2021-07-15",
        "effective_date": None,
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "Items 1–4: Occupancy/Ownership; Identity Proof; D-1 form test report; Undertaking on Rs 200 stamp paper",
        "supports_summary": (
            "Defines the four EVCS document categories: occupancy/ownership proof "
            "(Form 8 / Form 7-12 / Tax / Lease issued by local competent authority); "
            "any one accepted identity proof; D-1 premises test report from a "
            "Government-authorised contractor to be submitted before release of the "
            "connection; and an undertaking on Rs 200 stamp paper for using the supply "
            "only for EV charging."
        ),
        "version_notes": (
            "PDF is still linked from the live EVCS application form (checked on the "
            "last verified date). The PDF carries a 2021 date. Confirm the current "
            "checklist with MSEDCL before submission."
        ),
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
    {
        "id": "SRC-MOP-EVCI-2024",
        "title": "Guidelines for Installation and Operation of Electric Vehicle Charging Infrastructure-2024",
        "authority": "Ministry of Power, Government of India",
        "official_url": MOP_GUIDELINES_URL,
        "document_type": "Central Government guidelines (PDF)",
        "publication_date": "2024-09-17",
        "effective_date": "2024-09-17",
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "General Requirements; electricity connection provisions; tariff and de-licensing",
        "supports_summary": (
            "States that setting up and operating EV charging stations is a de-licensed "
            "activity and that charge point operators may apply for an electricity "
            "connection for their EV charging stations. This does not remove the need "
            "for the separate distribution licensee connection process, technical and "
            "safety requirements, or other applicable permissions."
        ),
        "version_notes": (
            "Issued on 17 September 2024; supersedes earlier Ministry of Power EV "
            "charging guidelines. The PDF is hosted on the official BEE EV Yatra portal."
        ),
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
    {
        "id": "SRC-MERC-MYT-2025",
        "title": "MSEDCL Multi Year Tariff Order — Case No. 75 of 2025 (post-remand tariff schedule)",
        "authority": "Maharashtra Electricity Regulatory Commission (MERC) / MSEDCL",
        "official_url": MERC_TARIFF_ORDER_URL,
        "document_type": "MERC tariff order (PDF)",
        "publication_date": "2026-03-27",
        "effective_date": "2026-04-01",
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "LT VIII — Electric Vehicle Charging Station; HT IX — Electric Vehicle Charging Station; applicability notes",
        "supports_summary": (
            "Shows that MSEDCL has separate LT and HT tariff categories for Electric "
            "Vehicle Charging Stations. RAASTA uses this only to show that a dedicated "
            "EV charging category exists and that the correct category, supply type and "
            "load must be confirmed with MSEDCL. RAASTA does not calculate bills or "
            "recommend a tariff."
        ),
        "version_notes": (
            "Latest tariff order listed on the MSEDCL Tariff Details page when verified. "
            "Tariff values change by financial year; check the live MSEDCL tariff page "
            "before making a commercial decision."
        ),
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
    {
        "id": "SRC-MSEDCL-TARIFF-PAGE",
        "title": "MSEDCL Tariff Details",
        "authority": "Maharashtra State Electricity Distribution Co. Ltd. (MSEDCL / Mahavitaran)",
        "official_url": "https://www.mahadiscom.in/en/consumer/tariff-details",
        "document_type": "Official regulator/utility webpage",
        "publication_date": None,
        "effective_date": None,
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "MSEDCL Tariff Documents list",
        "supports_summary": (
            "Index of current MSEDCL tariff orders. Used to direct the applicant to the "
            "latest tariff documents because tariff values and category names can change."
        ),
        "version_notes": "Live index page; verify the newest order before relying on any tariff value.",
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
    {
        "id": "SRC-SARVAM-WEB-SDK",
        "title": "Sarvam Voice Agents — Web SDK (TypeScript)",
        "authority": "Sarvam AI",
        "official_url": "https://docs.sarvam.ai/voice-agents/deploy/sdks/web",
        "document_type": "Technical documentation",
        "publication_date": None,
        "effective_date": None,
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "Install; Start a voice session; Callbacks; BrowserAudioInterface; Troubleshooting (backend proxy warning)",
        "supports_summary": (
            "Defines the browser integration used by RAASTA: @sarvam/voice-agents-sdk/browser, "
            "ConversationAgent, BrowserAudioInterface and InteractionType.CALL, with a "
            "backend proxy that adds the Sarvam API key server-side."
        ),
        "version_notes": "SDK package inspected at version 0.0.42 during the build; use the current official docs when installing.",
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
    {
        "id": "SRC-SARVAM-HTTP-TOOL",
        "title": "Call your APIs from a voice agent with the API tool",
        "authority": "Sarvam AI",
        "official_url": "https://docs.sarvam.ai/voice-agents/build/tools/https-tool",
        "document_type": "Technical documentation",
        "publication_date": None,
        "effective_date": None,
        "last_verified_date": LAST_VERIFIED_DATE,
        "relevant_section": "Authoring an API tool; Authentication; Call-context variables; Network access",
        "supports_summary": (
            "Defines how RAASTA's backend HTTP tools are registered on the Sarvam agent, "
            "authenticated with a workspace secret and invoked during a voice session."
        ),
        "version_notes": "Sarvam documents bearer, api_key and basic auth for HTTP tools. RAASTA uses a header-based shared secret configured as an api_key auth header.",
        "confidence": "HIGH",
        "status": "VERIFIED_LIVE",
        "is_available": True,
    },
]


def source_map() -> dict[str, dict]:
    return {item["id"]: item for item in SOURCE_SEED}
