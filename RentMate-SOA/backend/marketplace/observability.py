"""Monitoring: structured request logs, request IDs, readiness check, metrics.

What this module gives an operator:

* One JSON log line per request (method, path, status, duration, user id,
  client IP, request id) on the ``backend.access`` logger. 401/403/429
  responses are logged at WARNING with ``security=true`` so they can be
  alerted on. Passwords, tokens and request bodies are never logged.
* An ``X-Request-ID`` header on every response (a client-supplied value is
  reused only if it is short and made of safe characters), so one request can
  be traced through the logs.
* ``GET /health/ready``: readiness probe that checks the database (503 when
  it is down). ``GET /health`` stays a plain liveness probe.
* ``GET /metrics``: Prometheus text format (request counts per route and
  status, latency histogram). Set ``METRICS_TOKEN`` to require
  ``Authorization: Bearer <token>``.
"""

import json
import logging
import os
import re
import threading
import time
from collections import defaultdict
from uuid import uuid4

from flask import Blueprint, Response, current_app, g, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from sqlalchemy import text

from backend.marketplace.extensions import db

access_logger = logging.getLogger("backend.access")

REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_QUIET_PATHS = {"/health", "/health/ready", "/metrics"}
_SECURITY_STATUSES = {401, 403, 429}
_BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)


class JsonFormatter(logging.Formatter):
    """Render a log record as one JSON object per line."""

    def format(self, record):
        payload = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        payload.update(getattr(record, "fields", {}))
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level=None):
    """Send every ``backend.*`` logger to stdout as JSON (idempotent)."""
    logger = logging.getLogger("backend")
    if getattr(logger, "_rentmate_configured", False):
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(level or os.environ.get("LOG_LEVEL", "INFO").upper())
    logger._rentmate_configured = True


class Metrics:
    """Tiny thread-safe request counter and latency histogram."""

    def __init__(self):
        self._lock = threading.Lock()
        self.requests = defaultdict(int)
        self.bucket_counts = defaultdict(lambda: [0] * len(_BUCKETS))
        self.duration_sum = defaultdict(float)
        self.duration_count = defaultdict(int)

    def observe(self, method, route, status, seconds):
        with self._lock:
            self.requests[(method, route, str(status))] += 1
            key = (method, route)
            self.duration_sum[key] += seconds
            self.duration_count[key] += 1
            for index, upper in enumerate(_BUCKETS):
                if seconds <= upper:
                    self.bucket_counts[key][index] += 1

    def render(self):
        lines = [
            "# HELP http_requests_total Requests by method, route and status.",
            "# TYPE http_requests_total counter",
        ]
        with self._lock:
            for (method, route, status), count in sorted(self.requests.items()):
                lines.append(
                    f'http_requests_total{{method="{method}",route="{route}",'
                    f'status="{status}"}} {count}'
                )
            lines += [
                "# HELP http_request_duration_seconds Request latency.",
                "# TYPE http_request_duration_seconds histogram",
            ]
            for (method, route), counts in sorted(self.bucket_counts.items()):
                label = f'method="{method}",route="{route}"'
                for upper, count in zip(_BUCKETS, counts):
                    lines.append(
                        f'http_request_duration_seconds_bucket{{{label},'
                        f'le="{upper}"}} {count}'
                    )
                total = self.duration_count[(method, route)]
                lines.append(
                    f'http_request_duration_seconds_bucket{{{label},'
                    f'le="+Inf"}} {total}'
                )
                lines.append(
                    f"http_request_duration_seconds_sum{{{label}}} "
                    f"{self.duration_sum[(method, route)]:.6f}"
                )
                lines.append(
                    f"http_request_duration_seconds_count{{{label}}} {total}"
                )
        return "\n".join(lines) + "\n"


ops_api = Blueprint("ops_api", __name__)


@ops_api.route("/health/ready", methods=["GET"])
def readiness():
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        access_logger.error(
            "readiness check failed", extra={"fields": {"event": "db_down"}},
            exc_info=True,
        )
        return jsonify({"status": "unavailable", "database": "down"}), 503
    return jsonify({"status": "ready", "database": "up"}), 200


@ops_api.route("/metrics", methods=["GET"])
def metrics():
    token = os.environ.get("METRICS_TOKEN")
    if token and request.headers.get("Authorization") != f"Bearer {token}":
        return jsonify({
            "code": "UNAUTHORIZED", "message": "Authentication required",
        }), 401
    body = current_app.extensions["rentmate_metrics"].render()
    return Response(body, mimetype="text/plain; version=0.0.4")


def _current_user_id():
    """User id from a valid JWT, or None. Never raises."""
    try:
        verify_jwt_in_request(optional=True)
        return get_jwt_identity()
    except Exception:
        return None


def _request_id():
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    if _SAFE_REQUEST_ID.match(incoming):
        return incoming
    return uuid4().hex


def init_observability(app):
    if not app.config.get("TESTING"):
        configure_logging()

    metrics_store = Metrics()
    app.extensions["rentmate_metrics"] = metrics_store

    @app.before_request
    def start_timer():
        g.request_id = _request_id()
        g.started_at = time.perf_counter()

    @app.after_request
    def log_request(response):
        request_id = getattr(g, "request_id", None)
        if request_id:
            response.headers[REQUEST_ID_HEADER] = request_id

        started = getattr(g, "started_at", None)
        if started is None:
            return response
        seconds = time.perf_counter() - started
        route = request.url_rule.rule if request.url_rule else "unmatched"
        metrics_store.observe(request.method, route, response.status_code, seconds)

        status = response.status_code
        security = status in _SECURITY_STATUSES
        if status >= 500:
            level = logging.ERROR
        elif security:
            level = logging.WARNING
        elif request.path in _QUIET_PATHS:
            level = logging.DEBUG
        else:
            level = logging.INFO

        access_logger.log(
            level,
            "request",
            extra={"fields": {
                "request_id": request_id,
                "method": request.method,
                "path": request.path,
                "route": route,
                "status": status,
                "duration_ms": round(seconds * 1000, 2),
                "user_id": _current_user_id(),
                "ip": request.remote_addr,
                "security": security,
            }},
        )
        return response

    app.register_blueprint(ops_api)