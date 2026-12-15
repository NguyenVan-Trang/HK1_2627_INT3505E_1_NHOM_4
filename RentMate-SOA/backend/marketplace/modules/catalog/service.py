from uuid import uuid4

from sqlalchemy import func, select

from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, AssetImage, Category, User
from backend.marketplace.modules.catalog.images import (
    MAX_IMAGES_PER_ITEM,
    delete_image_file,
    save_image_file,
)


class AssetNotFound(Exception):
    pass


class AssetOwnerMismatch(Exception):
    pass


class DemoUserNotSeeded(Exception):
    pass


class ImageLimitExceeded(Exception):
    pass


class ImageNotFound(Exception):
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


def _owned_asset(asset_id, owner_id):
    asset = db.session.get(Asset, asset_id)
    if asset is None:
        raise AssetNotFound
    if asset.owner_id != owner_id:
        raise AssetOwnerMismatch
    return asset


def add_asset_images(asset_id, owner_id, uploads):
    """Attach checked uploads, a list of (bytes, extension), to an item.

    The files are written only after ownership and the per-item limit are
    checked; if the database write fails they are removed again.
    """
    saved_urls = []
    try:
        with db.session.begin():
            asset = _owned_asset(asset_id, owner_id)
            if len(asset.images) + len(uploads) > MAX_IMAGES_PER_ITEM:
                raise ImageLimitExceeded

            next_position = max(
                (image.position for image in asset.images), default=-1
            ) + 1
            created = []
            for offset, (content, extension) in enumerate(uploads):
                url = save_image_file(content, extension)
                saved_urls.append(url)
                image = AssetImage(
                    image_id=str(uuid4()),
                    asset_id=asset.asset_id,
                    image_url=url,
                    position=next_position + offset,
                )
                db.session.add(image)
                created.append(image)
            db.session.flush()
    except Exception:
        for url in saved_urls:
            delete_image_file(url)
        raise

    return created


def delete_asset_image(asset_id, image_id, owner_id):
    with db.session.begin():
        asset = _owned_asset(asset_id, owner_id)
        image = db.session.get(AssetImage, image_id)
        if image is None or image.asset_id != asset.asset_id:
            raise ImageNotFound

        image_url = image.image_url
        asset.images.remove(image)
        for position, remaining in enumerate(asset.images):
            remaining.position = position
        db.session.flush()

    delete_image_file(image_url)
