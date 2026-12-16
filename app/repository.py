from contextlib import AbstractContextManager
from threading import RLock
from typing import Protocol

from .domain import Client, email_key


class ClientRepository(Protocol):
    """Les écritures d'une même transaction sont isolées des autres requêtes."""

    def transaction(self) -> AbstractContextManager: ...
    def find_all(self) -> list[Client]: ...
    def find_by_id(self, client_id: str) -> Client | None: ...
    def find_by_email(self, key: str) -> Client | None: ...
    def save(self, client: Client) -> None: ...
    def delete(self, client_id: str) -> None: ...


class InMemoryClientRepository:
    def __init__(self):
        self._clients: dict[str, Client] = {}
        self._lock = RLock()

    def transaction(self):
        return self._lock

    def find_all(self):
        with self._lock:
            return list(self._clients.values())

    def find_by_id(self, client_id: str):
        with self._lock:
            return self._clients.get(client_id)

    def find_by_email(self, key: str):
        with self._lock:
            return next(
                (c for c in self._clients.values() if email_key(c.email) == key), None
            )

    def save(self, client: Client):
        with self._lock:
            self._clients[client.id] = client

    def delete(self, client_id: str):
        with self._lock:
            self._clients.pop(client_id, None)
