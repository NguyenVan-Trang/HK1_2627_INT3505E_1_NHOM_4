
import uuid
from datetime import datetime, timezone

from backend.extensions import db


class RentalRequest(db.Model):
    """Rental request submitted by a renter."""

    __tablename__ = "rental_requests"

    request_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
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

    start_date = db.Column(
        db.Date,
        nullable=False
    )

    end_date = db.Column(
        db.Date,
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="PENDING"
    )

    owner_note = db.Column(
        db.Text,
        nullable=True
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
            name="ck_rental_requests_valid_dates"
        ),
        db.CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_rental_requests_status"
        ),
    )

    item = db.relationship(
        "Item",
        backref=db.backref("rental_requests", lazy=True)
    )

    renter = db.relationship(
        "User",
        backref=db.backref("rental_requests_created", lazy=True),
        foreign_keys=[renter_id]
    )

    def __repr__(self):
        return f"<RentalRequest {self.request_id}>"
