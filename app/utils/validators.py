import math
from datetime import datetime

MAX_TITLE_LENGTH = 200
MAX_CATEGORY_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 1000
DATE_FORMAT = "%Y-%m-%d"
REQUIRED_FIELDS = ("title", "amount", "category", "date")
EXPENSE_FIELDS = ("title", "amount", "category", "date", "description")


class ValidationError(Exception):
    """Raised when client input fails validation. Carries a field-to-message mapping."""

    def __init__(self, errors):
        super().__init__("Validation failed")
        self.errors = errors


def parse_text(value, field, max_length, allow_empty=False):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    cleaned = value.strip()
    if not cleaned and not allow_empty:
        raise ValueError(f"{field} must not be empty")
    if len(cleaned) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters")
    return cleaned


def parse_amount(value):
    if isinstance(value, bool):
        raise ValueError("amount must be a number")
    if isinstance(value, str):
        try:
            value = float(value)
        except ValueError:
            raise ValueError("amount must be a number") from None
    if not isinstance(value, (int, float)):
        raise ValueError("amount must be a number")
    if not math.isfinite(value) or value <= 0:
        raise ValueError("amount must be a positive number")
    return float(value)


def parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string in YYYY-MM-DD format")
    cleaned = value.strip()
    try:
        datetime.strptime(cleaned, DATE_FORMAT)
    except ValueError:
        raise ValueError(f"{field} must be a valid date in YYYY-MM-DD format") from None
    return cleaned


def _parse_field(field, value):
    if field == "title":
        return parse_text(value, field, MAX_TITLE_LENGTH)
    if field == "category":
        return parse_text(value, field, MAX_CATEGORY_LENGTH)
    if field == "description":
        return parse_text(value, field, MAX_DESCRIPTION_LENGTH, allow_empty=True)
    if field == "amount":
        return parse_amount(value)
    if field == "date":
        return parse_date(value, field)
    raise ValueError(f"Unsupported field: {field}")


def validate_expense_payload(data, partial=False):
    """
    Validate an expense payload.

    For create (partial=False), title, amount, category and date are required.
    For update (partial=True), only the provided fields are validated.
    Returns a dict containing the cleaned values for the fields provided.
    """
    if not isinstance(data, dict):
        raise ValidationError({"body": "Request body must be a JSON object"})

    errors = {}
    cleaned = {}
    for field in EXPENSE_FIELDS:
        if field not in data:
            if not partial and field in REQUIRED_FIELDS:
                errors[field] = f"{field} is required"
            continue
        try:
            cleaned[field] = _parse_field(field, data[field])
        except ValueError as exc:
            errors[field] = str(exc)

    if partial and not cleaned and not errors:
        errors["body"] = "At least one valid field is required for update"

    if errors:
        raise ValidationError(errors)
    return cleaned


def validate_title_query(raw):
    if raw is None or not raw.strip():
        raise ValidationError({"title": "title query parameter is required"})
    try:
        return parse_text(raw, "title", MAX_TITLE_LENGTH)
    except ValueError as exc:
        raise ValidationError({"title": str(exc)}) from None


def validate_category_name(raw):
    try:
        return parse_text(raw, "category", MAX_CATEGORY_LENGTH)
    except ValueError as exc:
        raise ValidationError({"category": str(exc)}) from None


def validate_date_range(start_raw, end_raw, required=False):
    """
    Validate optional (or required) start and end date query values.
    Returns a tuple (start_date, end_date) where missing bounds are None.
    """
    errors = {}
    bounds = {}
    for field, raw in (("start_date", start_raw), ("end_date", end_raw)):
        if raw is None or not raw.strip():
            if required:
                errors[field] = f"{field} query parameter is required"
            bounds[field] = None
            continue
        try:
            bounds[field] = parse_date(raw, field)
        except ValueError as exc:
            errors[field] = str(exc)

    if not errors and bounds["start_date"] and bounds["end_date"]:
        if bounds["start_date"] > bounds["end_date"]:
            errors["date_range"] = "start_date must be on or before end_date"

    if errors:
        raise ValidationError(errors)
    return bounds["start_date"], bounds["end_date"]
