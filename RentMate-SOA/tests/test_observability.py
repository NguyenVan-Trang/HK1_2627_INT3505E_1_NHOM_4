"""Monitoring: request logs, request IDs, readiness check, metrics."""

import json
import logging

import pytest

from backend.app import create_app
from backend.marketplace.extensions import db
from backend.marketplace.observability import JsonFormatter

PASSWORD = "RentMateTest123"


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


def _access_records(caplog):
    return [r for r in caplog.records if r.name == "backend.access"]


def _register_and_login(client, email="a@example.com"):
    client.post("/api/v1/auth/register", json={
        "fullName": "Test", "email": email, "password": PASSWORD,
    })
    response = client.post("/api/v1/auth/login", json={
        "email": email, "password": PASSWORD,
    })
    return response.get_json()["data"]["accessToken"]


# --- request id -----------------------------------------------------------

def test_every_response_has_a_request_id(client):
    response = client.get("/api/v1/items")
    assert len(response.headers["X-Request-ID"]) >= 16


def test_safe_client_request_id_is_reused(client):
    response = client.get("/health", headers={"X-Request-ID": "trace-123.abc"})
    assert response.headers["X-Request-ID"] == "trace-123.abc"


@pytest.mark.parametrize("bad", ["has space", "x" * 65, "a\tb", "id;drop"])
def test_unsafe_request_id_is_replaced(client, bad):
    response = client.get("/health", headers={"X-Request-ID": bad})
    assert response.headers["X-Request-ID"] != bad


def test_request_id_is_in_error_responses(client):
    response = client.get("/no/such/route")
    assert response.status_code == 404
    assert response.headers["X-Request-ID"]


# --- access log -----------------------------------------------------------

def test_request_is_logged_with_fields(client, caplog):
    with caplog.at_level(logging.INFO, logger="backend.access"):
        response = client.get("/api/v1/items")
    fields = _access_records(caplog)[-1].fields
    assert fields["method"] == "GET"
    assert fields["path"] == "/api/v1/items"
    assert fields["status"] == 200
    assert fields["request_id"] == response.headers["X-Request-ID"]
    assert fields["duration_ms"] >= 0
    assert fields["security"] is False


def test_authenticated_request_logs_user_id(client, caplog):
    token = _register_and_login(client)
    with caplog.at_level(logging.INFO, logger="backend.access"):
        client.get("/api/v1/rentals", headers={"Authorization": f"Bearer {token}"})
    fields = _access_records(caplog)[-1].fields
    assert fields["status"] == 200
    assert fields["user_id"]


def test_unauthorized_request_is_a_security_warning(client, caplog):
    with caplog.at_level(logging.INFO, logger="backend.access"):
        client.get("/api/v1/rentals")
    record = _access_records(caplog)[-1]
    assert record.levelno == logging.WARNING
    assert record.fields["status"] == 401
    assert record.fields["security"] is True
    assert record.fields["user_id"] is None


def test_invalid_token_does_not_break_logging(client, caplog):
    with caplog.at_level(logging.INFO, logger="backend.access"):
        response = client.get(
            "/api/v1/rentals", headers={"Authorization": "Bearer not.a.token"},
        )
    assert response.status_code == 401
    assert _access_records(caplog)[-1].fields["security"] is True


def test_failed_login_is_logged_without_credentials(client, caplog):
    secret = "Sup3r-secret-password"
    with caplog.at_level(logging.INFO, logger="backend.access"):
        client.post("/api/v1/auth/login", json={
            "email": "nobody@example.com", "password": secret,
        })
    assert _access_records(caplog)[-1].fields["status"] == 401
    assert secret not in caplog.text
    assert "nobody@example.com" not in caplog.text


def test_server_error_is_logged_at_error_level(app, client, caplog):
    @app.route("/boom")
    def boom():
        raise RuntimeError("boom")

    app.config["PROPAGATE_EXCEPTIONS"] = False
    with caplog.at_level(logging.INFO, logger="backend.access"):
        response = client.get("/boom")
    assert response.status_code == 500
    record = _access_records(caplog)[-1]
    assert record.levelno == logging.ERROR
    assert record.fields["status"] == 500


def test_health_checks_are_not_logged_at_info(client, caplog):
    with caplog.at_level(logging.INFO, logger="backend.access"):
        client.get("/health")
        client.get("/health/ready")
    assert _access_records(caplog) == []


def test_json_formatter_outputs_valid_json():
    record = logging.LogRecord(
        "backend.access", logging.INFO, __file__, 1, "request", None, None,
    )
    record.fields = {"status": 200, "path": "/x"}
    parsed = json.loads(JsonFormatter().format(record))
    assert parsed["message"] == "request"
    assert parsed["level"] == "INFO"
    assert parsed["status"] == 200


# --- readiness ------------------------------------------------------------

def test_liveness_is_unchanged(client):
    assert client.get("/health").get_json() == {"status": "healthy"}


def test_readiness_ok_when_database_is_up(client):
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ready", "database": "up"}


def test_readiness_503_when_database_is_down(client, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("database unreachable")

    monkeypatch.setattr(db.session, "execute", broken)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.get_json() == {"status": "unavailable", "database": "down"}


# --- metrics --------------------------------------------------------------

def test_metrics_count_requests_by_route_and_status(client):
    client.get("/api/v1/items")
    client.get("/api/v1/items")
    client.get("/api/v1/rentals")
    body = client.get("/metrics").get_data(as_text=True)
    assert ('http_requests_total{method="GET",route="/api/v1/items",'
            'status="200"} 2') in body
    assert ('http_requests_total{method="GET",route="/api/v1/rentals",'
            'status="401"} 1') in body
    assert "http_request_duration_seconds_bucket" in body
    assert 'le="+Inf"' in body


def test_metrics_label_unknown_paths_as_unmatched(client):
    client.get("/random/path/123")
    body = client.get("/metrics").get_data(as_text=True)
    assert 'route="unmatched"' in body
    assert "/random/path/123" not in body


def test_metrics_open_when_no_token_configured(client, monkeypatch):
    monkeypatch.delenv("METRICS_TOKEN", raising=False)
    assert client.get("/metrics").status_code == 200


def test_metrics_requires_token_when_configured(client, monkeypatch):
    monkeypatch.setenv("METRICS_TOKEN", "s3cret")
    assert client.get("/metrics").status_code == 401
    assert client.get(
        "/metrics", headers={"Authorization": "Bearer wrong"},
    ).status_code == 401
    assert client.get(
        "/metrics", headers={"Authorization": "Bearer s3cret"},
    ).status_code == 200