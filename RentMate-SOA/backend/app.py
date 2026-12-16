import os

from flask import Blueprint, Flask, jsonify
from flask_cors import CORS

from backend.marketplace.errors import register_error_handlers
from backend.marketplace.extensions import db, migrate, jwt
from backend.marketplace.modules.catalog import catalog_api
from backend.marketplace.modules.catalog.images import media_api
from backend.marketplace.modules.auth import auth_api
from backend.marketplace.modules.rental import rental_api
from backend.marketplace.modules.review import review_api
from backend.marketplace.observability import init_observability
from backend.marketplace.seed_data import seed_marketplace


legacy_api = Blueprint("legacy_api", __name__)


@legacy_api.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "RentMate Backend is running",
        "version": "1.0.0",
    }), 200


@legacy_api.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy"}), 200


def create_app(test_config=None):
    flask_app = Flask(__name__)

    database_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "rentmate.sqlite3",
    )

    database_uri = os.environ.get("DATABASE_URL") or (
        "sqlite:///" + database_path.replace("\\", "/")
    )

    flask_app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            "local-development-key",
        ),
        JWT_SECRET_KEY=os.environ.get(
            "JWT_SECRET_KEY",
            os.environ.get("SECRET_KEY", "local-development-key"),
        ),
        JWT_ACCESS_TOKEN_EXPIRES=3600,
        SQLALCHEMY_DATABASE_URI=database_uri,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER") or os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "uploads",
        ),
        # Room for MAX_IMAGES_PER_ITEM photos of MAX_IMAGE_BYTES each plus
        # form overhead; larger requests get 413 before reaching a route.
        MAX_CONTENT_LENGTH=41 * 1024 * 1024,
    )

    if test_config:
        flask_app.config.update(test_config)

    db.init_app(flask_app)
    jwt.init_app(flask_app)

    migrate.init_app(
        flask_app,
        db,
        directory=os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "migrations",
        ),
    )

    CORS(flask_app)
    register_error_handlers(flask_app)
    init_observability(flask_app)

    flask_app.register_blueprint(legacy_api)
    flask_app.register_blueprint(catalog_api)
    flask_app.register_blueprint(media_api)
    flask_app.register_blueprint(auth_api)
    flask_app.register_blueprint(rental_api)
    flask_app.register_blueprint(review_api)

    @flask_app.cli.command("seed-data")
    def seed_data_command():
        counts = seed_marketplace()
        print(
            "Seed complete: "
            f"{counts['users_created']} users, "
            f"{counts['categories_created']} categories, "
            f"{counts['assets_created']} assets, "
            f"{counts['rentals_created']} rentals, "
            f"{counts['reviews_created']} reviews created."
        )

    return flask_app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)