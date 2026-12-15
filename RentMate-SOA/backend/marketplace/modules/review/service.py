import logging
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, Rental, Review, User
from backend.marketplace.models.review import REVIEW_TYPES

logger = logging.getLogger(__name__)

MAX_COMMENT_LENGTH = 1000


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


def validate_review_payload(data):
    """Return an error dict, or None when the payload is valid."""
    review_type = data.get("reviewType")
    if review_type not in REVIEW_TYPES:
        return error_response(
            "VALIDATION_ERROR",
            "reviewType must be ITEM or OWNER",
        )

    rating = data.get("rating")
    # bool is a subclass of int, so reject it explicitly.
    if (
        not isinstance(rating, int)
        or isinstance(rating, bool)
        or not 1 <= rating <= 5
    ):
        return error_response(
            "VALIDATION_ERROR",
            "rating must be an integer from 1 to 5",
        )

    comment = data.get("comment", "")
    if comment is None:
        comment = ""
    if not isinstance(comment, str):
        return error_response(
            "VALIDATION_ERROR",
            "comment must be a string",
        )
    if len(comment.strip()) > MAX_COMMENT_LENGTH:
        return error_response(
            "VALIDATION_ERROR",
            f"comment must be at most {MAX_COMMENT_LENGTH} characters",
        )

    return None


def create_review(reviewer_id, rental_id, data):
    if reviewer_id is None:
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

    # MVP scope: only the renter reviews (the item, or its owner).
    if reviewer_id != rental.renter_id:
        return error_response(
            "FORBIDDEN", "Only the renter of this rental can submit a review"
        ), 403

    validation_error = validate_review_payload(data)
    if validation_error is not None:
        return validation_error, 400

    if rental.status != "COMPLETED":
        return error_response(
            "RENTAL_NOT_COMPLETED",
            "Reviews can only be submitted for completed rentals",
        ), 409

    review_type = data["reviewType"]

    existing = db.session.scalar(
        select(Review).where(
            Review.rental_id == rental.rental_id,
            Review.reviewer_id == reviewer_id,
            Review.review_type == review_type,
        )
    )

    if existing is not None:
        return error_response(
            "REVIEW_ALREADY_EXISTS",
            f"You have already submitted a {review_type} review "
            "for this rental",
        ), 409

    review = Review(
        review_id=str(uuid4()),
        rental_id=rental.rental_id,
        reviewer_id=reviewer_id,
        target_asset_id=rental.asset_id if review_type == "ITEM" else None,
        target_user_id=rental.owner_id if review_type == "OWNER" else None,
        review_type=review_type,
        rating=data["rating"],
        comment=(data.get("comment") or "").strip(),
    )

    try:
        db.session.add(review)
        db.session.commit()
    except IntegrityError:
        # A concurrent request inserted the same review first.
        db.session.rollback()
        return error_response(
            "REVIEW_ALREADY_EXISTS",
            f"You have already submitted a {review_type} review "
            "for this rental",
        ), 409
    except Exception:
        db.session.rollback()
        logger.exception("Failed to create review")
        raise

    logger.info(
        "Review %s created for rental %s by %s",
        review.review_id,
        rental.rental_id,
        reviewer_id,
    )

    return {"data": review.to_api_dict()}, 201


def list_item_reviews(item_id, page, limit):
    if not is_valid_uuid(item_id) or db.session.get(Asset, item_id) is None:
        return error_response("ITEM_NOT_FOUND", "Item not found"), 404

    return _list_reviews(Review.target_asset_id == item_id, page, limit)


def list_user_reviews(user_id, page, limit):
    """List OWNER reviews received by a user."""
    if db.session.get(User, user_id) is None:
        return error_response("USER_NOT_FOUND", "User not found"), 404

    return _list_reviews(Review.target_user_id == user_id, page, limit)


def _list_reviews(condition, page, limit):
    total, average = db.session.execute(
        select(func.count(Review.review_id), func.avg(Review.rating))
        .where(condition)
    ).one()

    reviews = db.session.scalars(
        select(Review)
        .options(joinedload(Review.reviewer))
        .where(condition)
        .order_by(Review.created_at.desc(), Review.review_id)
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    return {
        "data": [review.to_api_dict() for review in reviews],
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "averageRating": (
                round(float(average), 2) if average is not None else None
            ),
        },
    }, 200
