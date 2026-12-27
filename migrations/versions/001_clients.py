from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
        CREATE TABLE clients (
            position bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
            id uuid PRIMARY KEY,
            civility text NOT NULL CHECK (civility IN ('male','female')),
            lastname text NOT NULL,
            firstname text NOT NULL,
            email text NOT NULL,
            email_key text COLLATE "C" NOT NULL CONSTRAINT uq_clients_email UNIQUE,
            customer_type text NOT NULL CHECK (customer_type IN ('individual','professional','association')),
            email_notifications boolean NOT NULL,
            sms_notifications boolean NOT NULL,
            phone text,
            city text
        )
    """)
    op.execute("GRANT SELECT ON clients TO robot_reader")


def downgrade():
    op.drop_table("clients")
