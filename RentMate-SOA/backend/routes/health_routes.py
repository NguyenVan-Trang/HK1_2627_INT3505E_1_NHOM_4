from flask import Blueprint

from backend.common.responses import success_response


health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Check whether the RentMate API is running."""

    return success_response({
        "status": "ok",
        "service": "RentMate API"
    })