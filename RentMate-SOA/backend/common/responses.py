from flask import jsonify


def success_response(data=None, message=None, status_code=200):
    """Return a standardized success response."""

    response = {
        "data": data
    }

    if message:
        response["message"] = message

    return jsonify(response), status_code


def error_response(code, message, status_code):
    """Return a standardized error response."""

    response = {
        "error": {
            "code": code,
            "message": message
        }
    }

    return jsonify(response), status_code