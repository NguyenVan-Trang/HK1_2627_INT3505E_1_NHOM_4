from datetime import datetime, timezone

from backend.marketplace.extensions import db


class RentalRequest(db.Model):
    __tablename__ = "rental_requests"
    __table_args__ = (
        db.CheckConstraint(
            "end_date > start_date",
            name="ck_rental_requests_date_range",
        ),
        db.CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_rental_requests_status",
        ),
    )

    request_id = db.Column(db.String(36), primary_key=True)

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

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)

    status = db.Column(
        db.String(16),
        nullable=False,
        default="PENDING",
        index=True,
    )

    message = db.Column(db.Text, nullable=False, default="")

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

    asset = db.relationship("Asset", back_populates="rental_requests")
    renter = db.relationship("User", back_populates="rental_requests")

    rental = db.relationship(
        "Rental",
        back_populates="rental_request",
        uselist=False,
    )