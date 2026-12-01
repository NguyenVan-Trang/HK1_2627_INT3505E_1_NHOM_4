
import uuid
from datetime import datetime, timezone

from backend.extensions import db


class User(db.Model):
    """User account model."""

    __tablename__ = "users"

    user_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    full_name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    phone = db.Column(
        db.String(20),
        nullable=True
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="USER"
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
            "role IN ('USER', 'ADMIN')",
            name="ck_users_role"
        ),
    )

    def __repr__(self):
        return f"<User {self.email}>"
