from datetime import datetime, timezone

from backend.marketplace.extensions import db


REVIEW_TYPES = ("ITEM", "OWNER")


class Review(db.Model):
    __tablename__ = "reviews"
    __table_args__ = (
        db.CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="ck_reviews_rating_range",
        ),
        db.CheckConstraint(
            "review_type IN ('ITEM', 'OWNER')",
            name="ck_reviews_type",
        ),
        # An ITEM review targets an asset only; an OWNER review targets a user only.
        db.CheckConstraint(
            "(review_type = 'ITEM' AND target_asset_id IS NOT NULL "
            "AND target_user_id IS NULL) OR "
            "(review_type = 'OWNER' AND target_user_id IS NOT NULL "
            "AND target_asset_id IS NULL)",
            name="ck_reviews_target_matches_type",
        ),
        # One review per reviewer, per rental, per review type.
        db.UniqueConstraint(
            "rental_id",
            "reviewer_id",
            "review_type",
            name="uq_reviews_rental_reviewer_type",
        ),
    )

    review_id = db.Column(db.String(36), primary_key=True)

    rental_id = db.Column(
        db.String(36),
        db.ForeignKey("rentals.rental_id"),
        nullable=False,
        index=True,
    )

    reviewer_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True,
    )

    target_asset_id = db.Column(
        db.String(36),
        db.ForeignKey("assets.asset_id"),
        nullable=True,
        index=True,
    )

    target_user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=True,
        index=True,
    )

    review_type = db.Column(db.String(16), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False, default="")

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    rental = db.relationship("Rental")
    reviewer = db.relationship("User", foreign_keys=[reviewer_id])

    def to_api_dict(self):
        created_at = self.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        return {
            "reviewId": self.review_id,
            "rentalId": self.rental_id,
            "reviewerId": self.reviewer_id,
            "reviewerName": self.reviewer.full_name if self.reviewer else None,
            "reviewType": self.review_type,
            "targetItemId": self.target_asset_id,
            "targetUserId": self.target_user_id,
            "rating": self.rating,
            "comment": self.comment,
            "createdAt": created_at.isoformat(),
        }
