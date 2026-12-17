import sys
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from flask_migrate import stamp
from sqlalchemy import inspect, text


def prepare_database(engine, metadata, stamp_revision):
    inspector = inspect(engine)
    application_tables = set(metadata.tables)
    existing_tables = set(inspector.get_table_names())

    if not existing_tables.intersection(application_tables):
        return False

    if "alembic_version" in existing_tables:
        with engine.connect() as connection:
            revisions = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalars().all()
        if revisions:
            return False

    with engine.connect() as connection:
        differences = compare_metadata(
            MigrationContext.configure(connection),
            metadata,
        )

    if differences:
        raise RuntimeError(
            "The existing database has no migration revision and its schema "
            "does not exactly match the current models. Back up the database "
            "and follow the existing-database migration instructions in README.md. "
            f"Schema differences: {differences}"
        )

    print("Existing database schema matches the current models; recording migration history.")
    stamp_revision(revision="head")
    return True


def main():
    project_root = str(Path(__file__).resolve().parents[1])
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    from app import app
    from extensions import db

    with app.app_context():
        try:
            prepare_database(db.engine, db.metadata, stamp)
        except RuntimeError as error:
            print(f"Database setup failed: {error}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
