"""Rental lifecycle (hand over, cancel) and item availability."""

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
    client.post("/api/v1/auth/register",
                json={"fullName": name, "email": email, "password": "RentMateTest123"})
    token = client.post("/api/v1/auth/login",
                        json={"email": email, "password": "RentMateTest123"}
                        ).get_json()["data"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def _day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


@pytest.fixture()
def world(client):
    owner = _login(client, "o@example.com", "Owner")
    renter = _login(client, "r@example.com", "Renter")
    other = _login(client, "x@example.com", "Other")
    item_id = client.post("/api/v1/items", headers=owner, json={
        "name": "Cam", "category": "Cameras", "pricePerDay": 100000,
    }).get_json()["data"]["itemId"]

    def make_rental(start=2, end=4):
        req = client.post("/api/v1/rental-requests", headers=renter, json={
            "itemId": item_id, "startDate": _day(start), "endDate": _day(end),
        }).get_json()["data"]["requestId"]
        return client.patch(f"/api/v1/rental-requests/{req}", headers=owner,
                            json={"decision": "APPROVED"}
                            ).get_json()["data"]["rental"]["rentalId"]

    return dict(owner=owner, renter=renter, other=other, item_id=item_id, make=make_rental)


def _patch(client, who, rental_id, status):
    return client.patch(f"/api/v1/rentals/{rental_id}", headers=who, json={"status": status})


def test_owner_hands_over_then_completes(client, world):
    rid = world["make"]()
    r = _patch(client, world["owner"], rid, "ACTIVE")
    assert r.status_code == 200 and r.get_json()["data"]["status"] == "ACTIVE"
    r = _patch(client, world["owner"], rid, "COMPLETED")
    assert r.status_code == 200 and r.get_json()["data"]["status"] == "COMPLETED"


def test_only_owner_can_hand_over(client, world):
    rid = world["make"]()
    assert _patch(client, world["renter"], rid, "ACTIVE").status_code == 403
    assert _patch(client, world["other"], rid, "ACTIVE").status_code == 403


def test_cannot_hand_over_twice(client, world):
    rid = world["make"]()
    _patch(client, world["owner"], rid, "ACTIVE")
    r = _patch(client, world["owner"], rid, "ACTIVE")
    assert r.status_code == 409 and r.get_json()["code"] == "INVALID_STATUS_TRANSITION"


@pytest.mark.parametrize("who", ["owner", "renter"])
def test_participants_can_cancel_before_hand_over(client, world, who):
    rid = world["make"]()
    r = _patch(client, world[who], rid, "CANCELLED")
    assert r.status_code == 200 and r.get_json()["data"]["status"] == "CANCELLED"


def test_stranger_cannot_cancel(client, world):
    rid = world["make"]()
    assert _patch(client, world["other"], rid, "CANCELLED").status_code == 403


def test_cannot_cancel_active_or_cancelled_rental(client, world):
    rid = world["make"]()
    _patch(client, world["owner"], rid, "ACTIVE")
    assert _patch(client, world["renter"], rid, "CANCELLED").status_code == 409
    rid2 = world["make"](10, 12)
    _patch(client, world["renter"], rid2, "CANCELLED")
    assert _patch(client, world["renter"], rid2, "CANCELLED").status_code == 409


def test_unknown_status_rejected(client, world):
    rid = world["make"]()
    r = _patch(client, world["owner"], rid, "PENDING")
    assert r.status_code == 400 and r.get_json()["code"] == "INVALID_STATUS"


def test_cancel_frees_the_dates(client, world):
    rid = world["make"](2, 4)
    body = {"itemId": world["item_id"], "startDate": _day(3), "endDate": _day(5)}
    assert client.post("/api/v1/rental-requests", headers=world["other"], json=body).status_code == 409
    _patch(client, world["renter"], rid, "CANCELLED")
    assert client.post("/api/v1/rental-requests", headers=world["other"], json=body).status_code == 201


def test_availability_lists_booked_ranges_publicly(client, world):
    url = f"/api/v1/items/{world['item_id']}/availability"
    assert client.get(url).get_json()["data"]["unavailable"] == []
    rid = world["make"](2, 4)
    data = client.get(url).get_json()["data"]
    assert data["unavailable"] == [{"startDate": _day(2), "endDate": _day(4)}]
    _patch(client, world["renter"], rid, "CANCELLED")
    assert client.get(url).get_json()["data"]["unavailable"] == []


def test_availability_errors(client):
    assert client.get("/api/v1/items/not-a-uuid/availability").status_code == 400
    missing = "00000000-0000-4000-8000-000000000000"
    r = client.get(f"/api/v1/items/{missing}/availability")
    assert r.status_code == 404 and r.get_json()["code"] == "ITEM_NOT_FOUND"
