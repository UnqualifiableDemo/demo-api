import pytest


@pytest.fixture
def data():
    return {
        "civility": "female",
        "lastname": " Aumaly ",
        "firstname": " Anne ",
        "email": " Anne@exemple.fr ",
        "phone": " 01234 ",
        "city": " Paris ",
        "customerType": "professional",
        "emailNotifications": True,
        "smsNotifications": False,
    }


@pytest.fixture(autouse=True)
def isolated_schema(monkeypatch):
    import os
    from uuid import uuid4

    if os.getenv("CLIENT_REPOSITORY") != "postgres":
        yield
        return

    from alembic import command
    from alembic.config import Config
    from sqlalchemy.engine import make_url

    from app.postgres import engine_from_env

    schema = "test_" + uuid4().hex
    engine = engine_from_env()
    with engine.begin() as conn:
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
    try:
        url = make_url(os.environ["V3_DATABASE_URL"])
        scoped = url.update_query_dict({"options": "-csearch_path=" + schema})
        monkeypatch.setenv(
            "V3_DATABASE_URL", scoped.render_as_string(hide_password=False)
        )
        command.upgrade(Config("alembic.ini"), "head")
        yield
    finally:
        with engine.begin() as conn:
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        engine.dispose()
