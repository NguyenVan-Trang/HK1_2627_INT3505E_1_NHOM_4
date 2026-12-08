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

def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_list_items_empty_database(client):
    response = client.get("/api/v1/items")

    assert response.status_code == 200

    data = response.get_json()
    print("LOGIN RESPONSE:", data)
    assert data["data"] == []
    assert data["meta"]["page"] == 1
    assert data["meta"]["limit"] == 10
    assert data["meta"]["total"] == 0


def test_register_missing_required_fields(client):
    response = client.post("/api/v1/auth/register", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


def test_login_missing_credentials(client):
    response = client.post("/api/v1/auth/login", json={})

    assert response.status_code == 400
    assert response.get_json()["code"] == "VALIDATION_ERROR"


def test_create_rental_request_without_token(client):
    response = client.post("/api/v1/rental-requests", json={})

    assert response.status_code == 401

def test_register_success(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "fullName": "Test User",
            "email": "tester@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 201


def test_register_duplicate_email(client):
    payload = {
        "fullName": "Test User",
        "email": "tester@example.com",
        "password": "StrongPass123",
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )
    second_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_login_success_returns_jwt(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "fullName": "Test User",
            "email": "tester@example.com",
            "password": "StrongPass123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "tester@example.com",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["data"]["accessToken"]
    assert data["data"]["tokenType"] == "Bearer"
    assert data["data"]["user"]["email"] == "tester@example.com"


def test_login_wrong_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "fullName": "Test User",
            "email": "tester@example.com",
            "password": "StrongPass123",
        },
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "tester@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def _register_and_login(client, email):
    password = "RentMateTest123"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "fullName": "RentMate Test User",
            "email": email,
            "password": password
        }
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password
        }
    )
    assert login_response.status_code == 200

    token = login_response.get_json()["data"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def _create_test_item(client, owner_headers):
    response = client.post(
        "/api/v1/items",
        headers=owner_headers,
        json={
            "name": "Test Camera",
            "category": "Cameras",
            "pricePerDay": 200000,
            "deposit": 1000000
        }
    )
    assert response.status_code == 201
    return response.get_json()["data"]["itemId"]


def _create_test_rental_request(client, renter_headers, item_id):
    response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": item_id,
            "startDate": "2030-01-10",
            "endDate": "2030-01-12",
            "message": "Test rental request"
        }
    )
    assert response.status_code == 201
    return response.get_json()["data"]["requestId"]


def test_owner_can_approve_rental_request(client):
    owner_headers = _register_and_login(
        client, "owner_test@example.com"
    )
    renter_headers = _register_and_login(
        client, "renter_test@example.com"
    )
    outsider_headers = _register_and_login(
        client, "outsider_test@example.com"
    )

    item_id = _create_test_item(client, owner_headers)
    request_id = _create_test_rental_request(
        client, renter_headers, item_id
    )

    approve_response = client.patch(
        f"/api/v1/rental-requests/{request_id}",
        headers=owner_headers,
        json={"decision": "APPROVED"}
    )

    assert approve_response.status_code == 200

    result = approve_response.get_json()["data"]
    assert result["request"]["status"] == "APPROVED"
    assert result["rental"]["status"] == "CONFIRMED"

    rental_id = result["rental"]["rentalId"]

    # Renter can view the rental.
    renter_view = client.get(
        f"/api/v1/rentals/{rental_id}",
        headers=renter_headers
    )
    assert renter_view.status_code == 200

    # Owner can view the rental.
    owner_view = client.get(
        f"/api/v1/rentals/{rental_id}",
        headers=owner_headers
    )
    assert owner_view.status_code == 200

    # An unrelated user cannot view the rental.
    outsider_view = client.get(
        f"/api/v1/rentals/{rental_id}",
        headers=outsider_headers
    )
    assert outsider_view.status_code == 403


def test_owner_can_reject_rental_request(client):
    owner_headers = _register_and_login(
        client, "reject_owner@example.com"
    )
    renter_headers = _register_and_login(
        client, "reject_renter@example.com"
    )

    item_id = _create_test_item(client, owner_headers)
    request_id = _create_test_rental_request(
        client, renter_headers, item_id
    )

    response = client.patch(
        f"/api/v1/rental-requests/{request_id}",
        headers=owner_headers,
        json={"decision": "REJECTED"}
    )

    assert response.status_code == 200

    result = response.get_json()["data"]
    assert result["request"]["status"] == "REJECTED"
    assert result["rental"] is None


def test_non_owner_cannot_decide_rental_request(client):
    owner_headers = _register_and_login(
        client, "permission_owner@example.com"
    )
    renter_headers = _register_and_login(
        client, "permission_renter@example.com"
    )

    item_id = _create_test_item(client, owner_headers)
    request_id = _create_test_rental_request(
        client, renter_headers, item_id
    )

    response = client.patch(
        f"/api/v1/rental-requests/{request_id}",
        headers=renter_headers,
        json={"decision": "APPROVED"}
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN"


def test_processed_rental_request_cannot_be_decided_again(client):
    owner_headers = _register_and_login(
        client, "processed_owner@example.com"
    )
    renter_headers = _register_and_login(
        client, "processed_renter@example.com"
    )

    item_id = _create_test_item(client, owner_headers)
    request_id = _create_test_rental_request(
        client, renter_headers, item_id
    )

    first_response = client.patch(
        f"/api/v1/rental-requests/{request_id}",
        headers=owner_headers,
        json={"decision": "REJECTED"}
    )
    assert first_response.status_code == 200

    second_response = client.patch(
        f"/api/v1/rental-requests/{request_id}",
        headers=owner_headers,
        json={"decision": "APPROVED"}
    )

    assert second_response.status_code == 409
    assert (
        second_response.get_json()["code"]
        == "REQUEST_ALREADY_PROCESSED"
    )


def test_rental_request_invalid_item_id(client):
    renter_headers = _register_and_login(
        client, "invalid_item_renter@example.com"
    )

    response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": "invalid-uuid",
            "startDate": "2030-01-10",
            "endDate": "2030-01-12"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_ITEM_ID"


def test_rental_request_item_not_found(client):
    renter_headers = _register_and_login(
        client, "missing_item_renter@example.com"
    )

    response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": "00000000-0000-4000-8000-000000000001",
            "startDate": "2030-01-10",
            "endDate": "2030-01-12"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "ITEM_NOT_FOUND"


def test_rental_request_invalid_date_format(client):
    owner_headers = _register_and_login(
        client, "date_owner@example.com"
    )
    renter_headers = _register_and_login(
        client, "date_renter@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": item_id,
            "startDate": "10-01-2030",
            "endDate": "2030-01-12"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_DATE"


def test_rental_request_invalid_date_range(client):
    owner_headers = _register_and_login(
        client, "range_owner@example.com"
    )
    renter_headers = _register_and_login(
        client, "range_renter@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": item_id,
            "startDate": "2030-01-12",
            "endDate": "2030-01-10"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_DATE_RANGE"


def test_owner_cannot_rent_own_item(client):
    owner_headers = _register_and_login(
        client, "self_rent_owner@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    response = client.post(
        "/api/v1/rental-requests",
        headers=owner_headers,
        json={
            "itemId": item_id,
            "startDate": "2030-01-10",
            "endDate": "2030-01-12"
        }
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_RENTAL"


def test_duplicate_pending_rental_request_conflict(client):
    owner_headers = _register_and_login(
        client, "duplicate_owner@example.com"
    )
    renter_headers = _register_and_login(
        client, "duplicate_renter@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    first_response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": item_id,
            "startDate": "2030-01-10",
            "endDate": "2030-01-12"
        }
    )
    assert first_response.status_code == 201

    second_response = client.post(
        "/api/v1/rental-requests",
        headers=renter_headers,
        json={
            "itemId": item_id,
            "startDate": "2030-01-11",
            "endDate": "2030-01-13"
        }
    )

    assert second_response.status_code == 409
    assert (
        second_response.get_json()["code"]
        == "RENTAL_REQUEST_CONFLICT"
    )


def test_rental_request_conflicts_with_confirmed_rental(client):
    owner_headers = _register_and_login(
        client, "conflict_owner@example.com"
    )
    renter1_headers = _register_and_login(
        client, "conflict_renter1@example.com"
    )
    renter2_headers = _register_and_login(
        client, "conflict_renter2@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    # First renter creates a request.
    first_request_id = _create_test_rental_request(
        client, renter1_headers, item_id
    )

    # Owner approves the first request.
    approve_response = client.patch(
        f"/api/v1/rental-requests/{first_request_id}",
        headers=owner_headers,
        json={"decision": "APPROVED"}
    )
    assert approve_response.status_code == 200

    # Second renter requests an overlapping period.
    second_response = client.post(
        "/api/v1/rental-requests",
        headers=renter2_headers,
        json={
            "itemId": item_id,
            "startDate": "2030-01-11",
            "endDate": "2030-01-13"
        }
    )

    assert second_response.status_code == 409
    assert (
        second_response.get_json()["code"]
        == "RENTAL_PERIOD_UNAVAILABLE"
    )

def test_create_item_requires_auth(client):
    response = client.post(
        "/api/v1/items",
        json={
            "name": "Test Camera",
            "category": "Cameras",
            "pricePerDay": 200000,
        },
    )

    assert response.status_code == 401


def test_get_item_not_found(client):
    response = client.get(
        "/api/v1/items/00000000-0000-0000-0000-000000000001"
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "ITEM_NOT_FOUND"


def test_update_item_forbidden_for_non_owner(client):
    owner_headers = _register_and_login(
        client, "catalog_owner@example.com"
    )
    other_headers = _register_and_login(
        client, "catalog_other@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    response = client.patch(
        f"/api/v1/items/{item_id}",
        headers=other_headers,
        json={"name": "Updated Camera"},
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN"


def test_owner_can_update_item(client):
    owner_headers = _register_and_login(
        client, "update_owner@example.com"
    )
    item_id = _create_test_item(client, owner_headers)

    response = client.patch(
        f"/api/v1/items/{item_id}",
        headers=owner_headers,
        json={
            "name": "Updated Camera",
            "pricePerDay": 250000,
        },
    )

    assert response.status_code == 200

    data = response.get_json()["data"]
    assert data["name"] == "Updated Camera"
    assert data["pricePerDay"] == 250000


def test_delete_item_forbidden_for_non_owner(client):
    owner_headers = _register_and_login(
        client, "delete_owner@example.com"
    )
    other_headers = _register_and_login(
        client, "delete_other@example.com"
    )

    item_id = _create_test_item(client, owner_headers)

    response = client.delete(
        f"/api/v1/items/{item_id}",
        headers=other_headers,
    )

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN"


def test_owner_can_delete_item(client):
    owner_headers = _register_and_login(
        client, "delete_success@example.com"
    )
    item_id = _create_test_item(client, owner_headers)

    delete_response = client.delete(
        f"/api/v1/items/{item_id}",
        headers=owner_headers,
    )

    assert delete_response.status_code == 204

    get_response = client.get(f"/api/v1/items/{item_id}")
    assert get_response.status_code == 404
    assert get_response.get_json()["code"] == "ITEM_NOT_FOUND"