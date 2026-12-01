from flask_cors import CORS


def init_extensions(app):
    """Initialize Flask extensions."""

    CORS(app)