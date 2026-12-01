from math import isfinite


def validate_item_payload(data, required_fields=(), allow_status=True):
    if not isinstance(data, dict):
        return "Request body must be a JSON object"

    if not data:
        return "Request body must not be empty"

    allowed_fields = {
        "name", "description", "category", "pricePerDay", "deposit", "status"
    }
    if not allow_status:
        allowed_fields.remove("status")

    unknown_fields = set(data) - allowed_fields
    if unknown_fields:
        return "Unsupported field(s): " + ", ".join(sorted(unknown_fields))

    missing_fields = set(required_fields) - set(data)
    if missing_fields:
        return "Required field(s) missing: " + ", ".join(sorted(missing_fields))

    for field in ("name", "category"):
        if field in data and (
            not isinstance(data[field], str) or not data[field].strip()
        ):
            return f"{field} must be a non-empty string"

    if "description" in data and not isinstance(data["description"], str):
        return "description must be a string"

    for field in ("pricePerDay", "deposit"):
        if field in data:
            value = data[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or value < 0
                or (isinstance(value, float) and not isfinite(value))
            ):
                return f"{field} must be a non-negative number"

    if "status" in data and data["status"] not in ("ACTIVE", "INACTIVE"):
        return "status must be ACTIVE or INACTIVE"

    return None
