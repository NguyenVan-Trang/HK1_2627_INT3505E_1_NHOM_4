"""GET /api/v1/rental-requests: requests sent by or sent to the caller."""

from datetime import date, timedelta

import pytest

from backend.app import create_app
from backend.marketplace.extensions import db


@pytest.fixture()
def client():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "rentmate-test-secret-key-at-least-32-bytes",
    })

    with app.app_context():
        db.create_all()

    yield app.test_client()

    with app.app_context():
        db.session.remove()
        db.drop_all()


def _login(client, email, name):
    password = "RentMateTest123"
    client.post(
        "/api/v1/auth/register",
        json={"fullName": name, "email": email, "password": password},
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    token = response.get_json()["data"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def _day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


@pytest.fixture()
def setup(client):
    owner = _login(client, "owner@example.com", "Owner")
    renter = _login(client, "renter@example.com", "Renter Name")
    outsider = _login(client, "outsider@example.com", "Outsider")

    item_id = client.post(
        "/api/v1/items",
        headers=owner,
        json={"name": "Test Camera", "category": "Cameras",
              "pricePerDay": 200000, "deposit": 1000000},
    ).get_json()["data"]["itemId"]

    request_ids = [
        client.post(
            "/api/v1/rental-requests",
            headers=renter,
            json={"itemId": item_id, "startDate": _day(start),
                  "endDate": _day(start + 2), "message": f"Request {start}"},
        ).get_json()["data"]["requestId"]
        for start in (10, 20, 30)
    ]

    client.patch(
        f"/api/v1/rental-requests/{request_ids[0]}",
        headers=owner, json={"decision": "APPROVED"},
    )
    client.patch(
        f"/api/v1/rental-requests/{request_ids[1]}",
        headers=owner, json={"decision": "REJECTED"},
    )

    return {
        "owner": owner,
        "renter": renter,
        "outsider": outsider,
        "item_id": item_id,
        "request_ids": request_ids,
    }


def _list(client, headers, query=""):
    return client.get(f"/api/v1/rental-requests{query}", headers=headers)


def test_owner_sees_requests_for_own_items(client, setup):
    response = _list(client, setup["owner"], "?role=owner")

    assert response.status_code == 200
    body = response.get_json()
    assert body["meta"]["total"] == 3
    assert {r["requestId"] for r in body["data"]} == set(setup["request_ids"])

    pending = next(r for r in body["data"] if r["status"] == "PENDING")
    assert pending["renterName"] == "Renter Name"
    assert pending["itemName"] == "Test Camera"
    assert pending["message"] == "Request 30"
    assert pending["rentalId"] is None


def test_approved_request_links_its_rental(client, setup):
    body = _list(client, setup["renter"], "?status=APPROVED").get_json()

    assert len(body["data"]) == 1
    assert body["data"][0]["rentalId"] is not None


def test_role_filter_separates_sent_and_received(client, setup):
    assert _list(client, setup["renter"], "?role=renter").get_json()[
        "meta"]["total"] == 3
    assert _list(client, setup["renter"], "?role=owner").get_json()[
        "meta"]["total"] == 0
    assert _list(client, setup["owner"], "?role=renter").get_json()[
        "meta"]["total"] == 0


def test_outsider_sees_nothing(client, setup):
    body = _list(client, setup["outsider"]).get_json()

    assert body["data"] == []
    assert body["meta"]["total"] == 0


@pytest.mark.parametrize(
    "status, expected", [("PENDING", 1), ("APPROVED", 1), ("REJECTED", 1)]
)
def test_status_filter(client, setup, status, expected):
    body = _list(client, setup["owner"], f"?status={status}").get_json()

    assert body["meta"]["total"] == expected
    assert all(r["status"] == status for r in body["data"])


def test_newest_first_and_pagination(client, setup):
    first = _list(client, setup["owner"], "?limit=2&page=1").get_json()
    second = _list(client, setup["owner"], "?limit=2&page=2").get_json()
    rows = first["data"] + second["data"]

    assert first["meta"]["total"] == 3
    assert (len(first["data"]), len(second["data"])) == (2, 1)
    # Pages neither overlap nor skip a request.
    assert sorted(r["requestId"] for r in rows) == sorted(setup["request_ids"])
    # Newest first. Requests created in the same clock tick may tie.
    created = [r["createdAt"] for r in rows]
    assert created == sorted(created, reverse=True)


@pytest.mark.parametrize(
    "query", ["?role=admin", "?status=DONE", "?page=0", "?limit=abc"]
)
def test_invalid_query_parameters(client, setup, query):
    response = _list(client, setup["owner"], query)

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_QUERY_PARAMETER"


def test_requires_token(client):
    response = client.get("/api/v1/rental-requests")

    assert response.status_code == 401
    assert response.get_json()["code"] == "UNAUTHORIZED"
