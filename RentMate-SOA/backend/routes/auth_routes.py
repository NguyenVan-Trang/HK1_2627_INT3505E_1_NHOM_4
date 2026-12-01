
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)
from sqlalchemy.exc import IntegrityError

from backend.extensions import db
from backend.models import User
from backend.services.password_service import hash_password, verify_password


auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


def error_response(code, message, status_code):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status_code


def user_response(user):
    return {
        "id": user.user_id,
        "fullName": user.full_name,
        "email": user.email,
        "role": user.role
    }


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    full_name = data.get("fullName")
    email = data.get("email")
    password = data.get("password")

    if not all([full_name, email, password]):
        return error_response(
            "VALIDATION_ERROR",
            "Full name, email and password are required",
            400
        )

    if not all(isinstance(value, str) for value in [full_name, email, password]):
        return error_response(
            "VALIDATION_ERROR",
            "Invalid input data",
            400
        )

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or not email:
        return error_response(
            "VALIDATION_ERROR",
            "Full name and email cannot be empty",
            400
        )

    if len(full_name) > 100 or len(email) > 255:
        return error_response(
            "VALIDATION_ERROR",
            "Full name or email is too long",
            400
        )

    if "@" not in email or "." not in email.split("@")[-1]:
        return error_response(
            "VALIDATION_ERROR",
            "Invalid email format",
            400
        )

    if len(password) < 8:
        return error_response(
            "VALIDATION_ERROR",
            "Password must contain at least 8 characters",
            400
        )

    if User.query.filter_by(email=email).first():
        return error_response(
            "EMAIL_ALREADY_EXISTS",
            "Email is already registered",
            409
        )

    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role="USER"
    )

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error_response(
            "EMAIL_ALREADY_EXISTS",
            "Email is already registered",
            409
        )

    return jsonify({
        "data": {
            "user": user_response(user)
        },
        "message": "Registration successful"
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return error_response(
            "VALIDATION_ERROR",
            "Email and password are required",
            400
        )

    if not isinstance(email, str) or not isinstance(password, str):
        return error_response(
            "VALIDATION_ERROR",
            "Invalid input data",
            400
        )

    email = email.strip().lower()

    user = User.query.filter_by(email=email).first()

    if not user or not verify_password(password, user.password_hash):
        return error_response(
            "INVALID_CREDENTIALS",
            "Invalid email or password",
            401
        )

    access_token = create_access_token(
        identity=user.user_id,
        additional_claims={
            "role": user.role,
            "email": user.email
        }
    )

    return jsonify({
        "data": {
            "user": user_response(user),
            "accessToken": access_token,
            "tokenType": "Bearer"
        },
        "message": "Login successful"
    }), 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_current_user():
    user_id = get_jwt_identity()

    user = db.session.get(User, user_id)

    if not user:
        return error_response(
            "USER_NOT_FOUND",
            "User account not found",
            404
        )

    return jsonify({
        "data": {
            "user": user_response(user)
        },
        "message": "User information retrieved successfully"
    }), 200
