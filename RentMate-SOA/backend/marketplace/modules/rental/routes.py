from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.marketplace.modules.rental import service


rental_api = Blueprint("rental_api", __name__)


@rental_api.route("/api/v1/rental-requests", methods=["POST"])
@jwt_required()
def create_rental_request():
    result, status = service.create_rental_request(
        get_jwt_identity(),
        request.get_json(silent=True),
    )
    return jsonify(result), status


@rental_api.route(
    "/api/v1/rental-requests/<request_id>",
    methods=["PATCH"],
)
@jwt_required()
def decide_rental_request(request_id):
    result, status = service.decide_rental_request(
        get_jwt_identity(),
        request_id,
        request.get_json(silent=True),
    )
    return jsonify(result), status


@rental_api.route("/api/v1/rentals/<rental_id>", methods=["GET"])
@jwt_required()
def get_rental(rental_id):
    result, status = service.get_rental(
        get_jwt_identity(),
        rental_id,
    )
    return jsonify(result), status


@rental_api.route("/api/v1/rentals/<rental_id>", methods=["PATCH"])
@jwt_required()
def update_rental_status(rental_id):
    result, status = service.update_rental_status(
        get_jwt_identity(),
        rental_id,
        request.get_json(silent=True),
    )
    return jsonify(result), status


@rental_api.route("/api/v1/items/<item_id>/availability", methods=["GET"])
def get_item_availability(item_id):
    result, status = service.get_item_availability(item_id)
    return jsonify(result), status


def _page_args():
    """Return (page, limit, None) or (None, None, error response)."""
    try:
        page = int(request.args.get("page", "1"))
        limit = int(request.args.get("limit", "10"))
    except ValueError:
        return None, None, (jsonify(service.error_response(
            "INVALID_QUERY_PARAMETER",
            "page and limit must be integers",
        )), 400)

    if page < 1 or limit < 1 or limit > 100:
        return None, None, (jsonify(service.error_response(
            "INVALID_QUERY_PARAMETER",
            "page must be at least 1 and limit between 1 and 100",
        )), 400)

    return page, limit, None


@rental_api.route("/api/v1/rentals", methods=["GET"])
@jwt_required()
def list_rentals():
    page, limit, error = _page_args()
    if error:
        return error

    result, status = service.list_rentals(
        get_jwt_identity(),
        request.args.get("role"),
        page,
        limit,
    )
    return jsonify(result), status


@rental_api.route("/api/v1/rental-requests", methods=["GET"])
@jwt_required()
def list_rental_requests():
    page, limit, error = _page_args()
    if error:
        return error

    result, status = service.list_rental_requests(
        get_jwt_identity(),
        request.args.get("role"),
        request.args.get("status"),
        page,
        limit,
    )
    return jsonify(result), status
