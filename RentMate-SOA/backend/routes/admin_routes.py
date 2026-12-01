
from flask import Blueprint, jsonify

from backend.common.decorators import role_required


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/v1/admin"
)


@admin_bp.route("/dashboard", methods=["GET"])
@role_required("ADMIN")
def admin_dashboard():
    return jsonify({
        "data": {
            "message": "Welcome to RentMate Admin Dashboard"
        }
    }), 200
