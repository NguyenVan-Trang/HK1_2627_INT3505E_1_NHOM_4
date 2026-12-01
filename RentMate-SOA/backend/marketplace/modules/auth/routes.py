
from flask import Blueprint, jsonify, request

from backend.marketplace.modules.auth.service import (
    EmailAlreadyExists,
    InvalidCredentials,
    login_user,
    register_user,
)


auth_api = Blueprint("auth_api", __name__)


def error_response(code, message, status):
    return jsonify({
        "code": code,
        "message": message,
    }), status


@auth_api.route("/api/v1/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST",
            "Request body must be a JSON object",
            400,
        )

    full_name = data.get("fullName")
    email = data.get("email")
    password = data.get("password")
    phone = data.get("phone")

    if not isinstance(full_name, str) or not full_name.strip():
        return error_response(
            "VALIDATION_ERROR",
            "Full name is required",
            400,
        )

    if not isinstance(email, str) or not email.strip():
        return error_response(
            "VALIDATION_ERROR",
            "Valid email is required",
            400,
        )

    if not isinstance(password, str) or len(password) < 8:
        return error_response(
            "VALIDATION_ERROR",
            "Password must contain at least 8 characters",
            400,
        )

    if phone is not None and not isinstance(phone, str):
        return error_response(
            "VALIDATION_ERROR",
            "Phone must be a string",
            400,
        )

    normalized_data = {
        "fullName": full_name,
        "email": email,
        "password": password,
        "phone": phone,
    }

    try:
        user = register_user(normalized_data)
    except EmailAlreadyExists:
        return error_response(
            "EMAIL_ALREADY_EXISTS",
            "Email is already registered",
            409,
        )

    return jsonify({
        "message": "Registration successful",
        "data": {
            "user": user.to_dict(),
        },
    }), 201


@auth_api.route("/api/v1/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "INVALID_REQUEST",
            "Request body must be a JSON object",
            400,
        )

    email = data.get("email")
    password = data.get("password")

    if (
        not isinstance(email, str)
        or not email.strip()
        or not isinstance(password, str)
        or not password
    ):
        return error_response(
            "VALIDATION_ERROR",
            "Email and password are required",
            400,
        )

    try:
        user, access_token = login_user(email, password)
    except InvalidCredentials:
        return error_response(
            "INVALID_CREDENTIALS",
            "Email or password is incorrect",
            401,
        )

    return jsonify({
        "message": "Login successful",
        "data": {
            "user": user.to_dict(),
            "accessToken": access_token,
            "tokenType": "Bearer",
        },
    }), 200
