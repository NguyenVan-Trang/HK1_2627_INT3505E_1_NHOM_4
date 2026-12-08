
import pytest

from backend.app import create_app
from backend.marketplace.extensions import db
from backend.marketplace.models import User
from backend.marketplace.modules.auth.service import (
    EmailAlreadyExists,
    InvalidCredentials,
    register_user,
    login_user,
)


@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "rentmate-test-secret-key-at-least-32-bytes",
    })

    with app.app_context():
        db.create_all()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def registered_user(app):
    with app.app_context():
        return register_user({
            "fullName": "Test User",
            "email": "tester@example.com",
            "password": "StrongPass123",
            "phone": "0123456789",
        })


def test_register_user_success(app):
    with app.app_context():
        user = register_user({
            "fullName": "Test User",
            "email": "tester@example.com",
            "password": "StrongPass123",
        })

        assert user.user_id is not None
        assert user.full_name == "Test User"
        assert user.email == "tester@example.com"
        assert user.role == "USER"


def test_register_user_normalizes_email_and_name(app):
    with app.app_context():
        user = register_user({
            "fullName": "  Test User  ",
            "email": "  TESTER@EXAMPLE.COM  ",
            "password": "StrongPass123",
        })

        assert user.full_name == "Test User"
        assert user.email == "tester@example.com"


def test_register_user_hashes_password(app):
    with app.app_context():
        password = "StrongPass123"

        user = register_user({
            "fullName": "Test User",
            "email": "tester@example.com",
            "password": password,
        })

        assert user.password_hash != password
        assert user.check_password(password)


def test_register_user_rejects_duplicate_email(app):
    with app.app_context():
        register_user({
            "fullName": "First User",
            "email": "tester@example.com",
            "password": "StrongPass123",
        })

        with pytest.raises(EmailAlreadyExists):
            register_user({
                "fullName": "Second User",
                "email": "TESTER@EXAMPLE.COM",
                "password": "AnotherPass123",
            })


def test_login_user_success(app, registered_user):
    with app.app_context():
        user, access_token = login_user(
            "tester@example.com",
            "StrongPass123",
        )

        assert user.email == "tester@example.com"
        assert access_token
        assert isinstance(access_token, str)


def test_login_user_normalizes_email(app, registered_user):
    with app.app_context():
        user, access_token = login_user(
            "  TESTER@EXAMPLE.COM  ",
            "StrongPass123",
        )

        assert user.email == "tester@example.com"
        assert access_token


def test_login_user_rejects_unknown_email(app):
    with app.app_context():
        with pytest.raises(InvalidCredentials):
            login_user(
                "unknown@example.com",
                "StrongPass123",
            )


def test_login_user_rejects_wrong_password(app, registered_user):
    with app.app_context():
        with pytest.raises(InvalidCredentials):
            login_user(
                "tester@example.com",
                "WrongPassword123",
            )
