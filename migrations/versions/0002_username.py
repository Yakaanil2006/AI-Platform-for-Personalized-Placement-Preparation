"""Expose usernames without breaking older email-based application instances.

The stored generated column always matches email, including writes by an older
backend. Keep the legacy column until all deployments support a later cutover.
"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().dialect.name == "postgresql":
        op.execute("SET LOCAL lock_timeout = '5s'")
        op.execute("SET LOCAL statement_timeout = '30s'")
    op.add_column("users", sa.Column(
        "username", sa.String(254), sa.Computed(
            "email", persisted=op.get_context().dialect.name != "sqlite"
        ),
    ))


def downgrade():
    op.drop_column("users", "username")
