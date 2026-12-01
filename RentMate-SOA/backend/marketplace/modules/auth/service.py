
from uuid import uuid4

from sqlalchemy import func, select
from flask_jwt_extended import create_access_token

from backend.marketplace.extensions import db
from backend.marketplace.models import User


class EmailAlreadyExists(Exception):
    pass


class InvalidCredentials(Exception):
    pass


def register_user(data):
    email = data["email"].strip().lower()

    existing_user = db.session.scalar(
        select(User).where(func.lower(User.email) == email)
    )

    if existing_user is not None:
        raise EmailAlreadyExists

    user = User(
        user_id=str(uuid4()),
        full_name=data["fullName"].strip(),
        email=email,
        phone=data.get("phone"),
        role="USER",
    )
    user.set_password(data["password"])

    db.session.add(user)
    db.session.commit()

    return user


def login_user(email, password):
    email = email.strip().lower()

    user = db.session.scalar(
        select(User).where(func.lower(User.email) == email)
    )

    if user is None or not user.check_password(password):
        raise InvalidCredentials

    access_token = create_access_token(
        identity=user.user_id,
        additional_claims={
            "role": user.role,
            "email": user.email,
        },
    )

    return user, access_token
