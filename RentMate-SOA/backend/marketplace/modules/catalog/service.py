from uuid import uuid4

from sqlalchemy import func, select

from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, Category, User


class AssetNotFound(Exception):
    pass


class AssetOwnerMismatch(Exception):
    pass


class DemoUserNotSeeded(Exception):
    pass


def _find_or_create_category(name):
    category = db.session.scalar(
        select(Category).where(func.lower(Category.name) == name.casefold())
    )
    if category is None:
        category = Category(category_id=str(uuid4()), name=name)
        db.session.add(category)
        db.session.flush()
    return category


def create_asset(owner_id, data):
    with db.session.begin():
        owner = db.session.get(User, owner_id)
        if owner is None:
            raise DemoUserNotSeeded

        category = _find_or_create_category(data["category"].strip())
        asset = Asset(
            asset_id=str(uuid4()),
            owner_id=owner.user_id,
            category_id=category.category_id,
            name=data["name"].strip(),
            description=data.get("description", "").strip(),
            price_per_day=data["pricePerDay"],
            deposit=data.get("deposit", 0),
            status="ACTIVE",
        )
        db.session.add(asset)
        db.session.flush()

    return asset


def update_asset(asset_id, owner_id, data):
    with db.session.begin():
        asset = db.session.get(Asset, asset_id)
        if asset is None:
            raise AssetNotFound
        if asset.owner_id != owner_id:
            raise AssetOwnerMismatch

        if "category" in data:
            category = _find_or_create_category(data["category"].strip())
            asset.category_id = category.category_id

        fields = {
            "name": "name",
            "description": "description",
            "pricePerDay": "price_per_day",
            "deposit": "deposit",
            "status": "status",
        }
        for request_field, model_field in fields.items():
            if request_field in data:
                value = data[request_field]
                setattr(
                    asset,
                    model_field,
                    value.strip()
                    if request_field in ("name", "description")
                    else value,
                )

        db.session.flush()

    return asset


def deactivate_asset(asset_id, owner_id):
    with db.session.begin():
        asset = db.session.get(Asset, asset_id)
        if asset is None:
            raise AssetNotFound
        if asset.owner_id != owner_id:
            raise AssetOwnerMismatch
        asset.status = "INACTIVE"
        db.session.flush()
