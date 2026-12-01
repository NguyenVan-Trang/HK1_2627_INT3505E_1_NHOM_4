
from sqlalchemy import inspect

from backend import create_app
from backend.extensions import db
import backend.models


def verify_database():
    app = create_app()

    with app.app_context():
        inspector = inspect(db.engine)

        print("DATABASE VERIFICATION")
        print("=" * 50)

        tables = inspector.get_table_names()
        print("Tables:", sorted(tables))

        for table_name in sorted(tables):
            print(f"\nTABLE: {table_name}")
            print("-" * 40)

            columns = inspector.get_columns(table_name)
            print("Columns:")
            for column in columns:
                print(
                    f"  - {column['name']}: {column['type']}"
                    f" | nullable={column['nullable']}"
                )

            foreign_keys = inspector.get_foreign_keys(table_name)
            print("Foreign Keys:")
            for fk in foreign_keys:
                print(
                    f"  - {fk['constrained_columns']}"
                    f" -> {fk['referred_table']}"
                    f"({fk['referred_columns']})"
                )

            unique_constraints = inspector.get_unique_constraints(table_name)
            print("Unique Constraints:")
            for constraint in unique_constraints:
                print(f"  - {constraint['column_names']}")

            check_constraints = inspector.get_check_constraints(table_name)
            print("Check Constraints:")
            for constraint in check_constraints:
                print(f"  - {constraint['name']}")

        print("\nDatabase verification completed.")


if __name__ == "__main__":
    verify_database()
