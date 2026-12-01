
from backend import create_app
from backend.extensions import db
import backend.models


def init_database():
    app = create_app()

    with app.app_context():
        db.create_all()

        print("Database initialized successfully!")
        print("Created tables:")

        for table_name in sorted(db.metadata.tables.keys()):
            print(f"- {table_name}")


if __name__ == "__main__":
    init_database()
