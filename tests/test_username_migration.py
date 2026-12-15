"""Check the account-preserving upgrade independently of the application DB."""

import os
import subprocess
import sys

from sqlalchemy import create_engine, inspect, text


def test_username_migration_preserves_accounts(tmp_path):
    url = "sqlite:///" + (tmp_path / "migration.sqlite3").as_posix()
    env = {**os.environ, "APP_MODE": "demo", "DEMO_DATABASE_URL": url}

    def migrate(revision):
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", revision],
                       env=env, check=True, capture_output=True, text=True)

    migrate("0001")
    engine = create_engine(url)
    try:
        with engine.begin() as db:
            db.execute(text("INSERT INTO users (id, email, password, role, name, profile, target, resume) "
                            "VALUES ('admin', 'admin@example.com', 'unchanged-hash', 'administrator', "
                            "'Admin', '{}', '{}', '{}')"))
        migrate("0002")
        assert "username" in {column["name"] for column in inspect(engine).get_columns("users")}
        with engine.begin() as db:
            row = db.execute(text("SELECT id, username, email, password, role FROM users")).one()
            assert tuple(row) == ('admin', 'admin@example.com', 'admin@example.com',
                                  'unchanged-hash', 'administrator')
            db.execute(text("UPDATE users SET email='updated-admin' WHERE id='admin'"))
            assert db.scalar(text("SELECT username FROM users")) == 'updated-admin'
        migrate("head")
        migrate("head")
        columns = {column["name"] for column in inspect(engine).get_columns("users")}
        assert "username" in columns and "email" not in columns
        with engine.begin() as db:
            assert tuple(db.execute(text(
                "SELECT id, username, password, role FROM users"
            )).one()) == ('admin', 'updated-admin', 'unchanged-hash', 'administrator')
            db.execute(text("UPDATE users SET username='independent-admin' WHERE id='admin'"))
            assert db.scalar(text("SELECT username FROM users")) == 'independent-admin'
    finally:
        engine.dispose()
