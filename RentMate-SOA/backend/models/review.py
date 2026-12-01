
import uuid
from datetime import datetime, timezone

from backend.extensions import db


class Review(db.Model):
    """Review for an item or an owner after a rental."""

    __tablename__ = "reviews"

    review_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    rental_id = db.Column(
        db.String(36),
        db.ForeignKey("rentals.rental_id"),
        nullable=False,
        index=True
    )

    reviewer_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    target_item_id = db.Column(
        db.String(36),
        db.ForeignKey("items.item_id"),
        nullable=True
    )

    target_user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    review_type = db.Column(
        db.String(20),
        nullable=False
    )

    rating = db.Column(
        db.Integer,
        nullable=False
    )

    comment = db.Column(
        db.Text,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.CheckConstraint(
            "rating BETWEEN 1 AND 5",
            name="ck_reviews_rating"
        ),
        db.CheckConstraint(
            """
            (
                review_type = 'ITEM'
                AND target_item_id IS NOT NULL
                AND target_user_id IS NULL
            )
            OR
            (
                review_type = 'OWNER'
                AND target_user_id IS NOT NULL
                AND target_item_id IS NULL
            )
            """,
            name="ck_reviews_target"
        ),
        db.UniqueConstraint(
            "rental_id",
            "reviewer_id",
            "review_type",
            name="uq_reviews_rental_reviewer_type"
        ),
    )

    rental = db.relationship(
        "Rental",
        backref=db.backref("reviews", lazy=True)
    )

    reviewer = db.relationship(
        "User",
        foreign_keys=[reviewer_id],
        backref=db.backref("reviews_written", lazy=True)
    )

    target_item = db.relationship(
        "Item",
        foreign_keys=[target_item_id],
        backref=db.backref("reviews_received", lazy=True)
    )

    target_user = db.relationship(
        "User",
        foreign_keys=[target_user_id],
        backref=db.backref("reviews_as_target", lazy=True)
    )

    def __repr__(self):
        return f"<Review {self.review_id}>"
