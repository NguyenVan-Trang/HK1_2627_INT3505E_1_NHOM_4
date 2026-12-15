"""Item photos over HTTP: upload, list, serve and delete."""

import io
import os

import pytest

from backend.app import create_app
from backend.marketplace.extensions import db
from backend.marketplace.modules.catalog import service as catalog_service
from backend.marketplace.modules.catalog.images import (
    MAX_IMAGE_BYTES,
    MAX_IMAGES_PER_ITEM,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 40
UNKNOWN_UUID = "00000000-0000-4000-8000-000000000001"


@pytest.fixture()
def upload_dir(tmp_path):
    return tmp_path / "uploads"


@pytest.fixture()
def app(upload_dir):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "rentmate-test-secret-key-at-least-32-bytes",
        "UPLOAD_FOLDER": str(upload_dir),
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


def _login(client, email):
    password = "RentMateTest123"
    client.post(
        "/api/v1/auth/register",
        json={"fullName": email.split("@")[0], "email": email,
              "password": password},
    )
    token = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    ).get_json()["data"]["accessToken"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def owner(client):
    return _login(client, "owner@example.com")


@pytest.fixture()
def outsider(client):
    return _login(client, "outsider@example.com")


@pytest.fixture()
def item_id(client, owner):
    return _create_item(client, owner, "Test Camera")


def _create_item(client, headers, name):
    return client.post(
        "/api/v1/items",
        headers=headers,
        json={"name": name, "category": "Cameras", "pricePerDay": 200000},
    ).get_json()["data"]["itemId"]


def _upload(client, item_id, headers, files):
    return client.post(
        f"/api/v1/items/{item_id}/images",
        headers=headers,
        data={"images": [(io.BytesIO(content), name) for name, content in files]},
        content_type="multipart/form-data",
    )


def _stored_files(upload_dir):
    folder = upload_dir / "items"
    return sorted(os.listdir(folder)) if folder.exists() else []


def _images(client, item_id):
    return client.get(f"/api/v1/items/{item_id}").get_json()["data"]["images"]


# ---------- upload ----------

def test_new_item_has_no_images(client, item_id):
    assert _images(client, item_id) == []


def test_owner_uploads_images(client, owner, item_id, upload_dir):
    response = _upload(
        client, item_id, owner, [("front.png", PNG), ("back.jpg", JPEG)]
    )

    assert response.status_code == 201
    created = response.get_json()["data"]
    assert [image["position"] for image in created] == [0, 1]
    assert created[0]["url"].startswith("/uploads/items/")
    assert created[0]["url"].endswith(".png")
    assert created[1]["url"].endswith(".jpg")
    assert len(_stored_files(upload_dir)) == 2


def test_client_filename_is_not_used_on_disk(client, owner, item_id, upload_dir):
    _upload(client, item_id, owner, [("../../evil.png", PNG)])

    [stored] = _stored_files(upload_dir)
    assert "evil" not in stored
    assert not (upload_dir.parent / "evil.png").exists()


def test_images_appear_in_item_detail_and_list(client, owner, item_id):
    created = _upload(client, item_id, owner, [("a.png", PNG)]).get_json()["data"]

    assert _images(client, item_id) == created
    listed = client.get("/api/v1/items").get_json()["data"]
    assert listed[0]["images"] == created


def test_later_uploads_continue_positions(client, owner, item_id):
    _upload(client, item_id, owner, [("a.png", PNG)])
    second = _upload(client, item_id, owner, [("b.png", PNG), ("c.png", PNG)])

    assert [i["position"] for i in second.get_json()["data"]] == [1, 2]


def test_uploaded_file_is_served(client, owner, item_id):
    url = _upload(client, item_id, owner, [("a.png", PNG)]).get_json()["data"][0]["url"]

    response = client.get(url)

    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert response.data == PNG
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    response.close()


def test_upload_requires_login(client, item_id):
    response = _upload(client, item_id, {}, [("a.png", PNG)])

    assert response.status_code == 401
    assert response.get_json()["code"] == "UNAUTHORIZED"


def test_only_owner_can_upload(client, outsider, item_id, upload_dir):
    response = _upload(client, item_id, outsider, [("a.png", PNG)])

    assert response.status_code == 403
    assert response.get_json()["code"] == "FORBIDDEN"
    assert _stored_files(upload_dir) == []


def test_upload_to_unknown_item(client, owner):
    response = _upload(client, UNKNOWN_UUID, owner, [("a.png", PNG)])

    assert response.status_code == 404
    assert response.get_json()["code"] == "ITEM_NOT_FOUND"


def test_upload_with_invalid_item_id(client, owner):
    response = _upload(client, "not-a-uuid", owner, [("a.png", PNG)])

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_ITEM_ID"


def test_upload_without_files(client, owner, item_id):
    response = client.post(
        f"/api/v1/items/{item_id}/images",
        headers=owner,
        data={},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "NO_IMAGES"


def test_upload_with_json_body(client, owner, item_id):
    response = client.post(
        f"/api/v1/items/{item_id}/images",
        headers=owner,
        json={"images": ["a.png"]},
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "NO_IMAGES"


def test_non_image_is_rejected(client, owner, item_id, upload_dir):
    response = _upload(client, item_id, owner, [("notes.png", b"plain text")])

    assert response.status_code == 400
    body = response.get_json()
    assert body["code"] == "INVALID_IMAGE"
    assert "notes.png" in body["message"]
    assert _stored_files(upload_dir) == []


def test_one_bad_file_rejects_the_whole_batch(client, owner, item_id, upload_dir):
    response = _upload(
        client, item_id, owner, [("good.png", PNG), ("bad.png", b"text")]
    )

    assert response.status_code == 400
    assert _stored_files(upload_dir) == []
    assert _images(client, item_id) == []


def test_image_over_size_limit(client, owner, item_id, upload_dir):
    too_big = PNG + b"\x00" * (MAX_IMAGE_BYTES - len(PNG) + 1)

    response = _upload(client, item_id, owner, [("big.png", too_big)])

    assert response.status_code == 413
    assert response.get_json()["code"] == "IMAGE_TOO_LARGE"
    assert _stored_files(upload_dir) == []


def test_request_over_body_limit(app, client, owner, item_id):
    app.config["MAX_CONTENT_LENGTH"] = 1024

    response = _upload(client, item_id, owner, [("a.png", PNG + b"\x00" * 2048)])

    assert response.status_code == 413
    assert set(response.get_json()) == {"code", "message"}


def test_item_can_hold_the_maximum(client, owner, item_id):
    files = [(f"{n}.png", PNG) for n in range(MAX_IMAGES_PER_ITEM)]

    response = _upload(client, item_id, owner, files)

    assert response.status_code == 201
    assert len(_images(client, item_id)) == MAX_IMAGES_PER_ITEM


def test_more_than_maximum_in_one_request(client, owner, item_id, upload_dir):
    files = [(f"{n}.png", PNG) for n in range(MAX_IMAGES_PER_ITEM + 1)]

    response = _upload(client, item_id, owner, files)

    assert response.status_code == 409
    assert response.get_json()["code"] == "IMAGE_LIMIT_EXCEEDED"
    assert _stored_files(upload_dir) == []


def test_upload_past_maximum_is_rejected(client, owner, item_id, upload_dir):
    files = [(f"{n}.png", PNG) for n in range(MAX_IMAGES_PER_ITEM)]
    _upload(client, item_id, owner, files)

    response = _upload(client, item_id, owner, [("extra.png", PNG)])

    assert response.status_code == 409
    assert response.get_json()["code"] == "IMAGE_LIMIT_EXCEEDED"
    assert len(_stored_files(upload_dir)) == MAX_IMAGES_PER_ITEM


def test_files_are_removed_when_saving_fails(
    app, client, owner, item_id, upload_dir, monkeypatch
):
    # Return the JSON 500 instead of raising into the test.
    app.config["PROPAGATE_EXCEPTIONS"] = False
    real_save = catalog_service.save_image_file
    calls = []

    def save_then_fail(content, extension):
        calls.append(extension)
        if len(calls) == 2:
            raise OSError("disk full")
        return real_save(content, extension)

    monkeypatch.setattr(catalog_service, "save_image_file", save_then_fail)

    response = _upload(client, item_id, owner, [("a.png", PNG), ("b.png", PNG)])

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"
    assert _stored_files(upload_dir) == []
    assert _images(client, item_id) == []


# ---------- delete ----------

def test_owner_deletes_image(client, owner, item_id, upload_dir):
    created = _upload(
        client, item_id, owner, [("a.png", PNG), ("b.png", PNG), ("c.png", PNG)]
    ).get_json()["data"]

    response = client.delete(
        f"/api/v1/items/{item_id}/images/{created[0]['imageId']}",
        headers=owner,
    )

    assert response.status_code == 204
    remaining = _images(client, item_id)
    assert [i["imageId"] for i in remaining] == [
        created[1]["imageId"], created[2]["imageId"]
    ]
    assert [i["position"] for i in remaining] == [0, 1]
    assert len(_stored_files(upload_dir)) == 2
    assert client.get(created[0]["url"]).status_code == 404


def test_only_owner_can_delete_image(client, owner, outsider, item_id):
    image_id = _upload(
        client, item_id, owner, [("a.png", PNG)]
    ).get_json()["data"][0]["imageId"]

    response = client.delete(
        f"/api/v1/items/{item_id}/images/{image_id}", headers=outsider
    )

    assert response.status_code == 403
    assert len(_images(client, item_id)) == 1


def test_image_of_another_item_is_not_found(client, owner, item_id):
    other_item = _create_item(client, owner, "Other Camera")
    image_id = _upload(
        client, other_item, owner, [("a.png", PNG)]
    ).get_json()["data"][0]["imageId"]

    response = client.delete(
        f"/api/v1/items/{item_id}/images/{image_id}", headers=owner
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "IMAGE_NOT_FOUND"
    assert len(_images(client, other_item)) == 1


def test_delete_unknown_image(client, owner, item_id):
    response = client.delete(
        f"/api/v1/items/{item_id}/images/{UNKNOWN_UUID}", headers=owner
    )

    assert response.status_code == 404
    assert response.get_json()["code"] == "IMAGE_NOT_FOUND"


def test_delete_with_invalid_image_id(client, owner, item_id):
    response = client.delete(
        f"/api/v1/items/{item_id}/images/not-a-uuid", headers=owner
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_IMAGE_ID"


def test_delete_requires_login(client, item_id):
    response = client.delete(f"/api/v1/items/{item_id}/images/{UNKNOWN_UUID}")

    assert response.status_code == 401


# ---------- serving ----------

def test_unknown_file_is_not_found(client):
    assert client.get("/uploads/items/missing.png").status_code == 404


def test_path_outside_upload_folder_is_refused(client, upload_dir):
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / "secret.txt").write_text("secret")

    response = client.get("/uploads/items/../secret.txt")

    assert response.status_code == 404
