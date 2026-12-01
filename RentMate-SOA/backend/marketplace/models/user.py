
from datetime import datetime, timezone

from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

from backend.marketplace.extensions import db


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.String(36), primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(32))
    role = db.Column(db.String(16), nullable=False, default="USER")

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

    assets = db.relationship("Asset", back_populates="owner")

    rental_requests = db.relationship(
        "RentalRequest",
        back_populates="renter",
    )

    rentals_as_renter = db.relationship(
        "Rental",
        foreign_keys="Rental.renter_id",
        back_populates="renter",
    )

    rentals_as_owner = db.relationship(
        "Rental",
        foreign_keys="Rental.owner_id",
        back_populates="owner",
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "userId": self.user_id,
            "fullName": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }
