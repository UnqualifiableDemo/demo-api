from alembic import context

from app.postgres import engine_from_env

with engine_from_env().begin() as connection:
    context.configure(connection=connection)
    context.run_migrations()
