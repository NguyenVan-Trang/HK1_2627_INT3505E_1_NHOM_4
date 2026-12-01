
import uuid
from datetime import datetime, timezone

from backend.extensions import db


class Item(db.Model):
    """Item available for rent."""

    __tablename__ = "items"

    item_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    owner_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    category = db.Column(
        db.String(100),
        nullable=False
    )

    price_per_day = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    deposit = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="ACTIVE"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.CheckConstraint(
            "price_per_day >= 0",
            name="ck_items_price_non_negative"
        ),
        db.CheckConstraint(
            "deposit >= 0",
            name="ck_items_deposit_non_negative"
        ),
        db.CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE')",
            name="ck_items_status"
        ),
    )

    owner = db.relationship(
        "User",
        backref=db.backref("items", lazy=True)
    )

    def __repr__(self):
        return f"<Item {self.name}>"
