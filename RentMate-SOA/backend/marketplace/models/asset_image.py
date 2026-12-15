from datetime import datetime, timezone

from backend.marketplace.extensions import db


class AssetImage(db.Model):
    __tablename__ = "asset_images"

    image_id = db.Column(db.String(36), primary_key=True)
    asset_id = db.Column(
        db.String(36),
        db.ForeignKey("assets.asset_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_url = db.Column(db.String(2048), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    asset = db.relationship("Asset", back_populates="images")

    def to_api_dict(self):
        return {
            "imageId": self.image_id,
            "url": self.image_url,
            "position": self.position,
        }
