from datetime import datetime, timezone

from backend.marketplace.extensions import db


class Rental(db.Model):
    __tablename__ = "rentals"
    __table_args__ = (
        db.CheckConstraint(
            "end_date > start_date",
            name="ck_rentals_date_range",
        ),
        db.CheckConstraint(
            "status IN ('CONFIRMED', 'ACTIVE', 'COMPLETED', 'CANCELLED')",
            name="ck_rentals_status",
        ),
        db.UniqueConstraint(
            "request_id",
            name="uq_rentals_request_id",
        ),
    )

    rental_id = db.Column(db.String(36), primary_key=True)

    request_id = db.Column(
        db.String(36),
        db.ForeignKey("rental_requests.request_id"),
        nullable=False,
    )

    asset_id = db.Column(
        db.String(36),
        db.ForeignKey("assets.asset_id"),
        nullable=False,
        index=True,
    )

    renter_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True,
    )

    owner_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True,
    )

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)

    status = db.Column(
        db.String(16),
        nullable=False,
        default="CONFIRMED",
        index=True,
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    rental_request = db.relationship(
        "RentalRequest",
        back_populates="rental",
    )

    asset = db.relationship("Asset", back_populates="rentals")

    renter = db.relationship(
        "User",
        foreign_keys=[renter_id],
        back_populates="rentals_as_renter",
    )

    owner = db.relationship(
        "User",
        foreign_keys=[owner_id],
        back_populates="rentals_as_owner",
    )