"""End-to-end flow over HTTP: rent -> approve -> complete -> review -> list."""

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


def _login(client, email):
    password = "RentMateTest123"
    client.post(
        "/api/v1/auth/register",
        json={"fullName": email.split("@")[0], "email": email,
              "password": password},
    )
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200
    token = response.get_json()["data"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def rental_setup(client):
    owner = _login(client, "owner@example.com")
    renter = _login(client, "renter@example.com")
    outsider = _login(client, "outsider@example.com")

    item_id = client.post(
        "/api/v1/items",
        headers=owner,
        json={"name": "Test Camera", "category": "Cameras",
              "pricePerDay": 200000, "deposit": 1000000},
    ).get_json()["data"]["itemId"]

    request_id = client.post(
        "/api/v1/rental-requests",
        headers=renter,
        json={"itemId": item_id, "startDate": "2030-01-10",
              "endDate": "2030-01-12"},
    ).get_json()["data"]["requestId"]

    rental_id = client.patch(
        f"/api/v1/rental-requests/{request_id}",
        headers=owner,
        json={"decision": "APPROVED"},
    ).get_json()["data"]["rental"]["rentalId"]

    return {
        "owner": owner,
        "renter": renter,
        "outsider": outsider,
        "item_id": item_id,
        "rental_id": rental_id,
    }


def test_full_review_flow(client, rental_setup):
    s = rental_setup
    review_url = f"/api/v1/rentals/{s['rental_id']}/reviews"
    review_body = {"reviewType": "ITEM", "rating": 5,
                   "comment": "Camera in great condition"}

    # Not completed yet -> 409.
    early = client.post(review_url, headers=s["renter"], json=review_body)
    assert early.status_code == 409
    assert early.get_json()["code"] == "RENTAL_NOT_COMPLETED"

    # Renter cannot complete the rental; owner can.
    complete_url = f"/api/v1/rentals/{s['rental_id']}"
    assert client.patch(
        complete_url, headers=s["renter"], json={"status": "COMPLETED"}
    ).status_code == 403

    completed = client.patch(
        complete_url, headers=s["owner"], json={"status": "COMPLETED"}
    )
    assert completed.status_code == 200
    assert completed.get_json()["data"]["status"] == "COMPLETED"

    # Renter reviews the item and the owner.
    created = client.post(review_url, headers=s["renter"], json=review_body)
    assert created.status_code == 201
    assert created.get_json()["data"]["targetItemId"] == s["item_id"]

    owner_review = client.post(
        review_url, headers=s["renter"],
        json={"reviewType": "OWNER", "rating": 4},
    )
    assert owner_review.status_code == 201

    # Second ITEM review for the same rental -> 409.
    duplicate = client.post(review_url, headers=s["renter"], json=review_body)
    assert duplicate.status_code == 409
    assert duplicate.get_json()["code"] == "REVIEW_ALREADY_EXISTS"

    # Public listing (no token) shows only ITEM reviews.
    listing = client.get(f"/api/v1/items/{s['item_id']}/reviews")
    assert listing.status_code == 200
    body = listing.get_json()
    assert body["meta"]["total"] == 1
    assert body["meta"]["averageRating"] == 5.0
    assert body["data"][0]["comment"] == "Camera in great condition"


def test_review_requires_token(client, rental_setup):
    response = client.post(
        f"/api/v1/rentals/{rental_setup['rental_id']}/reviews",
        json={"reviewType": "ITEM", "rating": 5},
    )

    assert response.status_code == 401


@pytest.mark.parametrize("who", ["owner", "outsider"])
def test_non_renter_cannot_review(client, rental_setup, who):
    s = rental_setup
    client.patch(
        f"/api/v1/rentals/{s['rental_id']}",
        headers=s["owner"], json={"status": "COMPLETED"},
    )

    response = client.post(
        f"/api/v1/rentals/{s['rental_id']}/reviews",
        headers=s[who],
        json={"reviewType": "ITEM", "rating": 5},
    )

    assert response.status_code == 403


@pytest.mark.parametrize("query", ["page=abc", "page=0", "limit=101"])
def test_list_item_reviews_rejects_bad_pagination(client, rental_setup, query):
    response = client.get(
        f"/api/v1/items/{rental_setup['item_id']}/reviews?{query}"
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_QUERY_PARAMETER"


def test_list_rentals_over_http(client, rental_setup):
    s = rental_setup

    assert client.get("/api/v1/rentals").status_code == 401
    assert client.get(
        "/api/v1/rentals?page=0", headers=s["renter"]
    ).status_code == 400

    mine = client.get("/api/v1/rentals?role=renter", headers=s["renter"])
    assert mine.status_code == 200
    assert [r["rentalId"] for r in mine.get_json()["data"]] == [s["rental_id"]]

    outsider = client.get("/api/v1/rentals", headers=s["outsider"])
    assert outsider.get_json()["data"] == []


def test_owner_reviews_are_public(client, rental_setup):
    s = rental_setup
    rental_url = f"/api/v1/rentals/{s['rental_id']}"
    owner_id = client.get(
        rental_url, headers=s["owner"]
    ).get_json()["data"]["ownerId"]
    client.patch(rental_url, headers=s["owner"], json={"status": "COMPLETED"})
    client.post(
        f"{rental_url}/reviews",
        headers=s["renter"],
        json={"reviewType": "OWNER", "rating": 4},
    )

    response = client.get(f"/api/v1/users/{owner_id}/reviews")

    assert response.status_code == 200
    assert response.get_json()["meta"]["averageRating"] == 4.0
