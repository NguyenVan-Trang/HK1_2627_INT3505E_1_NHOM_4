from datetime import datetime, timezone

from backend.marketplace.extensions import db


class Category(db.Model):
    __tablename__ = "categories"

    category_id = db.Column(db.String(36), primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    assets = db.relationship("Asset", back_populates="category")
