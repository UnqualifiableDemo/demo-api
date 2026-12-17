from concurrent.futures import ThreadPoolExecutor

import pytest

from app.domain import DuplicateEmail, InvalidField
from app.repository import InMemoryClientRepository
from app.schemas import ClientCreate
from app.service import ClientService


@pytest.fixture
def data(data):
    return ClientCreate(**data).model_dump()


@pytest.fixture
def service():
    return ClientService(InMemoryClientRepository())


@pytest.mark.parametrize(
    "address",
    [
        " ",
        "incorrect",
        "anne.@exemple.fr",
        "anne@exemple..fr",
        "à@exemple.fr",
        "anne@-exemple.fr",
        ".a@example.org",
        "a@b-.fr",
    ],
)
def test_invalid_email(service, data, address):
    with pytest.raises(InvalidField) as exc:
        service.create(data | {"email": address})
    assert exc.value.field == "email"
    assert service.list_clients(None) == []


def test_snapshot_and_isolation(service, data):
    client = service.create(data)
    snapshot = service.list_clients(None)
    snapshot.clear()
    assert service.get(client.id) == client
    assert ClientService(InMemoryClientRepository()).list_clients(None) == []
    service.delete(client.id)
    assert service.create(data).id != client.id


def test_concurrent_uniqueness(service, data):
    def attempt(i):
        try:
            service.create(
                data | {"email": data["email"] if i % 2 else "ANNE@EXEMPLE.FR"}
            )
            return True
        except DuplicateEmail:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(attempt, range(32))) == 1
    assert len(service.list_clients(None)) == 1


def test_normalization_and_update(service, data):
    client = service.create(data)
    assert (client.firstname, client.lastname, client.email) == (
        "Anne",
        "Aumaly",
        "Anne@exemple.fr",
    )
    updated = service.update(client.id, {"phone": "  ", "email": "ANNE@exemple.fr"})
    assert updated.id == client.id and updated.phone is None
    with pytest.raises(DuplicateEmail):
        service.create(data)
    assert service.list_clients(None) == [updated]
