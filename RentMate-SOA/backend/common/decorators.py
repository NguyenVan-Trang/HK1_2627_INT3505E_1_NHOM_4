
from functools import wraps

from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity

from backend.extensions import db
from backend.models import User


def role_required(*allowed_roles):
    """Require authentication and one of the specified user roles."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()

            user_id = get_jwt_identity()
            user = db.session.get(User, user_id)

            if not user:
                return jsonify({
                    "error": {
                        "code": "USER_NOT_FOUND",
                        "message": "User account not found"
                    }
                }), 401

            if user.role not in allowed_roles:
                return jsonify({
                    "error": {
                        "code": "FORBIDDEN",
                        "message": "You do not have permission to access this resource"
                    }
                }), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator
