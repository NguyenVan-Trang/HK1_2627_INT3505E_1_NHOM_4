
import os

from flask import Flask

from backend.config import config_by_name
from backend.extensions import init_extensions
from backend.routes.health_routes import health_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.admin_routes import admin_bp
from backend.app import api_bp


def create_app(config_name="development"):
    """Application Factory for RentMate."""

    app = Flask(__name__)

    # Load configuration
    app.config.from_object(config_by_name[config_name])

    # Ensure instance directory exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions
    init_extensions(app)

    # Register blueprints
    app.register_blueprint(api_bp)
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    return app
