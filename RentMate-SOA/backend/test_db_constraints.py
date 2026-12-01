
from datetime import date

from sqlalchemy.exc import IntegrityError

from backend import create_app
from backend.extensions import db
from backend.models import User, Item


def run_test(name, operation, should_pass):
    try:
        operation()
        db.session.commit()

        if should_pass:
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name}: Invalid data was accepted")

    except IntegrityError:
        db.session.rollback()

        if should_pass:
            print(f"[FAIL] {name}: Valid data was rejected")
        else:
            print(f"[PASS] {name}")

    except Exception as error:
        db.session.rollback()
        print(f"[ERROR] {name}: {error}")


def test_constraints():
    app = create_app()

    with app.app_context():
        db.create_all()

        # Use unique identifiers for this test run.
        import uuid
        suffix = str(uuid.uuid4())[:8]

        user_id = str(uuid.uuid4())

        user = User(
            user_id=user_id,
            full_name="Test Owner",
            email=f"owner_{suffix}@example.com",
            password_hash="test_hash",
            role="USER"
        )

        run_test(
            "Create valid user",
            lambda: db.session.add(user),
            True
        )

        run_test(
            "Reject duplicate email",
            lambda: db.session.add(
                User(
                    full_name="Duplicate User",
                    email=f"owner_{suffix}@example.com",
                    password_hash="test_hash",
                    role="USER"
                )
            ),
            False
        )

        run_test(
            "Reject invalid user role",
            lambda: db.session.add(
                User(
                    full_name="Invalid Role",
                    email=f"invalid_{suffix}@example.com",
                    password_hash="test_hash",
                    role="INVALID"
                )
            ),
            False
        )

        run_test(
            "Reject item with nonexistent owner",
            lambda: db.session.add(
                Item(
                    owner_id=str(uuid.uuid4()),
                    name="Invalid Item",
                    category="Electronics",
                    price_per_day=100000,
                    deposit=0
                )
            ),
            False
        )

        run_test(
            "Reject negative item price",
            lambda: db.session.add(
                Item(
                    owner_id=user_id,
                    name="Negative Price Item",
                    category="Electronics",
                    price_per_day=-100,
                    deposit=0
                )
            ),
            False
        )

        db.session.remove()


if __name__ == "__main__":
    test_constraints()
