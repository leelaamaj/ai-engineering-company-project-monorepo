"""Shared TrackFlow CSV and manager validation rules."""

import re
from datetime import date


def has_text(value: str, minimum: int = 1) -> bool:
    return len(value.strip()) >= minimum


def is_choice(value: str, choices) -> bool:
    return value in choices


FIELDS = (
    "incident_id", "date", "country", "customer_type", "tracking_number",
    "carrier", "category", "description", "status", "customer_email",
    "satisfaction_score",
)
CARRIERS = {
    "US": {"UPS", "FEDEX", "DHL_US"},
    "ES": {"MRW", "SEUR", "DHL_ES", "LOCAL_ES"},
}
ALL_CARRIERS = set().union(*CARRIERS.values())
CATEGORIES = ("LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE")
STATUSES = ("OPEN", "CLOSED", "DISCARDED")
SCORES = ("1", "2", "3", "4", "5")
ISSUES = {
    "row_width": "Incorrect number of fields",
    "incident_id": "Invalid or missing incident ID",
    "duplicate_incident_id": "Duplicate incident ID",
    "date": "Invalid or missing date",
    "country": "Invalid or missing country",
    "customer_type": "Invalid or missing customer type",
    "tracking_number": "Invalid tracking number",
    "carrier": "Invalid or missing carrier",
    "carrier_country": "Carrier/country mismatch",
    "category": "Invalid or missing category",
    "description": "Invalid or missing description",
    "status": "Invalid or missing status",
    "customer_email": "Invalid or missing email",
    "closed_without_score": "Closed incident, no score",
    "satisfaction_score": "Score must be an integer from 1 to 5",
}


class CsvInputError(ValueError):
    """An input error whose message contains no source data."""


def is_valid_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def invalid_reasons(row, seen_ids):
    reasons = []
    if len(row) != len(FIELDS):
        reasons.append("row_width")
    cells = [value.strip() for value in row[:len(FIELDS)]]
    cells.extend([""] * (len(FIELDS) - len(cells)))
    incident_id, day, country, customer_type, tracking, carrier, category, description, status, email, score = cells

    if not re.fullmatch(r"TRF-[0-9]{6}", incident_id):
        reasons.append("incident_id")
    else:
        number = int(incident_id[4:])
        if seen_ids[number]:
            reasons.append("duplicate_incident_id")
        seen_ids[number] = 1
    if not is_valid_date(day):
        reasons.append("date")
    if country not in CARRIERS:
        reasons.append("country")
    if customer_type not in {"B2B", "B2C"}:
        reasons.append("customer_type")
    if len(tracking) < 8:
        reasons.append("tracking_number")
    if carrier not in ALL_CARRIERS:
        reasons.append("carrier")
    elif country in CARRIERS and carrier not in CARRIERS[country]:
        reasons.append("carrier_country")
    if not is_choice(category, CATEGORIES):
        reasons.append("category")
    if not has_text(description, minimum=5):
        reasons.append("description")
    if not is_choice(status, STATUSES):
        reasons.append("status")
    if "@" not in email:
        reasons.append("customer_email")
    if status == "CLOSED" and not score:
        reasons.append("closed_without_score")
    if score and score not in SCORES:
        reasons.append("satisfaction_score")

    return reasons, category, status, country, score


# The manager uses the briefing's normalized categories and branch codes.
MANAGER_STATUSES = ('open', 'in_progress', 'resolved', 'discarded')
MANAGER_ORIGINS = ('customer', 'branch', 'internal')
MANAGER_CATEGORIES = (
    'lost_parcel', 'delivery_failure', 'inventory_discrepancy', 'carrier_issue',
    'returns_issue', 'warehouse_incident', 'system_failure', 'client_complaint', 'other',
)
MANAGER_BRANCHES = ('central', 'la_warehouse', 'la_office', 'zaragoza_warehouse', 'zaragoza_office')
TRANSITIONS = {
    'open': ('in_progress', 'discarded'),
    'in_progress': ('resolved', 'discarded'),
    'resolved': (),
    'discarded': (),
}
