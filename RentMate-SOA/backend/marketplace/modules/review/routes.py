from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.marketplace.modules.review import service


review_api = Blueprint("review_api", __name__, url_prefix="/api/v1")


@review_api.route("/rentals/<rental_id>/reviews", methods=["POST"])
@jwt_required()
def create_review(rental_id):
    result, status = service.create_review(
        get_jwt_identity(),
        rental_id,
        request.get_json(silent=True),
    )
    return jsonify(result), status


@review_api.route("/items/<item_id>/reviews", methods=["GET"])
def list_item_reviews(item_id):
    return _paginated(service.list_item_reviews, item_id)


@review_api.route("/users/<user_id>/reviews", methods=["GET"])
def list_user_reviews(user_id):
    return _paginated(service.list_user_reviews, user_id)


def _paginated(list_function, target_id):
    try:
        page = int(request.args.get("page", "1"))
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        return jsonify(service.error_response(
            "INVALID_QUERY_PARAMETER",
            "page and limit must be integers",
        )), 400

    if page < 1 or limit < 1 or limit > 100:
        return jsonify(service.error_response(
            "INVALID_QUERY_PARAMETER",
            "page must be at least 1 and limit between 1 and 100",
        )), 400

    result, status = list_function(target_id, page, limit)
    return jsonify(result), status
