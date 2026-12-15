from sqlalchemy import func
from sqlalchemy.orm import joinedload, selectinload

from backend.marketplace.extensions import db
from backend.marketplace.models import Asset, Category


def list_active_assets(keyword, category_name, sort_by, descending, offset, limit):
    query = (
        db.session.query(Asset)
        .join(Category)
        .options(joinedload(Asset.category))
        .filter(Asset.status == "ACTIVE")
    )

    if keyword:
        query = query.filter(func.lower(Asset.name).contains(keyword))

    if category_name:
        query = query.filter(func.lower(Category.name) == category_name)

    total = query.count()

    if sort_by == "pricePerDay":
        sort_column = Asset.price_per_day
    elif sort_by == "createdAt":
        sort_column = Asset.created_at
    else:
        sort_column = None

    if sort_column is not None:
        query = query.order_by(
            sort_column.desc() if descending else sort_column.asc()
        )

    # Load every listed item's photos in one extra query, not one per item.
    assets = (
        query.options(selectinload(Asset.images))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return assets, total


def find_asset(asset_id):
    return db.session.get(Asset, asset_id)
