"""One JSON error format for every error: {"code": ..., "message": ...}.

Business errors are already returned in this format by the services. This
module covers the errors raised outside them: unknown routes, wrong HTTP
methods, unhandled exceptions, and JWT authentication failures.
"""

import logging

from flask import json, jsonify
from werkzeug.exceptions import HTTPException, InternalServerError

from backend.marketplace.extensions import jwt

logger = logging.getLogger(__name__)

# Short messages for the HTTP errors Flask raises itself.
HTTP_ERROR_MESSAGES = {
    400: "Bad request",
    404: "Resource not found",
    405: "Method not allowed for this resource",
    413: "Request body is too large",
    415: "Unsupported media type",
}


def error_body(code, message):
    return {"code": code, "message": message}


def _code_for(exception):
    # "Method Not Allowed" -> "METHOD_NOT_ALLOWED"
    return exception.name.upper().replace(" ", "_").replace("'", "")


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def handle_http_exception(exception):
        # Keep Werkzeug's status code and headers (e.g. Allow on 405).
        response = exception.get_response()
        response.data = json.dumps(error_body(
            _code_for(exception),
            HTTP_ERROR_MESSAGES.get(exception.code, exception.name),
        ))
        response.content_type = "application/json"
        return response

    @app.errorhandler(InternalServerError)
    def handle_internal_error(exception):
        logger.error(
            "Unhandled error",
            exc_info=exception.original_exception or exception,
        )
        return jsonify(error_body(
            "INTERNAL_SERVER_ERROR",
            "An unexpected error occurred",
        )), 500

    # flask-jwt-extended answers with {"msg": ...} and, for a malformed
    # token, status 422. Use the common format and 401 instead.
    @jwt.unauthorized_loader
    def missing_token(_reason):
        return jsonify(error_body(
            "UNAUTHORIZED", "Authentication required",
        )), 401

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return jsonify(error_body(
            "INVALID_TOKEN", "Access token is invalid",
        )), 401

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return jsonify(error_body(
            "TOKEN_EXPIRED", "Access token has expired",
        )), 401
