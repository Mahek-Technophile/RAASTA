"""Business, site and charger request schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BusinessCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    session_id: str | None = None
    is_synthetic: bool = False
    business_type: str | None = Field(default=None, max_length=160)
    entity_type: str | None = Field(default=None, max_length=120)
    description: str | None = None
    is_establishing_ev_station: bool | None = None
    station_facility_type: str | None = None


class BusinessPatch(BaseModel):
    """Partial update. Any field present is applied; omitted fields are untouched."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=180)
    business_type: str | None = Field(default=None, max_length=160)
    entity_type: str | None = Field(default=None, max_length=120)
    description: str | None = None
    is_establishing_ev_station: bool | None = None
    station_facility_type: str | None = None
    has_existing_electricity_connection: bool | None = None
    new_dedicated_connection_required: bool | None = None
    existing_connection_notes: str | None = None
    proposed_charger_count: int | None = Field(default=None, ge=0, le=10000)
    charger_configuration_note: str | None = None

    salutation: str | None = None
    first_name: str | None = Field(default=None, max_length=80)
    middle_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    consumer_full_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=160)
    mobile: str | None = Field(default=None, max_length=20)
    phone: str | None = Field(default=None, max_length=30)
    application_date: str | None = Field(default=None, max_length=20)
    aadhaar_number: str | None = Field(default=None, max_length=20)
    gst_number: str | None = Field(default=None, max_length=20)

    consumer_category: str | None = None
    supply_type: str | None = None
    requested_load: float | None = Field(default=None, ge=0, le=1000000)
    load_unit: str | None = None
    contract_demand: float | None = Field(default=None, ge=0, le=1000000)
    contract_demand_unit: str | None = None
    nearest_consumer_number: str | None = Field(default=None, max_length=40)

    vehicle_types: list[str] | None = None
    multiparty_secondary_consumers: bool | None = None
    multiparty_group: str | None = None
    primary_consumer_number: str | None = Field(default=None, max_length=40)
    payment_option: str | None = None
    declaration_place: str | None = Field(default=None, max_length=120)

    # Site fields can also be patched through the business profile endpoint.
    plot_flat_survey_house_building: str | None = Field(default=None, max_length=160)
    society_name: str | None = Field(default=None, max_length=160)
    street_landmark: str | None = Field(default=None, max_length=160)
    village: str | None = Field(default=None, max_length=120)
    taluka: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=80)
    pincode: str | None = Field(default=None, max_length=10)
    highway_milestone: str | None = Field(default=None, max_length=160)
    ownership_details: str | None = None
    occupancy_type: str | None = None
    occupancy_notes: str | None = None
    jurisdiction_confirmed: bool | None = None
    jurisdiction_notes: str | None = None
    operation_timings_hours: int | None = Field(default=None, ge=0, le=24)
    operation_timings_minutes: int | None = Field(default=None, ge=0, le=59)
    mode_of_payment: str | None = None
    advance_booking_available: bool | None = None
    manned_unmanned: str | None = None
    chargers: list[dict[str, Any]] | None = None


class SiteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plot_flat_survey_house_building: str | None = Field(default=None, max_length=160)
    society_name: str | None = Field(default=None, max_length=160)
    street_landmark: str | None = Field(default=None, max_length=160)
    village: str | None = Field(default=None, max_length=120)
    taluka: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=80)
    pincode: str | None = Field(default=None, max_length=10)
    highway_milestone: str | None = Field(default=None, max_length=160)
    ownership_details: str | None = None
    occupancy_type: str | None = None
    occupancy_notes: str | None = None
    jurisdiction_confirmed: bool | None = None
    jurisdiction_notes: str | None = None
    operation_timings_hours: int | None = Field(default=None, ge=0, le=24)
    operation_timings_minutes: int | None = Field(default=None, ge=0, le=59)
    mode_of_payment: str | None = None
    advance_booking_available: bool | None = None
    manned_unmanned: str | None = None


class SitePatch(SiteCreate):
    pass


class ChargerCreate(BaseModel):
    charger_type: str
    quantity: int | None = Field(default=None, ge=0, le=10000)
    other_description: str | None = Field(default=None, max_length=200)
    notes: str | None = None


class DeclarationAccept(BaseModel):
    accepted: bool = True
    place: str | None = Field(default=None, max_length=120)
    confirmed_by_user: bool = True


class BulkAnswers(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)
    confirmed: bool = False
    idempotency_key: str | None = Field(default=None, max_length=120)
