"""MSEDCL EVCS application field schema.

Derived from the live MSEDCL EVCS new-connection application form. Labels and
options follow the official form; RAASTA adds plain-language help only.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

FORM_SOURCE = "SRC-MSEDCL-EVCS-FORM"

SALUTATION_OPTIONS = ["Mr", "Mrs", "Ms", "M/S", "Smt", "MahaNet"]
CONSUMER_CATEGORY_OPTIONS = ["1-LT-SUPPLY", "2-HT-SUPPLY/EHV"]
SUPPLY_TYPE_OPTIONS = ["SINGLE-SINGLE PHASE", "THREE-THREE PHASE", "HT-HT SUPPLY"]
LOAD_UNIT_OPTIONS = ["KW", "HP"]
DEMAND_UNIT_OPTIONS = ["KVA"]
OWNERSHIP_DETAILS_OPTIONS = ["Public Charging Station", "Private Charging Station"]
PAYMENT_MODE_OPTIONS = ["Cash", "Debit / Credit Card", "Wallet", "UPI", "Net Banking"]
MANNED_OPTIONS = ["Manual", "Automatic", "Manual + Automatic"]
CHARGER_TYPE_OPTIONS = [
    "Combined Charging System CCS",
    "CHAdeMO",
    "Type-2 AC",
    "Bharat DC-001",
    "Bharat AC-001",
    "Other type Charger",
]
VEHICLE_TYPE_OPTIONS = ["2-Wheeler", "3-Wheeler", "4-Wheeler", "Bus", "Multi-Axle Vehicle"]
MULTIPARTY_GROUP_OPTIONS = ["LT Group", "HT Group"]
PAYMENT_OPTION_OPTIONS = [
    "Only Processing Fees",
    "Provisional Estimate alongwith Processing Fees",
]


def _field(
    key: str,
    label: str,
    section: str,
    *,
    required: bool = True,
    field_type: str = "text",
    options: list[str] | None = None,
    help_text: str | None = None,
    question: str | None = None,
    max_length: int | None = None,
    technical: bool = False,
    sensitive: bool = False,
    conditional_on: dict[str, Any] | None = None,
    placeholder: str | None = None,
) -> dict[str, Any]:
    return {
        "key": key,
        "label": label,
        "section": section,
        "section_label": SECTION_LABELS[section],
        "required": required,
        "type": field_type,
        "options": options or [],
        "help": help_text,
        "question": question or f"Please tell me {label.rstrip(': *').lower()}.",
        "max_length": max_length,
        "technical_confirmation": technical,
        "sensitive": sensitive,
        "conditional_on": conditional_on,
        "placeholder": placeholder,
        "source_id": FORM_SOURCE,
    }


SECTION_LABELS = {
    "applicant": "Applicant details",
    "connection": "Electricity connection details",
    "site": "Site address and ownership",
    "station": "Charging station details",
    "declaration": "Declaration",
}

FIELD_SPECS: list[dict[str, Any]] = [
    # Applicant details
    _field(
        "salutation", "First Name prefix / applicant type *", "applicant", field_type="select",
        options=SALUTATION_OPTIONS,
        help_text="The official form shows this dropdown beside First Name. For a company, M/S is listed as an option.",
        question="On the MSEDCL form, should the applicant name start with Mr, Mrs, Ms, M/S, Smt or MahaNet?",
    ),
    _field(
        "first_name", "First Name *", "applicant", max_length=80,
        help_text="Enter the authorised applicant's first name. For a company application, use the name the form expects and check the live form.",
        question="What is the applicant's first name?",
    ),
    _field("middle_name", "Middle Name", "applicant", required=False, max_length=80,
           question="What is the applicant's middle name, if any?"),
    _field("last_name", "Last Name", "applicant", required=False, max_length=80,
           question="What is the applicant's last name?"),
    _field(
        "consumer_full_name", "Consumer Full Name *", "applicant", max_length=50,
        help_text="Maximum 50 characters on the official form. Use the full legal name that should appear on the connection record.",
        question="What full consumer name should appear on the MSEDCL record?",
    ),
    _field("email", "Email *", "applicant", field_type="email", max_length=160,
           help_text="MSEDCL says all further communication about the application goes to this email and mobile number.",
           question="Which email address should MSEDCL use for this application?"),
    _field("mobile", "Mobile *", "applicant", field_type="tel", max_length=20,
           help_text="MSEDCL says email and mobile are mandatory and may be used to contact you for verification.",
           question="Which mobile number should MSEDCL use for verification?"),
    _field("phone", "Phone", "applicant", required=False, field_type="tel", max_length=30,
           question="Is there a landline or alternate phone number, if any?"),
    _field("application_date", "Application Date", "applicant", required=False, field_type="date", max_length=20,
           help_text="The live form shows this field. If you leave it blank, the official portal will handle it when you submit manually.",
           question="What application date do you want on the draft, if any?"),
    _field(
        "aadhaar_number", "Aadhaar Number", "applicant", required=False, field_type="text",
        max_length=20, sensitive=True,
        help_text="Optional on the live form. Enter only if you choose to. The demonstration seed never contains an Aadhaar number.",
        question="Do you want to add an Aadhaar number? It is optional on the form. You can skip it.",
    ),
    _field("gst_number", "GST Number", "applicant", required=False, field_type="text", max_length=20,
           help_text="Optional. Enter it only if it applies to your business.",
           question="Do you have a GST number for this business? You can skip this."),

    # Connection details
    _field(
        "consumer_category", "Consumer Category *", "connection", field_type="select",
        options=CONSUMER_CATEGORY_OPTIONS,
        help_text="Official options are 1-LT-SUPPLY and 2-HT-SUPPLY/EHV. RAASTA does not choose the category for you. MSEDCL confirms the applicable category.",
        question="Which consumer category does your MSEDCL application use: 1-LT-SUPPLY or 2-HT-SUPPLY/EHV? If you are unsure, say so and confirm with MSEDCL.",
    ),
    _field(
        "supply_type", "Supply Type *", "connection", field_type="select", options=SUPPLY_TYPE_OPTIONS,
        help_text="Official options: SINGLE-SINGLE PHASE, THREE-THREE PHASE or HT-HT SUPPLY. This must match the technical design.",
        question="Which supply type is proposed: single phase, three phase, or HT supply?",
    ),
    _field(
        "requested_load", "Requested Load *", "connection", field_type="number", technical=True,
        help_text="Enter the value from your electrical professional's calculation. RAASTA does not calculate load from charger count.",
        question="What requested load did your electrical professional calculate? RAASTA cannot estimate it from charger count.",
    ),
    _field(
        "load_unit", "Load Unit *", "connection", field_type="select", options=LOAD_UNIT_OPTIONS,
        help_text="Official options: KW or HP.",
        question="Is the requested load in KW or HP?",
    ),
    _field(
        "contract_demand", "Contract Demand *", "connection", field_type="number", technical=True,
        help_text="Enter the value from your electrical professional's calculation. RAASTA does not estimate contract demand.",
        question="What contract demand did your electrical professional specify?",
    ),
    _field(
        "contract_demand_unit", "Contract Demand Unit *", "connection", field_type="select",
        options=DEMAND_UNIT_OPTIONS,
        help_text="The live form shows KVA.",
        question="The form records contract demand in KVA. Please confirm KVA.",
    ),
    _field(
        "nearest_consumer_number", "Nearest Consumer No. *", "connection", max_length=40,
        help_text="MSEDCL asks for the correct nearest consumer number so the request reaches the proper field office. RAASTA will not invent or guess it.",
        question="What is the nearest MSEDCL consumer number? It appears on a nearby electricity bill. Do not guess it.",
    ),

    # Site details
    _field(
        "plot_flat_survey_house_building", "Plot / Flat No / Survey No / House No / Building Name *", "site",
        max_length=50, help_text="Official form groups these into one field with a 50-character limit.",
        question="What are the plot, survey, house or building details for the charging station site?",
    ),
    _field("society_name", "Society Name *", "site", max_length=50,
           help_text="The live form marks this required. If it does not apply, enter 'Not applicable'.",
           question="What is the society or project name at the site? If there is none, say 'Not applicable'."),
    _field("street_landmark", "Street / Landmark", "site", required=False, max_length=50,
           question="What street or landmark helps locate the site?"),
    _field("district", "District *", "site", max_length=120,
           help_text="Must match the actual site, not the business's registered office.",
           question="Which district is the charging station site in?"),
    _field("taluka", "Taluka *", "site", max_length=120,
           question="Which taluka is the site in?"),
    _field("village", "Village *", "site", max_length=120,
           help_text="For a city location, enter the village/area name shown on the revenue record or the official form options.",
           question="Which village or area name should be entered for the site?"),
    _field("pincode", "Pincode *", "site", field_type="text", max_length=6,
           question="What is the six-digit pincode of the site?"),
    _field(
        "highway_milestone", "Name of Highway and milestone (if any) *", "site", max_length=160,
        help_text="The live form marks this required even though it says 'if any'. Enter 'Not applicable' when the site is not on a highway.",
        question="Is the site on a highway? If yes, tell me the highway name and milestone. If not, say 'Not applicable'.",
    ),
    _field(
        "ownership_details", "Ownership Details *", "site", field_type="select",
        options=OWNERSHIP_DETAILS_OPTIONS,
        help_text="Despite the label, the live form lists Public Charging Station and Private Charging Station here. Choose the official option that matches the proposed station.",
        question="On the official form's Ownership Details dropdown, should this be Public Charging Station or Private Charging Station?",
    ),
    _field(
        "operation_timings_hours", "Operation timings — hours per day (except holidays) *", "station",
        field_type="number",
        help_text="Official form captures hours and minutes separately.",
        question="How many hours per day will the station operate on non-holiday days?",
    ),
    _field(
        "operation_timings_minutes", "Operation timings — minutes *", "station", field_type="number",
        help_text="Enter 0 to 59 minutes.",
        question="How many minutes, in addition to those hours, will the station operate?",
    ),
    _field(
        "mode_of_payment", "Mode of payment for charging", "station", required=False, field_type="select",
        options=PAYMENT_MODE_OPTIONS,
        question="What payment mode will customers use for charging?",
    ),
    _field(
        "advance_booking_available", "Whether facility of advance booking available *", "station",
        field_type="boolean",
        question="Will the station offer advance booking?",
    ),
    _field(
        "manned_unmanned", "Manned / unmanned", "station", required=False, field_type="select",
        options=MANNED_OPTIONS,
        question="Will the station be manual, automatic, or manual plus automatic?",
    ),

    # Charger details
    _field(
        "chargers", "Charger Type and No. of Chargers *", "station", field_type="charger_table",
        options=CHARGER_TYPE_OPTIONS,
        help_text="For each charger type used at the site, enter the number of chargers. If you select 'Other type Charger', its description is required. RAASTA does not convert charger counts into electrical load.",
        question="Which charger types are proposed, and how many of each? For example: two CCS and two Type-2 AC. If the split is not decided, say so.",
    ),
    _field(
        "vehicle_types", "Charging vehicle type (Wheeler) *", "station", field_type="multiselect",
        options=VEHICLE_TYPE_OPTIONS,
        question="Which vehicle types will the station serve: 2-wheeler, 3-wheeler, 4-wheeler, bus, or multi-axle vehicle?",
    ),
    _field(
        "multiparty_secondary_consumers", "Is Multiparty / Triparty Secondary Consumers *", "station",
        field_type="boolean",
        question="Is this a multiparty or triparty secondary consumer connection?",
    ),
    _field(
        "multiparty_group", "Multiparty Group *", "station", field_type="select",
        options=MULTIPARTY_GROUP_OPTIONS,
        conditional_on={"field": "multiparty_secondary_consumers", "equals": True},
        help_text="Required on the live form when multiparty/triparty secondary consumers is Yes. Options: LT Group or HT Group.",
        question="Which multiparty group applies: LT Group or HT Group?",
    ),
    _field(
        "primary_consumer_number", "Primary Consumer Number *", "station", max_length=40,
        conditional_on={"field": "multiparty_secondary_consumers", "equals": True},
        help_text="Required on the live form when multiparty/triparty secondary consumers is Yes.",
        question="What is the primary consumer number for this multiparty connection?",
    ),
    _field(
        "payment_option", "Please select option for payment *", "station", field_type="select",
        options=PAYMENT_OPTION_OPTIONS,
        help_text="Official options shown on the live form. RAASTA does not take any payment.",
        question="Which payment option will you choose on the official MSEDCL portal: Only Processing Fees, or Provisional Estimate alongwith Processing Fees?",
    ),

    # Declaration
    _field(
        "declaration_accepted", "I / we agree to the terms and conditions and the official declaration *", "declaration",
        field_type="declaration", max_length=None,
        help_text="You must read and accept the official declaration yourself. RAASTA never accepts it for you.",
        question="Please read the official declaration on screen. If you accept it personally, confirm it there. I cannot accept it for you.",
    ),
    _field(
        "declaration_place", "Place *", "declaration", max_length=120,
        help_text="Place entered against the declaration on the official form.",
        question="Which place should be recorded against your declaration?",
    ),
]

FIELD_BY_KEY: dict[str, dict[str, Any]] = {spec["key"]: spec for spec in FIELD_SPECS}

DECLARATION_TEXT = [
    "I will abide by the provisions of the Electricity Act 2003 and the MERC (Electricity Supply Code and Standard of Performance of Distribution Licensee including Power Quality) Regulations and other conditions of supply.",
    "I will further abide by rules and regulations issued by regulatory bodies and MSEDCL from time to time.",
    "I will pay the electricity bill as per the prevailing MSEDCL tariff.",
    "If the premises is declared unauthorised, then at the time of vacation by the competent authority, MSEDCL will have the liberty to remove the electric connection immediately.",
    "The above information is true. If any false information is observed, I / we will be responsible for the consequences.",
    "All further communication about this application will be done on the email id and mobile number provided above.",
]

DECLARATION_SOURCE_NOTE = (
    "Official declaration text as shown on the live MSEDCL EVCS application form. "
    "OTP verification and final submission remain on the official MSEDCL portal."
)


def get_field_specs() -> list[dict[str, Any]]:
    return deepcopy(FIELD_SPECS)


def is_field_applicable(spec: dict[str, Any], data: dict[str, Any]) -> bool:
    """Return True when a conditional field applies to the current data."""
    condition = spec.get("conditional_on")
    if not condition:
        return True
    return data.get(condition["field"]) == condition["equals"]
