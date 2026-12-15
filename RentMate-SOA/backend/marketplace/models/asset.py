from datetime import datetime, timezone

from backend.marketplace.extensions import db


class Asset(db.Model):
    __tablename__ = "assets"
    __table_args__ = (
        db.CheckConstraint("price_per_day >= 0", name="ck_assets_price_nonnegative"),
        db.CheckConstraint("deposit >= 0", name="ck_assets_deposit_nonnegative"),
        db.CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE')",
            name="ck_assets_status",
        ),
    )

    asset_id = db.Column(db.String(36), primary_key=True)
    owner_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True,
    )
    category_id = db.Column(
        db.String(36),
        db.ForeignKey("categories.category_id"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text)
    price_per_day = db.Column(db.Numeric(12, 2), nullable=False)
    deposit = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    status = db.Column(db.String(16), nullable=False, default="ACTIVE", index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    owner = db.relationship("User", back_populates="assets")
    category = db.relationship("Category", back_populates="assets")
    images = db.relationship(
        "AssetImage",
        back_populates="asset",
        cascade="all, delete-orphan",
        order_by="AssetImage.position",
    )

    rental_requests = db.relationship(
        "RentalRequest",
        back_populates="asset",
    )

    rentals = db.relationship(
        "Rental",
        back_populates="asset",
    )

    def to_api_dict(self):
        created_at = self.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        return {
            "itemId": self.asset_id,
            "ownerId": self.owner_id,
            "name": self.name,
            "description": self.description or "",
            "category": self.category.name,
            "pricePerDay": float(self.price_per_day),
            "deposit": float(self.deposit),
            "status": self.status,
            "createdAt": created_at.isoformat(),
            "images": [image.to_api_dict() for image in self.images],
        }
