from datetime import date, timedelta
from uuid import uuid4

import pytest

from backend.app import create_app
from backend.marketplace.extensions import db
from backend.marketplace.models import Rental, RentalRequest, Review, User
from backend.marketplace.modules.catalog.service import create_asset
from backend.marketplace.modules.rental.service import (
    list_rentals,
    update_rental_status,
)
from backend.marketplace.modules.review.service import (
    create_review,
    list_item_reviews,
    list_user_reviews,
)
from backend.marketplace.seed_data import seed_marketplace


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
        db.session.add_all([
            User(
                user_id=user_id,
                full_name=name,
                email=f"{user_id}@example.com",
                password_hash="test-hash",
            )
            for user_id, name in [
                ("owner-001", "Test Owner"),
                ("renter-001", "Test Renter"),
                ("other-001", "Other User"),
            ]
        ])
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
                "category": "Electronics",
                "pricePerDay": 200000,
                "deposit": 1000000,
            },
        )
        return item.asset_id


def _make_rental(item_id, renter_id, owner_id, status):
    rental_request = RentalRequest(
        request_id=str(uuid4()),
        asset_id=item_id,
        renter_id=renter_id,
        start_date=date.today() + timedelta(days=1),
        end_date=date.today() + timedelta(days=3),
        status="APPROVED",
        message="",
    )
    rental = Rental(
        rental_id=str(uuid4()),
        request_id=rental_request.request_id,
        asset_id=item_id,
        renter_id=renter_id,
        owner_id=owner_id,
        start_date=rental_request.start_date,
        end_date=rental_request.end_date,
        status=status,
    )
    db.session.add_all([rental_request, rental])
    db.session.commit()
    return rental.rental_id


@pytest.fixture()
def completed_rental(app, users, sample_item):
    with app.app_context():
        return _make_rental(
            sample_item, users["renter_id"], users["owner_id"], "COMPLETED"
        )


@pytest.fixture()
def confirmed_rental(app, users, sample_item):
    with app.app_context():
        return _make_rental(
            sample_item, users["renter_id"], users["owner_id"], "CONFIRMED"
        )


def item_review(rating=5, comment="Great camera"):
    return {"reviewType": "ITEM", "rating": rating, "comment": comment}


# --- create_review: success ----------------------------------------------


def test_create_item_review_success(app, users, sample_item, completed_rental):
    with app.app_context():
        result, status = create_review(
            users["renter_id"], completed_rental, item_review()
        )

        assert status == 201
        data = result["data"]
        assert data["reviewType"] == "ITEM"
        assert data["targetItemId"] == sample_item
        assert data["targetUserId"] is None
        assert data["rating"] == 5
        assert data["comment"] == "Great camera"
        assert data["reviewerId"] == users["renter_id"]
        assert data["reviewerName"] == "Test Renter"


def test_create_owner_review_targets_owner(app, users, completed_rental):
    with app.app_context():
        result, status = create_review(
            users["renter_id"],
            completed_rental,
            {"reviewType": "OWNER", "rating": 4},
        )

        assert status == 201
        assert result["data"]["targetUserId"] == users["owner_id"]
        assert result["data"]["targetItemId"] is None
        assert result["data"]["comment"] == ""


def test_renter_can_submit_item_and_owner_review_for_same_rental(
    app, users, completed_rental
):
    with app.app_context():
        _, first = create_review(
            users["renter_id"], completed_rental, item_review()
        )
        _, second = create_review(
            users["renter_id"],
            completed_rental,
            {"reviewType": "OWNER", "rating": 3},
        )

        assert (first, second) == (201, 201)
        assert db.session.query(Review).count() == 2


def test_comment_is_trimmed(app, users, completed_rental):
    with app.app_context():
        result, _ = create_review(
            users["renter_id"], completed_rental, item_review(comment="  ok  ")
        )

        assert result["data"]["comment"] == "ok"


# --- create_review: rejections -------------------------------------------


def test_create_review_requires_user(app, completed_rental):
    with app.app_context():
        result, status = create_review(None, completed_rental, item_review())

        assert status == 401
        assert result["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize("data", [None, [], "invalid"])
def test_create_review_rejects_non_object_body(
    app, users, completed_rental, data
):
    with app.app_context():
        result, status = create_review(
            users["renter_id"], completed_rental, data
        )

        assert status == 400
        assert result["code"] == "INVALID_REQUEST"


def test_create_review_rental_not_found(app, users):
    with app.app_context():
        result, status = create_review(
            users["renter_id"], str(uuid4()), item_review()
        )

        assert status == 404
        assert result["code"] == "RENTAL_NOT_FOUND"


@pytest.mark.parametrize("who", ["owner_id", "other_user_id"])
def test_only_renter_can_review(app, users, completed_rental, who):
    with app.app_context():
        result, status = create_review(
            users[who], completed_rental, item_review()
        )

        assert status == 403
        assert result["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    "data",
    [
        {"rating": 5},                                     # missing type
        {"reviewType": "RENTER", "rating": 5},             # unsupported type
        {"reviewType": "ITEM"},                            # missing rating
        {"reviewType": "ITEM", "rating": 0},
        {"reviewType": "ITEM", "rating": 6},
        {"reviewType": "ITEM", "rating": 4.5},
        {"reviewType": "ITEM", "rating": "5"},
        {"reviewType": "ITEM", "rating": True},
        {"reviewType": "ITEM", "rating": 5, "comment": 123},
        {"reviewType": "ITEM", "rating": 5, "comment": "x" * 1001},
    ],
)
def test_create_review_validation_errors(app, users, completed_rental, data):
    with app.app_context():
        result, status = create_review(
            users["renter_id"], completed_rental, data
        )

        assert status == 400
        assert result["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("rating", [1, 5])
def test_rating_bounds_are_accepted(app, users, completed_rental, rating):
    with app.app_context():
        _, status = create_review(
            users["renter_id"], completed_rental, item_review(rating=rating)
        )

        assert status == 201


def test_cannot_review_rental_that_is_not_completed(
    app, users, confirmed_rental
):
    with app.app_context():
        result, status = create_review(
            users["renter_id"], confirmed_rental, item_review()
        )

        assert status == 409
        assert result["code"] == "RENTAL_NOT_COMPLETED"


def test_duplicate_review_of_same_type_is_rejected(
    app, users, completed_rental
):
    with app.app_context():
        create_review(users["renter_id"], completed_rental, item_review())

        result, status = create_review(
            users["renter_id"], completed_rental, item_review(rating=1)
        )

        assert status == 409
        assert result["code"] == "REVIEW_ALREADY_EXISTS"
        assert db.session.query(Review).count() == 1


# --- list_item_reviews ---------------------------------------------------


def test_list_item_reviews_empty(app, sample_item):
    with app.app_context():
        result, status = list_item_reviews(sample_item, 1, 10)

        assert status == 200
        assert result["data"] == []
        assert result["meta"]["total"] == 0
        assert result["meta"]["averageRating"] is None


def test_list_item_reviews_average_and_excludes_owner_reviews(
    app, users, sample_item
):
    with app.app_context():
        for rating in (5, 4, 2):
            rental_id = _make_rental(
                sample_item, users["renter_id"], users["owner_id"], "COMPLETED"
            )
            create_review(
                users["renter_id"], rental_id, item_review(rating=rating)
            )
            # OWNER reviews must not appear in the item's review list.
            create_review(
                users["renter_id"],
                rental_id,
                {"reviewType": "OWNER", "rating": 1},
            )

        result, status = list_item_reviews(sample_item, 1, 10)

        assert status == 200
        assert result["meta"]["total"] == 3
        assert result["meta"]["averageRating"] == 3.67
        assert {r["reviewType"] for r in result["data"]} == {"ITEM"}


def test_list_item_reviews_pagination(app, users, sample_item):
    with app.app_context():
        for _ in range(3):
            rental_id = _make_rental(
                sample_item, users["renter_id"], users["owner_id"], "COMPLETED"
            )
            create_review(users["renter_id"], rental_id, item_review())

        result, _ = list_item_reviews(sample_item, 2, 2)

        assert len(result["data"]) == 1
        assert result["meta"]["total"] == 3


@pytest.mark.parametrize("item_id", ["not-a-uuid", str(uuid4())])
def test_list_item_reviews_item_not_found(app, item_id):
    with app.app_context():
        result, status = list_item_reviews(item_id, 1, 10)

        assert status == 404
        assert result["code"] == "ITEM_NOT_FOUND"


# --- update_rental_status (owner completes a rental) ---------------------


@pytest.mark.parametrize("start_status", ["CONFIRMED", "ACTIVE"])
def test_owner_can_complete_rental(
    app, users, sample_item, start_status
):
    with app.app_context():
        rental_id = _make_rental(
            sample_item, users["renter_id"], users["owner_id"], start_status
        )

        result, status = update_rental_status(
            users["owner_id"], rental_id, {"status": "COMPLETED"}
        )

        assert status == 200
        assert result["data"]["status"] == "COMPLETED"


@pytest.mark.parametrize("who", ["renter_id", "other_user_id"])
def test_only_owner_can_complete_rental(app, users, confirmed_rental, who):
    with app.app_context():
        result, status = update_rental_status(
            users[who], confirmed_rental, {"status": "COMPLETED"}
        )

        assert status == 403
        assert result["code"] == "FORBIDDEN"


@pytest.mark.parametrize("data", [{}, {"status": "CANCELLED"}, {"status": 1}])
def test_complete_rental_rejects_other_status_values(
    app, users, confirmed_rental, data
):
    with app.app_context():
        result, status = update_rental_status(
            users["owner_id"], confirmed_rental, data
        )

        assert status == 400
        assert result["code"] == "INVALID_STATUS"


@pytest.mark.parametrize("start_status", ["COMPLETED", "CANCELLED"])
def test_complete_rental_invalid_transition(
    app, users, sample_item, start_status
):
    with app.app_context():
        rental_id = _make_rental(
            sample_item, users["renter_id"], users["owner_id"], start_status
        )

        result, status = update_rental_status(
            users["owner_id"], rental_id, {"status": "COMPLETED"}
        )

        assert status == 409
        assert result["code"] == "INVALID_STATUS_TRANSITION"


def test_complete_rental_not_found(app, users):
    with app.app_context():
        result, status = update_rental_status(
            users["owner_id"], str(uuid4()), {"status": "COMPLETED"}
        )

        assert status == 404
        assert result["code"] == "RENTAL_NOT_FOUND"


# --- list_user_reviews (reviews received by an owner) --------------------


def test_list_user_reviews_only_returns_owner_reviews(
    app, users, completed_rental
):
    with app.app_context():
        create_review(users["renter_id"], completed_rental, item_review())
        create_review(
            users["renter_id"],
            completed_rental,
            {"reviewType": "OWNER", "rating": 4},
        )

        result, status = list_user_reviews(users["owner_id"], 1, 10)

        assert status == 200
        assert result["meta"]["total"] == 1
        assert result["meta"]["averageRating"] == 4.0
        assert result["data"][0]["reviewType"] == "OWNER"


def test_list_user_reviews_user_not_found(app, users):
    with app.app_context():
        result, status = list_user_reviews("missing", 1, 10)

        assert status == 404
        assert result["code"] == "USER_NOT_FOUND"


# --- list_rentals --------------------------------------------------------


@pytest.mark.parametrize(
    "who, role, expected",
    [
        ("renter_id", None, 1),
        ("renter_id", "renter", 1),
        ("renter_id", "owner", 0),
        ("owner_id", None, 1),
        ("owner_id", "owner", 1),
        ("owner_id", "renter", 0),
        ("other_user_id", None, 0),
    ],
)
def test_list_rentals_only_returns_own_rentals(
    app, users, completed_rental, who, role, expected
):
    with app.app_context():
        result, status = list_rentals(users[who], role, 1, 10)

        assert status == 200
        assert result["meta"]["total"] == expected
        assert len(result["data"]) == expected


def test_list_rentals_reports_types_reviewed_by_caller(
    app, users, completed_rental
):
    with app.app_context():
        create_review(users["renter_id"], completed_rental, item_review())

        renter_view, _ = list_rentals(users["renter_id"], None, 1, 10)
        owner_view, _ = list_rentals(users["owner_id"], None, 1, 10)

        assert renter_view["data"][0]["itemName"] == "Canon Camera"
        assert renter_view["data"][0]["reviewedTypes"] == ["ITEM"]
        assert owner_view["data"][0]["reviewedTypes"] == []


def test_list_rentals_pagination(app, users, sample_item):
    with app.app_context():
        for _ in range(3):
            _make_rental(
                sample_item, users["renter_id"], users["owner_id"], "COMPLETED"
            )

        result, _ = list_rentals(users["renter_id"], None, 2, 2)

        assert len(result["data"]) == 1
        assert result["meta"]["total"] == 3


def test_list_rentals_rejects_unknown_role(app, users):
    with app.app_context():
        result, status = list_rentals(users["renter_id"], "admin", 1, 10)

        assert status == 400
        assert result["code"] == "INVALID_QUERY_PARAMETER"


# --- seed data -----------------------------------------------------------


def test_seed_creates_rentals_and_reviews_once(app):
    with app.app_context():
        first = seed_marketplace()
        second = seed_marketplace()

        assert first["rentals_created"] == 5
        assert first["reviews_created"] == 4
        assert second["rentals_created"] == 0
        assert second["reviews_created"] == 0
