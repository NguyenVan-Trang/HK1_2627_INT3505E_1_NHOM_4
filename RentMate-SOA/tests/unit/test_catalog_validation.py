
import pytest

from backend.marketplace.modules.catalog.validation import (
    validate_item_payload,
)


def test_valid_item_payload():
    data = {
        "name": "Canon Camera",
        "description": "Digital camera",
        "category": "Electronics",
        "pricePerDay": 200000,
        "deposit": 1000000,
        "status": "ACTIVE",
    }

    assert validate_item_payload(data) is None


def test_valid_payload_without_optional_fields():
    data = {
        "name": "Laptop",
        "category": "Electronics",
        "pricePerDay": 300000,
    }

    assert validate_item_payload(data) is None


@pytest.mark.parametrize("data", [None, [], "invalid", 123])
def test_reject_non_object_payload(data):
    assert validate_item_payload(data) == (
        "Request body must be a JSON object"
    )


def test_reject_empty_payload():
    assert validate_item_payload({}) == "Request body must not be empty"


def test_reject_unknown_field():
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
        "unknown": "value",
    }

    assert validate_item_payload(data) == (
        "Unsupported field(s): unknown"
    )


def test_reject_missing_required_fields():
    data = {"name": "Camera"}

    assert validate_item_payload(
        data,
        required_fields=("category", "pricePerDay"),
    ) == "Required field(s) missing: category, pricePerDay"


@pytest.mark.parametrize("field", ["name", "category"])
@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_reject_invalid_name_and_category(field, value):
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
    }
    data[field] = value

    assert validate_item_payload(data) == (
        f"{field} must be a non-empty string"
    )


@pytest.mark.parametrize("value", [None, 123, [], {}])
def test_reject_non_string_description(value):
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
        "description": value,
    }

    assert validate_item_payload(data) == "description must be a string"


@pytest.mark.parametrize("field", ["pricePerDay", "deposit"])
@pytest.mark.parametrize("value", [-1, -100.5, True, False, "100000", float("nan"), float("inf"), -float("inf")])
def test_reject_invalid_price_and_deposit(field, value):
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
    }
    data[field] = value

    assert validate_item_payload(data) == (
        f"{field} must be a non-negative number"
    )


@pytest.mark.parametrize("value", ["ACTIVE", "INACTIVE"])
def test_accept_valid_status(value):
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
        "status": value,
    }

    assert validate_item_payload(data) is None


def test_reject_invalid_status():
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
        "status": "PENDING",
    }

    assert validate_item_payload(data) == (
        "status must be ACTIVE or INACTIVE"
    )


def test_reject_status_when_status_is_not_allowed():
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 100000,
        "status": "ACTIVE",
    }

    assert validate_item_payload(
        data,
        allow_status=False,
    ) == "Unsupported field(s): status"


def test_accept_zero_price_and_deposit():
    data = {
        "name": "Camera",
        "category": "Electronics",
        "pricePerDay": 0,
        "deposit": 0,
    }

    assert validate_item_payload(data) is None
