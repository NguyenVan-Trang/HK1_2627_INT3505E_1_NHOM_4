
import uuid
from datetime import datetime, timezone

from backend.extensions import db


class Rental(db.Model):
    """Confirmed rental transaction."""

    __tablename__ = "rentals"

    rental_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    request_id = db.Column(
        db.String(36),
        db.ForeignKey("rental_requests.request_id"),
        unique=True,
        nullable=False
    )

    item_id = db.Column(
        db.String(36),
        db.ForeignKey("items.item_id"),
        nullable=False,
        index=True
    )

    renter_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    owner_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    start_date = db.Column(
        db.Date,
        nullable=False
    )

    end_date = db.Column(
        db.Date,
        nullable=False
    )

    total_price = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="CONFIRMED"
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
            "end_date >= start_date",
            name="ck_rentals_valid_dates"
        ),
        db.CheckConstraint(
            "total_price >= 0",
            name="ck_rentals_total_price"
        ),
        db.CheckConstraint(
            "status IN ('CONFIRMED', 'ACTIVE', 'COMPLETED', 'CANCELLED')",
            name="ck_rentals_status"
        ),
    )

    rental_request = db.relationship(
        "RentalRequest",
        backref=db.backref("rental", uselist=False),
        foreign_keys=[request_id]
    )

    item = db.relationship(
        "Item",
        backref=db.backref("rentals", lazy=True)
    )

    renter = db.relationship(
        "User",
        backref=db.backref("rentals_as_renter", lazy=True),
        foreign_keys=[renter_id]
    )

    owner = db.relationship(
        "User",
        backref=db.backref("rentals_as_owner", lazy=True),
        foreign_keys=[owner_id]
    )

    def __repr__(self):
        return f"<Rental {self.rental_id}>"
