
import os
from datetime import date
from uuid import UUID, uuid4

from flask import Blueprint, Flask, jsonify, request
from flask_cors import CORS

from backend.marketplace.auth import get_current_user
from backend.marketplace.extensions import db, migrate
from backend.marketplace.models import Asset
from backend.marketplace.modules.catalog import catalog_api
from backend.marketplace.seed_data import seed_marketplace

legacy_api = Blueprint("legacy_api", __name__)


def error_response(code, message, status):
    return jsonify({
        "code": code,
        "message": message
    }), status


def is_valid_uuid(value):
    try:
        UUID(value)
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def dates_overlap(start1, end1, start2, end2):
    """Inclusive date-range overlap."""
    return start1 <= end2 and start2 <= end1


# Rental data remains in-memory until its database module is implemented.
rental_requests = []
rentals = []


# ==================================================
# 3. HOME AND HEALTH CHECK
# ==================================================

@legacy_api.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "RentMate Backend is running",
        "version": "1.0.0"
    }), 200


@legacy_api.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy"}), 200


# ==================================================
# 6. POST /api/v1/rental-requests
# Create a rental request
# ==================================================

@legacy_api.route("/api/v1/rental-requests", methods=["POST"])
def create_rental_request():
    renter_id = get_current_user()

    if renter_id is None:
        return error_response(
            "UNAUTHORIZED",
            "Authentication required",
            401
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST",
            "Request body must be a JSON object",
            400
        )

    required_fields = ["itemId", "startDate", "endDate"]

    if any(
        field not in data or not isinstance(data[field], str)
        or not data[field].strip()
        for field in required_fields
    ):
        return error_response(
            "VALIDATION_ERROR",
            "itemId, startDate and endDate are required",
            400
        )

    item_id = data["itemId"]

    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID",
            "itemId must be a valid UUID",
            400
        )

    item = db.session.get(Asset, item_id)

    if item is None or item.status != "ACTIVE":
        return error_response(
            "ITEM_NOT_FOUND",
            "Item not found or unavailable",
            400
        )

    if item.owner_id == renter_id:
        return error_response(
            "INVALID_RENTAL",
            "You cannot rent your own item",
            400
        )

    start_date = parse_date(data["startDate"])
    end_date = parse_date(data["endDate"])

    if start_date is None or end_date is None:
        return error_response(
            "INVALID_DATE",
            "Dates must use YYYY-MM-DD format",
            400
        )

    if start_date < date.today() or end_date < start_date:
        return error_response(
            "INVALID_DATE_RANGE",
            "Rental dates must be valid and in the future",
            400
        )

    # Prevent overlap with approved or active rentals.
    for rental in rentals:
        if (
            rental["itemId"] == item_id
            and rental["status"] in ["CONFIRMED", "ACTIVE"]
            and dates_overlap(
                start_date,
                end_date,
                parse_date(rental["startDate"]),
                parse_date(rental["endDate"])
            )
        ):
            return error_response(
                "RENTAL_PERIOD_UNAVAILABLE",
                "Rental period is unavailable",
                409
            )

    # Prevent duplicate overlapping pending requests
    # from the same renter.
    for existing in rental_requests:
        if (
            existing["itemId"] == item_id
            and existing["renterId"] == renter_id
            and existing["status"] == "PENDING"
            and dates_overlap(
                start_date,
                end_date,
                parse_date(existing["startDate"]),
                parse_date(existing["endDate"])
            )
        ):
            return error_response(
                "RENTAL_REQUEST_CONFLICT",
                "You already have an overlapping pending request",
                409
            )

    new_request = {
        "requestId": str(uuid4()),
        "itemId": item_id,
        "renterId": renter_id,
        "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(),
        "status": "PENDING",
        "message": data.get("message", "")
    }

    rental_requests.append(new_request)

    return jsonify({
        "data": new_request
    }), 201


# ==================================================
# 7. PATCH /api/v1/rental-requests/{requestId}
# Owner approves or rejects a request
# ==================================================

@legacy_api.route("/api/v1/rental-requests/<request_id>", methods=["PATCH"])
def decide_rental_request(request_id):
    owner_id = get_current_user()

    if owner_id is None:
        return error_response(
            "UNAUTHORIZED",
            "Authentication required",
            401
        )

    rental_request = next(
        (x for x in rental_requests if x["requestId"] == request_id),
        None
    )

    if rental_request is None:
        return error_response(
            "REQUEST_NOT_FOUND",
            "Rental request not found",
            404
        )

    item = db.session.get(Asset, rental_request["itemId"])

    if item is None or item.owner_id != owner_id:
        return error_response(
            "FORBIDDEN",
            "Only the item owner can decide this request",
            403
        )

    if rental_request["status"] != "PENDING":
        return error_response(
            "REQUEST_ALREADY_PROCESSED",
            "Request is no longer pending",
            409
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST",
            "Request body must be a JSON object",
            400
        )

    decision = data.get("decision")

    if decision not in ["APPROVED", "REJECTED"]:
        return error_response(
            "INVALID_DECISION",
            "decision must be APPROVED or REJECTED",
            400
        )

    # Check for conflicting confirmed rentals before approval.
    if decision == "APPROVED":
        request_start = parse_date(rental_request["startDate"])
        request_end = parse_date(rental_request["endDate"])

        for rental in rentals:
            if (
                rental["itemId"] == rental_request["itemId"]
                and rental["status"] in ["CONFIRMED", "ACTIVE"]
                and dates_overlap(
                    request_start,
                    request_end,
                    parse_date(rental["startDate"]),
                    parse_date(rental["endDate"])
                )
            ):
                return error_response(
                    "RENTAL_PERIOD_CONFLICT",
                    "Rental period conflicts with another rental",
                    409
                )

        rental_request["status"] = "APPROVED"

        new_rental = {
            "rentalId": str(uuid4()),
            "requestId": rental_request["requestId"],
            "itemId": rental_request["itemId"],
            "renterId": rental_request["renterId"],
            "ownerId": owner_id,
            "startDate": rental_request["startDate"],
            "endDate": rental_request["endDate"],
            "status": "CONFIRMED"
        }

        rentals.append(new_rental)

        return jsonify({
            "data": {
                "request": rental_request,
                "rental": new_rental
            }
        }), 200

    # Reject request
    rental_request["status"] = "REJECTED"

    return jsonify({
        "data": {
            "request": rental_request,
            "rental": None
        }
    }), 200


# ==================================================
# 8. GET /api/v1/rentals/{rentalId}
# Get rental details
# ==================================================

@legacy_api.route("/api/v1/rentals/<rental_id>", methods=["GET"])
def get_rental(rental_id):
    user_id = get_current_user()

    if user_id is None:
        return error_response(
            "UNAUTHORIZED",
            "Authentication required",
            401
        )

    rental = next(
        (x for x in rentals if x["rentalId"] == rental_id),
        None
    )

    if rental is None:
        return error_response(
            "RENTAL_NOT_FOUND",
            "Rental not found",
            404
        )

    if user_id not in [rental["renterId"], rental["ownerId"]]:
        return error_response(
            "FORBIDDEN",
            "User is not involved in this rental",
            403
        )

    return jsonify({
        "data": rental
    }), 200


def create_app(test_config=None):
    flask_app = Flask(__name__, instance_relative_config=True)
    flask_app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL",
            "sqlite:///rentmate.sqlite3",
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        flask_app.config.update(test_config)

    os.makedirs(flask_app.instance_path, exist_ok=True)
    db.init_app(flask_app)
    migrate.init_app(
        flask_app,
        db,
        directory=os.path.join(os.path.dirname(__file__), "migrations"),
    )
    CORS(flask_app)
    flask_app.register_blueprint(legacy_api)
    flask_app.register_blueprint(catalog_api)

    @flask_app.cli.command("seed-data")
    def seed_data_command():
        counts = seed_marketplace()
        print(
            "Seed complete: "
            f"{counts['users_created']} users, "
            f"{counts['categories_created']} categories, "
            f"{counts['assets_created']} assets created."
        )

    return flask_app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
