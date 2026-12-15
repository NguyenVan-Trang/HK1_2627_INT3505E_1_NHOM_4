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
