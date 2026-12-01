import os
from datetime import date
from uuid import UUID, uuid4

from flask import Blueprint, Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import select

from flask_jwt_extended import get_jwt_identity, jwt_required
from backend.marketplace.extensions import db, migrate, jwt
from backend.marketplace.models import Asset, Rental, RentalRequest
from backend.marketplace.modules.catalog import catalog_api
from backend.marketplace.modules.auth import auth_api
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
@jwt_required()
def create_rental_request():
    renter_id = get_jwt_identity()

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

    if start_date < date.today() or end_date <= start_date:
        return error_response(
            "INVALID_DATE_RANGE",
            "Rental dates must be valid and in the future",
            400
        )

    # Check overlapping confirmed or active rentals in database.
    overlapping_rental = db.session.scalar(
        select(Rental).where(
            Rental.asset_id == item_id,
            Rental.status.in_(["CONFIRMED", "ACTIVE"]),
            Rental.start_date <= end_date,
            Rental.end_date >= start_date
        )
    )

    if overlapping_rental is not None:
        return error_response(
            "RENTAL_PERIOD_UNAVAILABLE",
            "Rental period is unavailable",
            409
        )

    # Check overlapping pending requests from the same renter.
    overlapping_request = db.session.scalar(
        select(RentalRequest).where(
            RentalRequest.asset_id == item_id,
            RentalRequest.renter_id == renter_id,
            RentalRequest.status == "PENDING",
            RentalRequest.start_date <= end_date,
            RentalRequest.end_date >= start_date
        )
    )

    if overlapping_request is not None:
        return error_response(
            "RENTAL_REQUEST_CONFLICT",
            "You already have an overlapping pending request",
            409
        )

    new_request = RentalRequest(
        request_id=str(uuid4()),
        asset_id=item_id,
        renter_id=renter_id,
        start_date=start_date,
        end_date=end_date,
        status="PENDING",
        message=data.get("message", "")
    )

    try:
        db.session.add(new_request)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    response_data = {
        "requestId": new_request.request_id,
        "itemId": new_request.asset_id,
        "renterId": new_request.renter_id,
        "startDate": new_request.start_date.isoformat(),
        "endDate": new_request.end_date.isoformat(),
        "status": new_request.status,
        "message": new_request.message
    }

    return jsonify({
        "data": response_data
    }), 201


@legacy_api.route("/api/v1/rental-requests/<request_id>", methods=["PATCH"])
@jwt_required()
def decide_rental_request(request_id):
    owner_id = get_jwt_identity()

    if owner_id is None:
        return error_response(
            "UNAUTHORIZED",
            "Authentication required",
            401
        )

    # Find rental request in database.
    rental_request = db.session.get(RentalRequest, request_id)

    if rental_request is None:
        return error_response(
            "REQUEST_NOT_FOUND",
            "Rental request not found",
            404
        )

    # Verify that the current user owns the requested asset.
    if rental_request.asset.owner_id != owner_id:
        return error_response(
            "FORBIDDEN",
            "Only the item owner can decide this request",
            403
        )

    if rental_request.status != "PENDING":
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

    new_rental = None

    # Approve request.
    if decision == "APPROVED":
        overlapping_rental = db.session.scalar(
            select(Rental).where(
                Rental.asset_id == rental_request.asset_id,
                Rental.status.in_(["CONFIRMED", "ACTIVE"]),
                Rental.start_date <= rental_request.end_date,
                Rental.end_date >= rental_request.start_date
            )
        )

        if overlapping_rental is not None:
            return error_response(
                "RENTAL_PERIOD_CONFLICT",
                "Rental period conflicts with another rental",
                409
            )

        rental_request.status = "APPROVED"

        new_rental = Rental(
            rental_id=str(uuid4()),
            request_id=rental_request.request_id,
            asset_id=rental_request.asset_id,
            renter_id=rental_request.renter_id,
            owner_id=owner_id,
            start_date=rental_request.start_date,
            end_date=rental_request.end_date,
            status="CONFIRMED"
        )

        db.session.add(new_rental)

    else:
        # Reject request.
        rental_request.status = "REJECTED"

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    request_response = {
        "requestId": rental_request.request_id,
        "itemId": rental_request.asset_id,
        "renterId": rental_request.renter_id,
        "startDate": rental_request.start_date.isoformat(),
        "endDate": rental_request.end_date.isoformat(),
        "status": rental_request.status,
        "message": rental_request.message
    }

    rental_response = None

    if new_rental is not None:
        rental_response = {
            "rentalId": new_rental.rental_id,
            "requestId": new_rental.request_id,
            "itemId": new_rental.asset_id,
            "renterId": new_rental.renter_id,
            "ownerId": new_rental.owner_id,
            "startDate": new_rental.start_date.isoformat(),
            "endDate": new_rental.end_date.isoformat(),
            "status": new_rental.status
        }

    return jsonify({
        "data": {
            "request": request_response,
            "rental": rental_response
        }
    }), 200


@legacy_api.route("/api/v1/rentals/<rental_id>", methods=["GET"])
@jwt_required()
def get_rental(rental_id):
    user_id = get_jwt_identity()

    if user_id is None:
        return error_response(
            "UNAUTHORIZED",
            "Authentication required",
            401
        )

    # Find rental in database.
    rental = db.session.get(Rental, rental_id)

    if rental is None:
        return error_response(
            "RENTAL_NOT_FOUND",
            "Rental not found",
            404
        )

    # Only renter and owner can view rental details.
    if user_id not in [rental.renter_id, rental.owner_id]:
        return error_response(
            "FORBIDDEN",
            "User is not involved in this rental",
            403
        )

    rental_data = {
        "rentalId": rental.rental_id,
        "requestId": rental.request_id,
        "itemId": rental.asset_id,
        "renterId": rental.renter_id,
        "ownerId": rental.owner_id,
        "startDate": rental.start_date.isoformat(),
        "endDate": rental.end_date.isoformat(),
        "status": rental.status
    }

    return jsonify({
        "data": rental_data
    }), 200 


def create_app(test_config=None):
    flask_app = Flask(__name__)

    # Store SQLite database inside backend/, not Flask instance/.
    database_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "rentmate.sqlite3",
    )

    database_uri = os.environ.get("DATABASE_URL") or (
        "sqlite:///" + database_path.replace("\\", "/")
    )

    flask_app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            "local-development-key",
        ),
        JWT_SECRET_KEY=os.environ.get(
            "JWT_SECRET_KEY",
            os.environ.get("SECRET_KEY", "local-development-key"),
        ),
        JWT_ACCESS_TOKEN_EXPIRES=3600,
        SQLALCHEMY_DATABASE_URI=database_uri,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    if test_config:
        flask_app.config.update(test_config)

    db.init_app(flask_app)
    jwt.init_app(flask_app)

    migrate.init_app(
        flask_app,
        db,
        directory=os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "migrations",
        ),
    )

    CORS(flask_app)

    flask_app.register_blueprint(legacy_api)
    flask_app.register_blueprint(catalog_api)
    flask_app.register_blueprint(auth_api)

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
