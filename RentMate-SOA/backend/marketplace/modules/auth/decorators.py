from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def role_required(*allowed_roles):
    """
    Restrict access to users with one of the specified roles.
    Must be used together with @jwt_required().
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role")

            if user_role not in allowed_roles:
                return jsonify({
                    "code": "FORBIDDEN",
                    "message": "You do not have permission to access this resource"
                }), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator


def jwt_auth_required():
    """
    Verify JWT before executing the endpoint.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            return func(*args, **kwargs)

        return wrapper

    return decorator
