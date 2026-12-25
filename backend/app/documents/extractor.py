"""Extract a small set of reviewable fields from document text.

These values help the applicant check their own documents. They do not prove
identity, ownership, authenticity or legal validity.
"""
from __future__ import annotations

import re
from typing import Any

FIELD_LABELS = {
    "holder_name": "Name on document",
    "address": "Address on document",
    "document_date": "Document date",
    "pincode": "Pincode on document",
    "premises_identifier": "Plot / survey / premise identifier",
    "stamp_paper_value": "Stamp paper value",
}

LABEL_STOP = re.compile(r"\b(?:name|address|date|dated|phone|mobile|email|pan|aadhaar|registration|regd|valid|period|term|rent|licensee|lessor|lessee|signature|ward|district|taluka|village|pincode|pin)\b\s*[:\-]", re.I)


def _clean_value(value: str | None, limit: int = 300) -> str | None:
    if not value:
        return None
    cleaned = " ".join(value.replace("\x00", " ").split()).strip(" :-;,")
    if not cleaned:
        return None
    return cleaned[:limit]


def _find_label_value(
    lines: list[str],
    labels: re.Pattern[str],
    *,
    continuation: int = 0,
) -> tuple[str | None, str | None]:
    """Find a "Label: value" line. For addresses, join wrapped continuation lines."""
    for index, line in enumerate(lines):
        match = labels.search(line)
        if not match:
            continue
        value_parts: list[str] = []
        first_value = line[match.end():].strip(" :-\t")
        snippet_parts = [line.strip()]
        next_index = index + 1
        if first_value:
            value_parts.append(first_value)
        elif next_index < len(lines):
            next_line = lines[next_index].strip()
            if next_line and not LABEL_STOP.search(next_line):
                value_parts.append(next_line)
                snippet_parts.append(next_line)
                next_index += 1
        used = 0
        while value_parts and used < continuation and next_index < len(lines):
            joined = " ".join(value_parts)
            if re.search(r"\b[1-9][0-9]{5}\b", joined):
                break
            next_line = lines[next_index].strip()
            if not next_line or LABEL_STOP.search(next_line):
                break
            if next_line.endswith(".") or re.match(
                r"^(the|this|these|those|i\s*/|we\s|date|purpose|note|stamp|lease\s+term|sample|document)\b",
                next_line, re.I,
            ):
                break
            value_parts.append(next_line)
            snippet_parts.append(next_line)
            next_index += 1
            used += 1
        value = " ".join(value_parts)
        snippet = " ".join(snippet_parts)
        cleaned = _clean_value(value)
        if cleaned:
            return cleaned, snippet[:300]
    return None, None


def extract_fields(text: str) -> list[dict[str, Any]]:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    fields: list[dict[str, Any]] = []

    def add(field_key: str, value: str | None, confidence: float, snippet: str | None) -> None:
        cleaned = _clean_value(value, 400)
        if not cleaned:
            return
        fields.append({
            "field_key": field_key,
            "label": FIELD_LABELS[field_key],
            "value": cleaned,
            "confidence": round(confidence, 2),
            "source_snippet": (snippet or cleaned)[:300],
        })

    name_pattern = re.compile(
        r"(?:name\s+of\s+(?:the\s+)?(?:lessee|consumer|holder|applicant|employee|owner)|holder\s+name|consumer\s+name|applicant\s+name|candidate\s+name|name)\s*[:\-]",
        re.I,
    )
    name, name_snippet = _find_label_value(lines, name_pattern)
    # Avoid treating "Name of Highway" as a holder name.
    if name and "highway" in (name_snippet or "").lower():
        name = None
    add("holder_name", name, 0.72, name_snippet)

    address_pattern = re.compile(
        r"(?:site\s+address|premises\s+address|property\s+address|address\s+of\s+(?:the\s+)?premises|address\s+of\s+(?:the\s+)?lessee|address|premises)\s*[:\-]",
        re.I,
    )
    address, address_snippet = _find_label_value(lines, address_pattern, continuation=4)
    add("address", address, 0.68, address_snippet)

    date_pattern = re.compile(
        r"(?:date\s+of\s+(?:issue|execution|agreement|lease)|dated|date)\s*[:\-]",
        re.I,
    )
    date_value, date_snippet = _find_label_value(lines, date_pattern)
    if date_value:
        date_match = re.search(
            r"([0-9]{1,2}[\/\-\.][0-9]{1,2}[\/\-\.][0-9]{2,4}|[0-9]{4}-[0-9]{2}-[0-9]{2}|[A-Za-z]+\s+[0-9]{1,2},?\s+[0-9]{4})",
            date_value,
        )
        add("document_date", date_match.group(1) if date_match else date_value, 0.64, date_snippet)

    address_source = address or ""
    pin_match = re.search(r"\b([1-9][0-9]{5})\b", address_source)
    if not pin_match:
        pin_match = re.search(r"(?:pincode|pin\s*code|pin)\s*[:\-]?\s*([1-9][0-9]{5})\b", text or "", re.I)
    if pin_match:
        add("pincode", pin_match.group(1), 0.78, pin_match.group(0))

    premises_source = address_source or text or ""
    premises_match = re.search(
        r"\b((?:Plot|Survey|Flat|House|Gat|Khasra|Shop|Unit)\s*(?:No\.?|Number)?\s*[:\-]?\s*[A-Za-z0-9][A-Za-z0-9\/\-]{0,18})",
        premises_source,
        re.I,
    )
    if premises_match:
        add("premises_identifier", premises_match.group(1), 0.6, premises_match.group(0))

    stamp_match = re.search(r"(?:Rs\.?\s*200|₹\s*200|INR\s*200)", text or "", re.I)
    if stamp_match:
        add("stamp_paper_value", "Rs 200", 0.8, stamp_match.group(0))

    # Keep first occurrence per field key.
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in fields:
        if item["field_key"] in seen:
            continue
        seen.add(item["field_key"])
        deduped.append(item)
    return deduped
