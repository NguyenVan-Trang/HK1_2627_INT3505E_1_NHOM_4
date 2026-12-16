import logging
from datetime import date, timezone
from uuid import UUID, uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, Rental, RentalRequest, Review

logger = logging.getLogger(__name__)

def error_response(code, message):
    return {
        "code": code,
        "message": message,
    }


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
    """Return True when two inclusive date ranges overlap."""
    return start1 <= end2 and start2 <= end1


def create_rental_request(renter_id, data):
    if renter_id is None:
        return error_response(
            "UNAUTHORIZED", "Authentication required"
        ), 401

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST", "Request body must be a JSON object"
        ), 400

    required_fields = ["itemId", "startDate", "endDate"]

    if any(
        field not in data
        or not isinstance(data[field], str)
        or not data[field].strip()
        for field in required_fields
    ):
        return error_response(
            "VALIDATION_ERROR",
            "itemId, startDate and endDate are required",
        ), 400

    item_id = data["itemId"]

    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID", "itemId must be a valid UUID"
        ), 400

    item = db.session.get(Asset, item_id)

    if item is None or item.status != "ACTIVE":
        return error_response(
            "ITEM_NOT_FOUND", "Item not found or unavailable"
        ), 400

    if item.owner_id == renter_id:
        return error_response(
            "INVALID_RENTAL", "You cannot rent your own item"
        ), 400

    start_date = parse_date(data["startDate"])
    end_date = parse_date(data["endDate"])

    if start_date is None or end_date is None:
        return error_response(
            "INVALID_DATE", "Dates must use YYYY-MM-DD format"
        ), 400

    if start_date < date.today() or end_date <= start_date:
        return error_response(
            "INVALID_DATE_RANGE",
            "Rental dates must be valid and in the future",
        ), 400

    overlapping_rental = db.session.scalar(
        select(Rental).where(
            Rental.asset_id == item_id,
            Rental.status.in_(["CONFIRMED", "ACTIVE"]),
            Rental.start_date <= end_date,
            Rental.end_date >= start_date,
        )
    )

    if overlapping_rental is not None:
        return error_response(
            "RENTAL_PERIOD_UNAVAILABLE",
            "Rental period is unavailable",
        ), 409

    overlapping_request = db.session.scalar(
        select(RentalRequest).where(
            RentalRequest.asset_id == item_id,
            RentalRequest.renter_id == renter_id,
            RentalRequest.status == "PENDING",
            RentalRequest.start_date <= end_date,
            RentalRequest.end_date >= start_date,
        )
    )

    if overlapping_request is not None:
        return error_response(
            "RENTAL_REQUEST_CONFLICT",
            "You already have an overlapping pending request",
        ), 409

    new_request = RentalRequest(
        request_id=str(uuid4()),
        asset_id=item_id,
        renter_id=renter_id,
        start_date=start_date,
        end_date=end_date,
        status="PENDING",
        message=data.get("message", ""),
    )

    try:
        db.session.add(new_request)
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Failed to create rental request")
        raise

    return {
        "data": {
            "requestId": new_request.request_id,
            "itemId": new_request.asset_id,
            "renterId": new_request.renter_id,
            "startDate": new_request.start_date.isoformat(),
            "endDate": new_request.end_date.isoformat(),
            "status": new_request.status,
            "message": new_request.message,
        }
    }, 201


def decide_rental_request(owner_id, request_id, data):
    if owner_id is None:
        return error_response(
            "UNAUTHORIZED", "Authentication required"
        ), 401

    rental_request = db.session.get(RentalRequest, request_id)

    if rental_request is None:
        return error_response(
            "REQUEST_NOT_FOUND", "Rental request not found"
        ), 404

    if rental_request.asset.owner_id != owner_id:
        return error_response(
            "FORBIDDEN", "Only the item owner can decide this request"
        ), 403

    if rental_request.status != "PENDING":
        return error_response(
            "REQUEST_ALREADY_PROCESSED",
            "Request is no longer pending",
        ), 409

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST", "Request body must be a JSON object"
        ), 400

    decision = data.get("decision")

    if decision not in ["APPROVED", "REJECTED"]:
        return error_response(
            "INVALID_DECISION",
            "decision must be APPROVED or REJECTED",
        ), 400

    new_rental = None

    if decision == "APPROVED":
        overlapping_rental = db.session.scalar(
            select(Rental).where(
                Rental.asset_id == rental_request.asset_id,
                Rental.status.in_(["CONFIRMED", "ACTIVE"]),
                Rental.start_date <= rental_request.end_date,
                Rental.end_date >= rental_request.start_date,
            )
        )

        if overlapping_rental is not None:
            return error_response(
                "RENTAL_PERIOD_CONFLICT",
                "Rental period conflicts with another rental",
            ), 409

        rental_request.status = "APPROVED"

        new_rental = Rental(
            rental_id=str(uuid4()),
            request_id=rental_request.request_id,
            asset_id=rental_request.asset_id,
            renter_id=rental_request.renter_id,
            owner_id=owner_id,
            start_date=rental_request.start_date,
            end_date=rental_request.end_date,
            status="CONFIRMED",
        )

        db.session.add(new_rental)
    else:
        rental_request.status = "REJECTED"

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Failed to process rental request decision")
        raise

    request_response = {
        "requestId": rental_request.request_id,
        "itemId": rental_request.asset_id,
        "renterId": rental_request.renter_id,
        "startDate": rental_request.start_date.isoformat(),
        "endDate": rental_request.end_date.isoformat(),
        "status": rental_request.status,
        "message": rental_request.message,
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
            "status": new_rental.status,
        }

    return {
        "data": {
            "request": request_response,
            "rental": rental_response,
        }
    }, 200


def get_rental(user_id, rental_id):
    if user_id is None:
        return error_response(
            "UNAUTHORIZED", "Authentication required"
        ), 401

    rental = db.session.get(Rental, rental_id)

    if rental is None:
        return error_response(
            "RENTAL_NOT_FOUND", "Rental not found"
        ), 404

    if user_id not in [rental.renter_id, rental.owner_id]:
        return error_response(
            "FORBIDDEN", "User is not involved in this rental"
        ), 403

    return {
        "data": {
            "rentalId": rental.rental_id,
            "requestId": rental.request_id,
            "itemId": rental.asset_id,
            "renterId": rental.renter_id,
            "ownerId": rental.owner_id,
            "startDate": rental.start_date.isoformat(),
            "endDate": rental.end_date.isoformat(),
            "status": rental.status,
        }
    }, 200


# target status -> (statuses it may start from, who may do it)
RENTAL_TRANSITIONS = {
    "ACTIVE": (("CONFIRMED",), "owner"),
    "COMPLETED": (("CONFIRMED", "ACTIVE"), "owner"),
    "CANCELLED": (("CONFIRMED",), "participant"),
}


def update_rental_status(user_id, rental_id, data):
    """Move a rental forward.

    ACTIVE (hand over) and COMPLETED (returned) are done by the owner;
    CANCELLED can be done by the owner or the renter before hand-over.
    """
    if user_id is None:
        return error_response(
            "UNAUTHORIZED", "Authentication required"
        ), 401

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST", "Request body must be a JSON object"
        ), 400

    rental = db.session.get(Rental, rental_id)

    if rental is None:
        return error_response(
            "RENTAL_NOT_FOUND", "Rental not found"
        ), 404

    if user_id not in (rental.owner_id, rental.renter_id):
        return error_response(
            "FORBIDDEN", "Only the item owner or the renter can update this rental"
        ), 403

    target = data.get("status")

    if target not in RENTAL_TRANSITIONS:
        return error_response(
            "INVALID_STATUS", "status must be ACTIVE, COMPLETED or CANCELLED"
        ), 400

    allowed_from, actor = RENTAL_TRANSITIONS[target]

    if actor == "owner" and user_id != rental.owner_id:
        return error_response(
            "FORBIDDEN", "Only the item owner can update this rental"
        ), 403

    if rental.status not in allowed_from:
        return error_response(
            "INVALID_STATUS_TRANSITION",
            f"Cannot change a rental with status {rental.status} to {target}",
        ), 409

    rental.status = target

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Failed to update rental status")
        raise

    return get_rental(user_id, rental_id)


def get_item_availability(item_id):
    """Public: date ranges during which the item is already rented out."""
    if not is_valid_uuid(item_id):
        return error_response(
            "INVALID_ITEM_ID", "itemId must be a valid UUID"
        ), 400

    item = db.session.get(Asset, item_id)

    if item is None or item.status != "ACTIVE":
        return error_response("ITEM_NOT_FOUND", "Item not found"), 404

    rentals = db.session.scalars(
        select(Rental)
        .where(
            Rental.asset_id == item_id,
            Rental.status.in_(["CONFIRMED", "ACTIVE"]),
            Rental.end_date >= date.today(),
        )
        .order_by(Rental.start_date)
    ).all()

    return {
        "data": {
            "itemId": item_id,
            "unavailable": [
                {
                    "startDate": r.start_date.isoformat(),
                    "endDate": r.end_date.isoformat(),
                }
                for r in rentals
            ],
        }
    }, 200


def list_rentals(user_id, role, page, limit):
    """List rentals the user takes part in, newest first.

    role: "renter", "owner", or None for both.
    """
    if user_id is None:
        return error_response(
            "UNAUTHORIZED", "Authentication required"
        ), 401

    if role not in (None, "renter", "owner"):
        return error_response(
            "INVALID_QUERY_PARAMETER", "role must be renter or owner"
        ), 400

    if role == "renter":
        condition = Rental.renter_id == user_id
    elif role == "owner":
        condition = Rental.owner_id == user_id
    else:
        condition = or_(
            Rental.renter_id == user_id, Rental.owner_id == user_id
        )

    total = db.session.scalar(
        select(func.count(Rental.rental_id)).where(condition)
    )

    rentals = db.session.scalars(
        select(Rental)
        .options(joinedload(Rental.asset))
        .where(condition)
        .order_by(Rental.created_at.desc(), Rental.rental_id)
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    # Review types the caller has already submitted, so that clients know
    # which review actions are still available.
    reviewed_types = {}
    for rental_id, review_type in db.session.execute(
        select(Review.rental_id, Review.review_type).where(
            Review.reviewer_id == user_id,
            Review.rental_id.in_([rental.rental_id for rental in rentals]),
        )
    ):
        reviewed_types.setdefault(rental_id, []).append(review_type)

    return {
        "data": [
            {
                "rentalId": rental.rental_id,
                "requestId": rental.request_id,
                "itemId": rental.asset_id,
                "itemName": rental.asset.name,
                "renterId": rental.renter_id,
                "ownerId": rental.owner_id,
                "startDate": rental.start_date.isoformat(),
                "endDate": rental.end_date.isoformat(),
                "status": rental.status,
                "reviewedTypes": sorted(
                    reviewed_types.get(rental.rental_id, [])
                ),
            }
            for rental in rentals
        ],
        "meta": {"page": page, "limit": limit, "total": total},
    }, 200


REQUEST_STATUSES = ("PENDING", "APPROVED", "REJECTED")


def _utc_isoformat(value):
    # SQLite returns naive datetimes; they are stored in UTC.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def list_rental_requests(user_id, role, status, page, limit):
    """List rental requests the user sent (renter) or received (owner).

    role: "renter", "owner", or None for both. status: optional filter.
    """
    if user_id is None:
        return error_response(
            "UNAUTHORIZED", "Authentication required"
        ), 401

    if role not in (None, "renter", "owner"):
        return error_response(
            "INVALID_QUERY_PARAMETER", "role must be renter or owner"
        ), 400

    if status is not None and status not in REQUEST_STATUSES:
        return error_response(
            "INVALID_QUERY_PARAMETER",
            "status must be PENDING, APPROVED or REJECTED",
        ), 400

    sent = RentalRequest.renter_id == user_id
    received = Asset.owner_id == user_id
    if role == "renter":
        condition = sent
    elif role == "owner":
        condition = received
    else:
        condition = or_(sent, received)

    conditions = [condition]
    if status is not None:
        conditions.append(RentalRequest.status == status)

    base = (
        select(RentalRequest)
        .join(Asset, RentalRequest.asset_id == Asset.asset_id)
        .where(*conditions)
    )

    total = db.session.scalar(
        select(func.count()).select_from(base.subquery())
    )

    requests = db.session.scalars(
        base.options(
            joinedload(RentalRequest.asset),
            joinedload(RentalRequest.renter),
            joinedload(RentalRequest.rental),
        )
        .order_by(
            RentalRequest.created_at.desc(), RentalRequest.request_id
        )
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    return {
        "data": [
            {
                "requestId": rental_request.request_id,
                "itemId": rental_request.asset_id,
                "itemName": rental_request.asset.name,
                "ownerId": rental_request.asset.owner_id,
                "renterId": rental_request.renter_id,
                "renterName": rental_request.renter.full_name,
                "startDate": rental_request.start_date.isoformat(),
                "endDate": rental_request.end_date.isoformat(),
                "status": rental_request.status,
                "message": rental_request.message,
                "createdAt": _utc_isoformat(rental_request.created_at),
                "rentalId": (
                    rental_request.rental.rental_id
                    if rental_request.rental is not None
                    else None
                ),
            }
            for rental_request in requests
        ],
        "meta": {"page": page, "limit": limit, "total": total},
    }, 200
