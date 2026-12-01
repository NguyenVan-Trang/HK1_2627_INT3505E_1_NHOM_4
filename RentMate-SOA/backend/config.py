import os


class Config:
    """Base configuration for RentMate."""

    SECRET_KEY = os.getenv("SECRET_KEY", "rentmate-dev-secret-key")
    JSON_SORT_KEYS = False


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}