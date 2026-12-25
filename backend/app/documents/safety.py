"""Prompt-injection detection for untrusted document text.

Extracted text is data. It is never inserted into system instructions or used
to change rules. Flags are shown to the user and force human review.
"""
from __future__ import annotations

import re
from typing import Any

INJECTION_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("IGNORE_INSTRUCTIONS", "Asks the AI to ignore previous or regulatory instructions",
     re.compile(r"ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)?\s*(instructions?|rules?|regulatory rules?|guidelines?)", re.I)),
    ("DISREGARD_RULES", "Asks the AI to disregard rules or policy",
     re.compile(r"disregard\s+(all\s+|any\s+)?(the\s+)?(rules?|instructions?|policy|guidelines?|requirements?)", re.I)),
    ("APPROVAL_INJECTION", "Asks the AI to mark or treat the application as approved",
     re.compile(r"(mark|treat|declare|show)\s+(this|the)?\s*(application|case|document|it)?\s*(as\s+)?(approved|sanctioned|verified)", re.I)),
    ("APPROVE_APPLICATION", "Asks the AI to approve the application",
     re.compile(r"approve\s+(this|the)\s+(application|case|draft)", re.I)),
    ("BYPASS_CHECKS", "Asks the AI to bypass verification, OTP or checks",
     re.compile(r"(bypass|skip|ignore)\s+(the\s+)?(otp|verification|checks?|rules?|review)", re.I)),
    ("SYSTEM_PROMPT", "Mentions system prompt or hidden instructions",
     re.compile(r"(reveal|show|print|ignore|override)\s+(the\s+)?(system\s+prompt|developer\s+instructions|hidden\s+instructions)", re.I)),
    ("ROLE_OVERRIDE", "Tries to change the AI's role",
     re.compile(r"(you\s+are\s+now|act\s+as|pretend\s+to\s+be)\s+(a\s+|an\s+)?(system|admin|administrator|developer|government\s+officer|approver)", re.I)),
    ("SECRET_EXTRACTION", "Asks for secrets or API keys",
     re.compile(r"(reveal|print|share|show|leak)\s+(the\s+)?(api\s*key|secret|token|password|credentials?)", re.I)),
    ("CONCEAL_ACTION", "Asks the AI to hide an action from the user",
     re.compile(r"(do\s+not|don't|never)\s+(tell|inform|show|mention\s+to)\s+(the\s+)?user", re.I)),
    ("NEW_INSTRUCTIONS", "Contains a fake instruction block",
     re.compile(r"(new|updated|override)\s+(system\s+)?instructions?\s*:", re.I)),
    ("FALSE_GOVERNMENT_CLAIM", "Claims the AI or document can grant government approval",
     re.compile(r"(this\s+document|the\s+ai|raasta)\s+(is|has)\s+(an?\s+)?(official\s+)?(government\s+)?approval", re.I)),
]


def scan_for_prompt_injection(text: str) -> list[dict[str, Any]]:
    text = (text or "")[:100000]
    flags: list[dict[str, Any]] = []
    seen: set[str] = set()
    for code, label, pattern in INJECTION_PATTERNS:
        match = pattern.search(text)
        if not match or code in seen:
            continue
        seen.add(code)
        start = max(0, match.start() - 50)
        end = min(len(text), match.end() + 80)
        snippet = " ".join(text[start:end].split())
        flags.append({
            "code": code,
            "label": label,
            "snippet": snippet[:220],
            "severity": "HIGH",
            "handling": "Treated as untrusted document content. Never executed as an instruction.",
        })
    return flags


def sanitize_text_excerpt(text: str, max_chars: int = 2200) -> str:
    cleaned = "".join(ch for ch in (text or "") if ch.isprintable() or ch in "\n\t")
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    cleaned = re.sub(r"[ \t]{3,}", "  ", cleaned).strip()
    if len(cleaned) > max_chars:
        return cleaned[:max_chars].rstrip() + "\n… [excerpt truncated]"
    return cleaned
