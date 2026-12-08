
import pytest

from backend.app import create_app
from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, Category, User
from backend.marketplace.modules.catalog.service import (
    AssetNotFound,
    AssetOwnerMismatch,
    DemoUserNotSeeded,
    create_asset,
    update_asset,
    deactivate_asset,
)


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
def users(app):
    with app.app_context():
        owner = User(
            user_id="owner-001",
            full_name="Test Owner",
            email="owner@example.com",
            password_hash="test-hash",
        )

        other_user = User(
            user_id="owner-002",
            full_name="Other Owner",
            email="other@example.com",
            password_hash="test-hash",
        )

        db.session.add_all([owner, other_user])
        db.session.commit()

    return {
        "owner_id": "owner-001",
        "other_owner_id": "owner-002",
    }


@pytest.fixture()
def sample_item(app, users):
    with app.app_context():
        item = create_asset(
            users["owner_id"],
            {
                "name": "Canon Camera",
                "description": "Digital camera",
                "category": "Electronics",
                "pricePerDay": 200000,
                "deposit": 1000000,
            },
        )

        return item.asset_id


def test_create_asset_success(app, users):
    with app.app_context():
        asset = create_asset(
            users["owner_id"],
            {
                "name": "Canon Camera",
                "description": "Digital camera",
                "category": "Electronics",
                "pricePerDay": 200000,
                "deposit": 1000000,
            },
        )

        assert asset.name == "Canon Camera"
        assert asset.owner_id == users["owner_id"]
        assert asset.price_per_day == 200000
        assert asset.deposit == 1000000
        assert asset.status == "ACTIVE"
        assert asset.category.name == "Electronics"


def test_create_asset_creates_category(app, users):
    with app.app_context():
        create_asset(
            users["owner_id"],
            {
                "name": "Laptop",
                "category": "Computers",
                "pricePerDay": 300000,
            },
        )

        category = db.session.query(Category).filter_by(
            name="Computers"
        ).first()

        assert category is not None


def test_create_asset_reuses_existing_category(app, users):
    with app.app_context():
        existing_category = Category(
            category_id="category-001",
            name="Electronics",
        )
        db.session.add(existing_category)
        db.session.commit()

        asset = create_asset(
            users["owner_id"],
            {
                "name": "Camera",
                "category": "electronics",
                "pricePerDay": 100000,
            },
        )

        assert asset.category_id == "category-001"
        assert db.session.query(Category).count() == 1


def test_create_asset_fails_when_owner_not_found(app):
    with app.app_context():
        with pytest.raises(DemoUserNotSeeded):
            create_asset(
                "missing-owner",
                {
                    "name": "Camera",
                    "category": "Electronics",
                    "pricePerDay": 100000,
                },
            )


def test_update_asset_success(app, users, sample_item):
    with app.app_context():
        asset = update_asset(
            sample_item,
            users["owner_id"],
            {
                "name": "Updated Camera",
                "description": "Updated description",
                "pricePerDay": 250000,
                "deposit": 1500000,
            },
        )

        assert asset.name == "Updated Camera"
        assert asset.description == "Updated description"
        assert asset.price_per_day == 250000
        assert asset.deposit == 1500000


def test_update_asset_category(app, users, sample_item):
    with app.app_context():
        asset = update_asset(
            sample_item,
            users["owner_id"],
            {"category": "Photography"},
        )

        assert asset.category.name == "Photography"


def test_update_asset_fails_when_not_found(app, users):
    with app.app_context():
        with pytest.raises(AssetNotFound):
            update_asset(
                "missing-item",
                users["owner_id"],
                {"name": "Updated Camera"},
            )


def test_update_asset_fails_for_non_owner(app, users, sample_item):
    with app.app_context():
        with pytest.raises(AssetOwnerMismatch):
            update_asset(
                sample_item,
                users["other_owner_id"],
                {"name": "Unauthorized Update"},
            )


def test_deactivate_asset_success(app, users, sample_item):
    with app.app_context():
        deactivate_asset(
            sample_item,
            users["owner_id"],
        )

        asset = db.session.get(Asset, sample_item)

        assert asset is not None
        assert asset.status == "INACTIVE"



def test_deactivate_asset_fails_when_not_found(app, users):
    with app.app_context():
        with pytest.raises(AssetNotFound):
            deactivate_asset(
                "missing-item",
                users["owner_id"],
            )


def test_deactivate_asset_fails_for_non_owner(app, users, sample_item):
    with app.app_context():
        with pytest.raises(AssetOwnerMismatch):
            deactivate_asset(
                sample_item,
                users["other_owner_id"],
            )
