from datetime import date, timedelta
from uuid import uuid4

import pytest

from backend.app import create_app
from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, Rental, RentalRequest, User
from backend.marketplace.modules.catalog.service import create_asset
from backend.marketplace.modules.rental.service import (
    create_rental_request,
    decide_rental_request,
    get_rental,
)


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "rentmate-test-secret-key-at-least-32-bytes",
    })

    with app.app_context():
        db.create_all()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def users(app):
    with app.app_context():
        owner = User(
            user_id="owner-001",
            full_name="Test Owner",
            email="owner@example.com",
            password_hash="test-hash",
        )

        renter = User(
            user_id="renter-001",
            full_name="Test Renter",
            email="renter@example.com",
            password_hash="test-hash",
        )

        other_user = User(
            user_id="other-001",
            full_name="Other User",
            email="other@example.com",
            password_hash="test-hash",
        )

        db.session.add_all([owner, renter, other_user])
        db.session.commit()

    return {
        "owner_id": "owner-001",
        "renter_id": "renter-001",
        "other_user_id": "other-001",
    }


@pytest.fixture()
def sample_item(app, users):
    with app.app_context():
        item = create_asset(
            users["owner_id"],
            {
                "name": "Canon Camera",
                "description": "Digital camera",
                "category": "Electronics",
                "pricePerDay": 200000,
                "deposit": 1000000,
            },
        )
        return item.asset_id


@pytest.fixture()
def sample_request(app, users, sample_item):
    with app.app_context():
        rental_request = RentalRequest(
            request_id=str(uuid4()),
            asset_id=sample_item,
            renter_id=users["renter_id"],
            start_date=date.today() + timedelta(days=5),
            end_date=date.today() + timedelta(days=7),
            status="PENDING",
            message="I want to rent this camera",
        )
        db.session.add(rental_request)
        db.session.commit()
        return rental_request.request_id


@pytest.fixture()
def sample_rental(app, users, sample_item, sample_request):
    with app.app_context():
        rental = Rental(
            rental_id=str(uuid4()),
            request_id=sample_request,
            asset_id=sample_item,
            renter_id=users["renter_id"],
            owner_id=users["owner_id"],
            start_date=date.today() + timedelta(days=5),
            end_date=date.today() + timedelta(days=7),
            status="CONFIRMED",
        )
        db.session.add(rental)
        db.session.commit()
        return rental.rental_id


def valid_request_data(item_id):
    return {
        "itemId": item_id,
        "startDate": (date.today() + timedelta(days=10)).isoformat(),
        "endDate": (date.today() + timedelta(days=12)).isoformat(),
        "message": "Please approve my request",
    }


def test_create_rental_request_success(app, users, sample_item):
    with app.app_context():
        result, status = create_rental_request(
            users["renter_id"],
            valid_request_data(sample_item),
        )

        assert status == 201
        assert result["data"]["itemId"] == sample_item
        assert result["data"]["renterId"] == users["renter_id"]
        assert result["data"]["status"] == "PENDING"
        assert result["data"]["message"] == "Please approve my request"


@pytest.mark.parametrize("data", [None, [], "invalid"])
def test_create_rental_request_rejects_non_object_body(
    app, users, data
):
    with app.app_context():
        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 400
        assert result["code"] == "INVALID_REQUEST"


def test_create_rental_request_rejects_missing_fields(
    app, users
):
    with app.app_context():
        result, status = create_rental_request(
            users["renter_id"],
            {"itemId": "some-id"},
        )

        assert status == 400
        assert result["code"] == "VALIDATION_ERROR"


def test_create_rental_request_rejects_invalid_item_uuid(
    app, users
):
    with app.app_context():
        data = valid_request_data("invalid-uuid")

        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 400
        assert result["code"] == "INVALID_ITEM_ID"


def test_create_rental_request_rejects_missing_item(
    app, users
):
    with app.app_context():
        data = valid_request_data(str(uuid4()))

        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 400
        assert result["code"] == "ITEM_NOT_FOUND"


def test_create_rental_request_rejects_own_item(
    app, users, sample_item
):
    with app.app_context():
        result, status = create_rental_request(
            users["owner_id"],
            valid_request_data(sample_item),
        )

        assert status == 400
        assert result["code"] == "INVALID_RENTAL"


def test_create_rental_request_rejects_invalid_date(
    app, users, sample_item
):
    with app.app_context():
        data = valid_request_data(sample_item)
        data["startDate"] = "not-a-date"

        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 400
        assert result["code"] == "INVALID_DATE"


def test_create_rental_request_rejects_invalid_date_range(
    app, users, sample_item
):
    with app.app_context():
        data = {
            "itemId": sample_item,
            "startDate": (date.today() + timedelta(days=5)).isoformat(),
            "endDate": (date.today() + timedelta(days=3)).isoformat(),
        }

        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 400
        assert result["code"] == "INVALID_DATE_RANGE"


def test_create_rental_request_rejects_overlapping_pending_request(
    app, users, sample_item, sample_request
):
    with app.app_context():
        existing = db.session.get(RentalRequest, sample_request)

        data = {
            "itemId": sample_item,
            "startDate": existing.start_date.isoformat(),
            "endDate": existing.end_date.isoformat(),
        }

        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 409
        assert result["code"] == "RENTAL_REQUEST_CONFLICT"


def test_create_rental_request_rejects_overlapping_confirmed_rental(
    app, users, sample_item, sample_rental
):
    with app.app_context():
        existing = db.session.get(Rental, sample_rental)

        data = {
            "itemId": sample_item,
            "startDate": existing.start_date.isoformat(),
            "endDate": existing.end_date.isoformat(),
        }

        result, status = create_rental_request(
            users["renter_id"],
            data,
        )

        assert status == 409
        assert result["code"] == "RENTAL_PERIOD_UNAVAILABLE"


def test_create_rental_request_requires_user(
    app, sample_item
):
    with app.app_context():
        result, status = create_rental_request(
            None,
            valid_request_data(sample_item),
        )

        assert status == 401
        assert result["code"] == "UNAUTHORIZED"


def test_decide_rental_request_approve_success(
    app, users, sample_request
):
    with app.app_context():
        result, status = decide_rental_request(
            users["owner_id"],
            sample_request,
            {"decision": "APPROVED"},
        )

        assert status == 200
        assert result["data"]["request"]["status"] == "APPROVED"
        assert result["data"]["rental"]["status"] == "CONFIRMED"
        assert result["data"]["rental"]["requestId"] == sample_request

        saved_request = db.session.get(RentalRequest, sample_request)
        assert saved_request.status == "APPROVED"

        saved_rental = db.session.query(Rental).filter_by(
            request_id=sample_request
        ).first()
        assert saved_rental is not None
        assert saved_rental.status == "CONFIRMED"


def test_decide_rental_request_reject_success(
    app, users, sample_request
):
    with app.app_context():
        result, status = decide_rental_request(
            users["owner_id"],
            sample_request,
            {"decision": "REJECTED"},
        )

        assert status == 200
        assert result["data"]["request"]["status"] == "REJECTED"
        assert result["data"]["rental"] is None

        saved_rental = db.session.query(Rental).filter_by(
            request_id=sample_request
        ).first()
        assert saved_rental is None


def test_decide_rental_request_not_found(app, users):
    with app.app_context():
        result, status = decide_rental_request(
            users["owner_id"],
            "missing-request",
            {"decision": "APPROVED"},
        )

        assert status == 404
        assert result["code"] == "REQUEST_NOT_FOUND"


def test_decide_rental_request_forbidden_for_non_owner(
    app, users, sample_request
):
    with app.app_context():
        result, status = decide_rental_request(
            users["other_user_id"],
            sample_request,
            {"decision": "APPROVED"},
        )

        assert status == 403
        assert result["code"] == "FORBIDDEN"


def test_decide_rental_request_rejects_processed_request(
    app, users, sample_request
):
    with app.app_context():
        rental_request = db.session.get(
            RentalRequest,
            sample_request,
        )
        rental_request.status = "REJECTED"
        db.session.commit()

        result, status = decide_rental_request(
            users["owner_id"],
            sample_request,
            {"decision": "APPROVED"},
        )

        assert status == 409
        assert result["code"] == "REQUEST_ALREADY_PROCESSED"


def test_decide_rental_request_rejects_invalid_decision(
    app, users, sample_request
):
    with app.app_context():
        result, status = decide_rental_request(
            users["owner_id"],
            sample_request,
            {"decision": "CANCELLED"},
        )

        assert status == 400
        assert result["code"] == "INVALID_DECISION"


def test_decide_rental_request_rejects_non_object_body(
    app, users, sample_request
):
    with app.app_context():
        result, status = decide_rental_request(
            users["owner_id"],
            sample_request,
            None,
        )

        assert status == 400
        assert result["code"] == "INVALID_REQUEST"


def test_decide_rental_request_rejects_conflicting_rental(
    app, users, sample_item, sample_request
):
    with app.app_context():
        rental_request = db.session.get(
            RentalRequest,
            sample_request,
        )

        conflicting_request = RentalRequest(
            request_id=str(uuid4()),
            asset_id=sample_item,
            renter_id=users["other_user_id"],
            start_date=rental_request.start_date,
            end_date=rental_request.end_date,
            status="APPROVED",
            message="Another request",
        )

        conflicting_rental = Rental(
            rental_id=str(uuid4()),
            request_id=conflicting_request.request_id,
            asset_id=sample_item,
            renter_id=users["other_user_id"],
            owner_id=users["owner_id"],
            start_date=rental_request.start_date,
            end_date=rental_request.end_date,
            status="CONFIRMED",
        )

        db.session.add_all([
            conflicting_request,
            conflicting_rental,
        ])
        db.session.commit()

        result, status = decide_rental_request(
            users["owner_id"],
            sample_request,
            {"decision": "APPROVED"},
        )

        assert status == 409
        assert result["code"] == "RENTAL_PERIOD_CONFLICT"


def test_decide_rental_request_requires_user(
    app, sample_request
):
    with app.app_context():
        result, status = decide_rental_request(
            None,
            sample_request,
            {"decision": "APPROVED"},
        )

        assert status == 401
        assert result["code"] == "UNAUTHORIZED"


def test_get_rental_success_for_renter(
    app, users, sample_rental
):
    with app.app_context():
        result, status = get_rental(
            users["renter_id"],
            sample_rental,
        )

        assert status == 200
        assert result["data"]["rentalId"] == sample_rental
        assert result["data"]["renterId"] == users["renter_id"]
        assert result["data"]["ownerId"] == users["owner_id"]


def test_get_rental_success_for_owner(
    app, users, sample_rental
):
    with app.app_context():
        result, status = get_rental(
            users["owner_id"],
            sample_rental,
        )

        assert status == 200
        assert result["data"]["rentalId"] == sample_rental


def test_get_rental_not_found(app, users):
    with app.app_context():
        result, status = get_rental(
            users["renter_id"],
            "missing-rental",
        )

        assert status == 404
        assert result["code"] == "RENTAL_NOT_FOUND"


def test_get_rental_forbidden_for_unrelated_user(
    app, users, sample_rental
):
    with app.app_context():
        result, status = get_rental(
            users["other_user_id"],
            sample_rental,
        )

        assert status == 403
        assert result["code"] == "FORBIDDEN"


def test_get_rental_requires_user(app, sample_rental):
    with app.app_context():
        result, status = get_rental(
            None,
            sample_rental,
        )

        assert status == 401
        assert result["code"] == "UNAUTHORIZED"


# --- Date boundary and overlap rules -------------------------------------
# sample_rental is CONFIRMED for days +5..+7 (inclusive) and is backed by a
# PENDING request from renter_id for the same days.

from backend.marketplace.modules.rental.service import dates_overlap  # noqa: E402


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


@pytest.mark.parametrize(
    "start1, end1, start2, end2, expected",
    [
        (1, 3, 3, 5, True),   # share a single boundary day (inclusive)
        (3, 5, 1, 3, True),   # same, reversed order
        (1, 10, 4, 5, True),  # one range contains the other
        (2, 2, 2, 2, True),   # identical single-day ranges
        (1, 3, 4, 6, False),  # adjacent, no shared day
        (4, 6, 1, 3, False),  # adjacent, reversed order
    ],
)
def test_dates_overlap_is_inclusive(start1, end1, start2, end2, expected):
    base = date(2027, 1, 1)
    as_date = lambda n: base + timedelta(days=n)  # noqa: E731

    assert dates_overlap(
        as_date(start1), as_date(end1), as_date(start2), as_date(end2)
    ) is expected


@pytest.mark.parametrize(
    "start, end",
    [
        (7, 9),  # starts on the rental's last day
        (3, 5),  # ends on the rental's first day
        (4, 8),  # fully covers the rental
    ],
)
def test_create_request_conflicts_when_touching_confirmed_rental(
    app, users, sample_item, sample_rental, start, end
):
    with app.app_context():
        result, status = create_rental_request(
            users["other_user_id"],
            {"itemId": sample_item, "startDate": day(start), "endDate": day(end)},
        )

        assert status == 409
        assert result["code"] == "RENTAL_PERIOD_UNAVAILABLE"


@pytest.mark.parametrize("start, end", [(8, 10), (2, 4)])
def test_create_request_allowed_adjacent_to_confirmed_rental(
    app, users, sample_item, sample_rental, start, end
):
    with app.app_context():
        result, status = create_rental_request(
            users["other_user_id"],
            {"itemId": sample_item, "startDate": day(start), "endDate": day(end)},
        )

        assert status == 201
        assert result["data"]["status"] == "PENDING"


@pytest.mark.parametrize("rental_status", ["CANCELLED", "COMPLETED"])
def test_create_request_ignores_inactive_rentals(
    app, users, sample_item, sample_rental, rental_status
):
    with app.app_context():
        db.session.get(Rental, sample_rental).status = rental_status
        db.session.commit()

        result, status = create_rental_request(
            users["other_user_id"],
            {"itemId": sample_item, "startDate": day(5), "endDate": day(7)},
        )

        assert status == 201


def test_create_request_allows_start_today(app, users, sample_item):
    with app.app_context():
        result, status = create_rental_request(
            users["renter_id"],
            {"itemId": sample_item, "startDate": day(0), "endDate": day(1)},
        )

        assert status == 201
        assert result["data"]["startDate"] == day(0)


@pytest.mark.parametrize("start, end", [(3, 3), (-1, 2)])
def test_create_request_rejects_same_day_or_past_start(
    app, users, sample_item, start, end
):
    with app.app_context():
        result, status = create_rental_request(
            users["renter_id"],
            {"itemId": sample_item, "startDate": day(start), "endDate": day(end)},
        )

        assert status == 400
        assert result["code"] == "INVALID_DATE_RANGE"


def test_pending_request_conflict_is_per_renter(
    app, users, sample_item, sample_request
):
    """Another renter's pending request for the same dates must not block."""
    with app.app_context():
        result, status = create_rental_request(
            users["other_user_id"],
            {"itemId": sample_item, "startDate": day(5), "endDate": day(7)},
        )

        assert status == 201


def test_pending_request_conflict_ignores_rejected_requests(
    app, users, sample_item, sample_request
):
    with app.app_context():
        db.session.get(RentalRequest, sample_request).status = "REJECTED"
        db.session.commit()

        result, status = create_rental_request(
            users["renter_id"],
            {"itemId": sample_item, "startDate": day(5), "endDate": day(7)},
        )

        assert status == 201


def test_pending_request_conflict_on_shared_boundary_day(
    app, users, sample_item, sample_request
):
    with app.app_context():
        result, status = create_rental_request(
            users["renter_id"],
            {"itemId": sample_item, "startDate": day(7), "endDate": day(9)},
        )

        assert status == 409
        assert result["code"] == "RENTAL_REQUEST_CONFLICT"


@pytest.mark.parametrize(
    "start, end, expected_status",
    [(8, 10, 200), (7, 9, 409)],
)
def test_approve_respects_inclusive_boundary_with_confirmed_rental(
    app, users, sample_item, sample_rental, start, end, expected_status
):
    with app.app_context():
        # Insert directly so the create-time overlap check doesn't interfere.
        pending = RentalRequest(
            request_id=str(uuid4()),
            asset_id=sample_item,
            renter_id=users["other_user_id"],
            start_date=date.today() + timedelta(days=start),
            end_date=date.today() + timedelta(days=end),
            status="PENDING",
            message="",
        )
        db.session.add(pending)
        db.session.commit()

        result, status = decide_rental_request(
            users["owner_id"],
            pending.request_id,
            {"decision": "APPROVED"},
        )

        assert status == expected_status
        if expected_status == 409:
            assert result["code"] == "RENTAL_PERIOD_CONFLICT"
            assert db.session.get(RentalRequest, pending.request_id).status == "PENDING"
        else:
            assert result["data"]["rental"]["status"] == "CONFIRMED"
