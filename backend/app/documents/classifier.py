"""Rule-based document classification. No network or LLM call is used."""
from __future__ import annotations

import re
from typing import Any

from app.regulatory.checklist import DOC_TYPE_LABELS, DOC_TYPE_TO_REQUIREMENT

# (doc_type, keywords, weights). First 600 characters are treated as the title
# area and get an extra boost.
CLASSIFICATION_RULES: list[tuple[str, list[tuple[str, float]]]] = [
    ("UNDERTAKING", [
        ("undertaking", 2.5), ("stamp paper", 2.0), ("rs 200", 1.5), ("rs. 200", 1.5),
        ("₹200", 1.5), ("only for electric vehicle charging", 2.5),
        ("only for ev charging", 2.0), ("section 126", 1.0), ("section 135", 1.0),
    ]),
    ("D1_TEST_REPORT", [
        ("d-1", 2.5), ("d1 test", 2.5), ("premises test report", 3.0),
        ("test report", 1.5), ("government authorised contractor", 1.5),
        ("government authorized contractor", 1.5), ("d-1 form", 2.0),
    ]),
    ("LEASE", [
        ("lease deed", 3.0), ("lease agreement", 3.0), ("rental agreement", 2.5),
        ("rent agreement", 2.5), ("lessor", 2.0), ("lessee", 2.0), ("lease", 1.6),
        ("monthly rent", 1.0), ("licensed premises", 0.6),
    ]),
    ("FORM_8", [("form 8", 2.8), ("form no. 8", 2.8), ("form no 8", 2.8), ("mutation", 1.2)]),
    ("FORM_7_12", [("7/12", 2.8), ("7-12", 2.0), ("satbara", 2.5), ("record of rights", 2.0), ("7/12 extract", 3.0)]),
    ("TAX_DOCUMENT", [("property tax", 2.6), ("tax receipt", 2.2), ("municipal tax", 2.2), ("tax bill", 1.8)]),
    ("PASSPORT", [("passport", 2.4), ("republic of india", 1.2), ("passport no", 2.0)]),
    ("DRIVING_LICENCE", [("driving licence", 2.8), ("driving license", 2.8), ("dl no", 1.8), ("transport department", 1.0)]),
    ("PAN", [("permanent account number", 3.0), ("pan card", 2.6), ("income tax department", 1.2), ("pan no", 1.5)]),
    ("AADHAAR", [("aadhaar", 2.8), ("uidai", 2.8), ("unique identification authority", 2.5), ("आधार", 1.5)]),
    ("GOVT_PHOTO_ID", [
        ("government photo id", 2.8), ("government authorised photo id", 2.8),
        ("collector", 1.2), ("election commission", 2.0), ("voter id", 2.4),
        ("photo identity card", 1.6),
    ]),
]


def classify_document(text: str) -> dict[str, Any]:
    lowered = (text or "").lower()
    header = lowered[:700]
    scores: list[tuple[float, str, list[str]]] = []
    for doc_type, keywords in CLASSIFICATION_RULES:
        score = 0.0
        matched: list[str] = []
        for keyword, weight in keywords:
            if keyword in lowered:
                count = min(2, lowered.count(keyword))
                boost = weight * (1.35 if keyword in header else 1.0)
                score += boost + (0.25 * (count - 1) if count > 1 else 0)
                matched.append(keyword)
        if score > 0:
            scores.append((score, doc_type, matched))
    if not scores:
        return {
            "doc_type": "UNKNOWN",
            "doc_type_label": DOC_TYPE_LABELS["UNKNOWN"],
            "confidence": 0.0,
            "requirement_code": None,
            "matched_keywords": [],
            "scores": [],
        }
    scores.sort(key=lambda item: (-item[0], item[1]))
    top_score, doc_type, matched = scores[0]
    second = scores[1][0] if len(scores) > 1 else 0.0
    # Confidence is a heuristic separation score, not an accuracy claim.
    confidence = round(min(0.98, max(0.25, top_score / (top_score + second + 2.0))), 2)
    return {
        "doc_type": doc_type,
        "doc_type_label": DOC_TYPE_LABELS.get(doc_type, doc_type),
        "confidence": confidence,
        "requirement_code": DOC_TYPE_TO_REQUIREMENT.get(doc_type),
        "matched_keywords": matched[:8],
        "scores": [{"doc_type": dt, "score": round(sc, 2)} for sc, dt, _ in scores[:4]],
    }
