import unittest

from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine

from scripts.prepare_database import prepare_database


class PrepareDatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.metadata = MetaData()
        self.users = Table(
            "users",
            self.metadata,
            Column("id", Integer, primary_key=True),
            Column("name", String(50), nullable=False),
        )
        self.stamped_revisions = []

    def tearDown(self):
        self.engine.dispose()

    def stamp(self, revision):
        self.stamped_revisions.append(revision)

    def test_stamps_existing_database_only_when_schema_matches(self):
        self.metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"
            )

        self.assertTrue(
            prepare_database(self.engine, self.metadata, self.stamp)
        )
        self.assertEqual(self.stamped_revisions, ["head"])

    def test_does_not_stamp_empty_database(self):
        self.assertFalse(
            prepare_database(self.engine, self.metadata, self.stamp)
        )
        self.assertEqual(self.stamped_revisions, [])

    def test_does_not_restamp_database_with_revision(self):
        self.metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"
            )
            connection.exec_driver_sql(
                "INSERT INTO alembic_version (version_num) VALUES ('current')"
            )

        self.assertFalse(
            prepare_database(self.engine, self.metadata, self.stamp)
        )
        self.assertEqual(self.stamped_revisions, [])

    def test_refuses_to_stamp_mismatched_database(self):
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)"
            )

        with self.assertRaisesRegex(RuntimeError, "does not exactly match"):
            prepare_database(self.engine, self.metadata, self.stamp)
        self.assertEqual(self.stamped_revisions, [])


if __name__ == "__main__":
    unittest.main()
