"""Make username independent while old PostgreSQL backends remain compatible."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().dialect.name == "sqlite":
        op.drop_column("users", "username")
        op.alter_column("users", "email", new_column_name="username")
        return
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("SET LOCAL statement_timeout = '30s'")
    op.execute("ALTER TABLE users ALTER COLUMN username DROP EXPRESSION")
    op.alter_column("users", "username", nullable=False)
    op.create_unique_constraint("uq_users_username", "users", ["username"])
    create_sync_trigger()


def create_sync_trigger():
    op.execute("""
        CREATE FUNCTION sync_user_login_identifiers() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'INSERT' THEN
                IF NEW.username IS NULL THEN NEW.username := NEW.email;
                ELSIF NEW.email IS NULL THEN NEW.email := NEW.username;
                END IF;
            ELSIF NEW.username IS DISTINCT FROM OLD.username THEN
                NEW.email := NEW.username;
            ELSIF NEW.email IS DISTINCT FROM OLD.email THEN
                NEW.username := NEW.email;
            END IF;
            IF NEW.username IS DISTINCT FROM NEW.email THEN
                RAISE EXCEPTION 'Conflicting login identifiers';
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""CREATE TRIGGER sync_user_login_identifiers
        BEFORE INSERT OR UPDATE ON users FOR EACH ROW
        EXECUTE FUNCTION sync_user_login_identifiers()""")


def downgrade():
    if op.get_context().dialect.name == "sqlite":
        op.alter_column("users", "username", new_column_name="email")
        op.add_column("users", sa.Column("username", sa.String(254),
                                        sa.Computed("email", persisted=False)))
        return
    op.execute("DROP TRIGGER sync_user_login_identifiers ON users")
    op.execute("DROP FUNCTION sync_user_login_identifiers()")
    op.drop_constraint("uq_users_username", "users", type_="unique")
    op.drop_column("users", "username")
    op.add_column("users", sa.Column("username", sa.String(254),
                                    sa.Computed("email", persisted=True)))
