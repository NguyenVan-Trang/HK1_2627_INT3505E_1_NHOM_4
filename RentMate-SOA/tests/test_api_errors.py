"""Every error response uses the same JSON format: {"code", "message"}."""

from datetime import timedelta

import pytest
from flask_jwt_extended import create_access_token

from backend.app import create_app
from backend.marketplace.extensions import db


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "rentmate-test-secret-key-at-least-32-bytes",
    })

    with app.app_context():
        db.create_all()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.is_json
    body = response.get_json()
    assert set(body) == {"code", "message"}
    assert body["code"] == code
    assert body["message"]


def test_unknown_route_returns_json_404(client):
    assert_error(client.get("/api/v1/does-not-exist"), 404, "NOT_FOUND")


def test_wrong_method_returns_json_405_with_allow_header(client):
    response = client.delete("/api/v1/auth/login")

    assert_error(response, 405, "METHOD_NOT_ALLOWED")
    assert "POST" in response.headers["Allow"]


def test_missing_token_returns_401(client):
    assert_error(client.get("/api/v1/rentals"), 401, "UNAUTHORIZED")


@pytest.mark.parametrize(
    "header",
    ["Bearer not-a-jwt", "Bearer a.b.c", "Token abc", "Bearer"],
)
def test_malformed_token_returns_401_not_422(client, header):
    response = client.get("/api/v1/rentals", headers={"Authorization": header})

    assert response.status_code == 401
    assert response.get_json()["code"] in {"INVALID_TOKEN", "UNAUTHORIZED"}


def test_token_signed_with_another_key_is_rejected(client):
    from flask import Flask
    from flask_jwt_extended import JWTManager

    other = Flask(__name__)
    other.config["JWT_SECRET_KEY"] = "a-completely-different-secret-key-32b"
    JWTManager(other)
    with other.app_context():
        forged = create_access_token(identity="someone")

    response = client.get(
        "/api/v1/rentals", headers={"Authorization": f"Bearer {forged}"}
    )

    assert_error(response, 401, "INVALID_TOKEN")


def test_expired_token_returns_401(app, client):
    with app.app_context():
        token = create_access_token(
            identity="someone", expires_delta=timedelta(seconds=-1)
        )

    response = client.get(
        "/api/v1/rentals", headers={"Authorization": f"Bearer {token}"}
    )

    assert_error(response, 401, "TOKEN_EXPIRED")


def test_unhandled_exception_returns_json_500(app):
    @app.route("/boom")
    def boom():
        raise RuntimeError("secret internal detail")

    app.config["PROPAGATE_EXCEPTIONS"] = False
    response = app.test_client().get("/boom")

    assert_error(response, 500, "INTERNAL_SERVER_ERROR")
    assert "secret internal detail" not in response.get_data(as_text=True)


def test_business_errors_keep_their_own_codes(client):
    response = client.post("/api/v1/auth/login", json={})

    assert_error(response, 400, "VALIDATION_ERROR")
