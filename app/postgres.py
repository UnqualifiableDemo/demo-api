import os
from contextlib import contextmanager
from dataclasses import asdict
from threading import local
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from .domain import Civility, Client, CustomerType, DuplicateEmail, email_key


def engine_from_env():
    return create_engine(
        os.environ["V3_DATABASE_URL"],
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 3},
    )


class PostgresRepository:
    def __init__(self):
        self.engine = engine_from_env()
        self.current = local()
        with self.engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1 FROM clients LIMIT 0")

    @contextmanager
    def transaction(self):
        with self.engine.begin() as connection:
            self.current.connection = connection
            try:
                yield
            finally:
                del self.current.connection

    def _read(self, suffix, **params):
        query = text("SELECT * FROM clients " + suffix)
        connection = getattr(self.current, "connection", None)
        if connection is not None:
            rows = connection.execute(query, params).mappings().all()
        else:
            with self.engine.connect() as reader:
                rows = reader.execute(query, params).mappings().all()
        clients = []
        for row in rows:
            values = dict(row)
            del values["position"], values["email_key"]
            values.update(
                id=str(row.id),
                civility=Civility(row.civility),
                customer_type=CustomerType(row.customer_type),
            )
            clients.append(Client(**values))
        return clients

    def find_all(self):
        return self._read("ORDER BY position")

    def find_by_id(self, client_id):
        try:
            if str(UUID(client_id)) != client_id:
                return None
        except ValueError:
            return None
        lock = " FOR UPDATE" if hasattr(self.current, "connection") else ""
        return next(iter(self._read("WHERE id=:id" + lock, id=client_id)), None)

    def find_by_email(self, key):
        return next(iter(self._read("WHERE email_key=:key", key=key)), None)

    def save(self, client):
        values = asdict(client)
        values["email_key"] = email_key(client.email)
        columns = ", ".join(values)
        binds = ", ".join(":" + name for name in values)
        updates = ", ".join(
            f"{name}=excluded.{name}" for name in values if name != "id"
        )
        try:
            self.current.connection.execute(
                text(
                    f"INSERT INTO clients ({columns}) VALUES ({binds}) ON CONFLICT (id) DO UPDATE SET {updates}"
                ),
                values,
            )
        except IntegrityError as error:
            if error.orig.diag.constraint_name == "uq_clients_email":
                raise DuplicateEmail() from error
            raise

    def delete(self, client_id):
        try:
            if str(UUID(client_id)) != client_id:
                return
        except ValueError:
            return
        self.current.connection.execute(
            text("DELETE FROM clients WHERE id=:id"), {"id": client_id}
        )
