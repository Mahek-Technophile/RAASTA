"""Conservative geography checks.

The engine never treats a city name alone as proof of MSEDCL jurisdiction. A
site in Maharashtra still needs an explicit confirmation that the exact site is
within MSEDCL's licensed distribution area (for example from a recent bill or
the nearest field office).
"""
from __future__ import annotations

MAHARASHTRA_DISTRICTS = {
    "ahmednagar", "akola", "amravati", "aurangabad", "beed", "bhandara", "buldhana",
    "chandrapur", "dhule", "gadchiroli", "gondia", "hingoli", "jalgaon", "jalna",
    "kolhapur", "latur", "mumbai city", "mumbai suburban", "nagpur", "nanded",
    "nandurbar", "nashik", "osmanabad", "palghar", "parbhani", "pune", "raigad",
    "ratnagiri", "sangli", "satara", "sindhudurg", "solapur", "thane", "wardha",
    "washim", "yavatmal",
}
# Chhatrapati Sambhajinagar is the renamed Aurangabad district. Accept it for
# user input without changing the official list of districts.
DISTRICT_ALIASES = {
    "chhatrapati sambhajinagar": "aurangabad",
    "sambhajinagar": "aurangabad",
    "dharashiv": "osmanabad",
    "pune city": "pune",
    "pimpri chinchwad": "pune",
    "pimpri-chinchwad": "pune",
}
NON_MSEDCL_DISTRICTS = {"mumbai city", "mumbai suburban"}
STATE_ALIASES = {
    "mh": "maharashtra",
    "maharashtra": "maharashtra",
    "maharashtra state": "maharashtra",
}


def normalize_state(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().lower().split())
    return STATE_ALIASES.get(cleaned, cleaned) if cleaned else None


def normalize_district(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().lower().replace(".", "").split())
    if not cleaned:
        return None
    return DISTRICT_ALIASES.get(cleaned, cleaned)


def is_known_maharashtra_district(district: str | None) -> bool:
    return normalize_district(district) in MAHARASHTRA_DISTRICTS
