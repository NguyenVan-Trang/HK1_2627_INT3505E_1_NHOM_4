from flask import Flask

from backend.config import config_by_name
from backend.extensions import init_extensions
from backend.routes.health_routes import health_bp
from backend.app import api_bp


def create_app(config_name="development"):
    """Application Factory for RentMate."""

    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config_by_name[config_name])

    # Initialize extensions
    init_extensions(app)

    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(health_bp)

    return app