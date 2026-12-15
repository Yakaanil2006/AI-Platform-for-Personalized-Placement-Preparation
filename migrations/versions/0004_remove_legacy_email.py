"""Remove the legacy column after all backends use independent usernames.

Apply to an existing PostgreSQL deployment only after confirming its health
response contains account_schema=independent-username-v1.
"""

from importlib import import_module

from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().dialect.name == "sqlite":
        return
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("SET LOCAL statement_timeout = '30s'")
    op.execute("DROP TRIGGER sync_user_login_identifiers ON users")
    op.execute("DROP FUNCTION sync_user_login_identifiers()")
    op.drop_column("users", "email")


def downgrade():
    if op.get_context().dialect.name == "sqlite":
        return
    op.add_column("users", sa.Column("email", sa.String(254)))
    op.execute("UPDATE users SET email = username")
    op.alter_column("users", "email", nullable=False)
    op.create_unique_constraint("uq_users_email", "users", ["email"])
    import_module("migrations.versions.0003_independent_username").create_sync_trigger()
