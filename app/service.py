from dataclasses import replace
from uuid import uuid4

from .domain import Client, ClientNotFound, DuplicateEmail, email_key
from .repository import ClientRepository


class ClientService:
    def __init__(self, repository: ClientRepository):
        self.repository = repository

    def list_clients(self, email: str | None) -> list[Client]:
        if email is None:
            return self.repository.find_all()
        client = self.repository.find_by_email(email_key(email))
        return [client] if client else []

    def get(self, client_id: str) -> Client:
        client = self.repository.find_by_id(client_id)
        if client is None:
            raise ClientNotFound()
        return client

    def _save(self, client: Client) -> Client:
        owner = self.repository.find_by_email(email_key(client.email))
        if owner and owner.id != client.id:
            raise DuplicateEmail()
        self.repository.save(client)
        return client

    def create(self, data: dict) -> Client:
        with self.repository.transaction():
            return self._save(Client(id=str(uuid4()), **data))

    def update(self, client_id: str, changes: dict) -> Client:
        with self.repository.transaction():
            return self._save(replace(self.get(client_id), **changes))

    def delete(self, client_id: str) -> None:
        with self.repository.transaction():
            self.repository.delete(client_id)
