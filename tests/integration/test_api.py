import asyncio
from uuid import UUID

import httpx
import pytest

from app.main import create_app

URL = "/api/v1/clients"


@pytest.fixture
def call():
    transport = httpx.ASGITransport(app=create_app())

    async def request(method, path, **kwargs):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    def send(method, path=URL, **kwargs):
        return asyncio.run(request(method, path, **kwargs))

    return send


def test_health_and_schema(call):
    assert call("GET", "/health").json() == {"status": "ok"}
    spec = call("GET", "/openapi.json").json()
    assert spec["info"]["version"] == "0.1.0"
    assert set(spec["paths"][URL + "/{id}"]) == {"get", "put", "patch", "delete"}
    assert "required" not in spec["components"]["schemas"]["ClientPatch"]


def test_lifecycle(call, data):
    assert call("GET").json() == []
    response = call("POST", json=data)
    assert response.status_code == 201
    ada = response.json()
    assert UUID(ada["id"]).version == 4
    path = response.headers["location"]
    assert path == URL + "/" + ada["id"]
    assert ada == data | dict(id=ada["id"], lastname="Martin", firstname="Ada",
                              email="Ada@exemple.fr", phone="01234", city="Paris")
    assert call("GET", path).json() == ada
    other = call("POST", json=data | dict(email="b+c@test.fr", civility="male",
                                          customerType="association")).json()
    assert call("GET", params={"email": " ADA@EXEMPLE.FR "}).json() == [ada]
    assert call("GET", params={"email": "b+c@test.fr"}).json() == [other]
    assert call("GET", params={"email": "none@test.fr"}).json() == []
    changes = dict(email="ADA@exemple.fr", city=None, smsNotifications=True)
    patched = call("PATCH", path, json=changes)
    assert patched.status_code == 200
    assert patched.json() == ada | changes
    assert call("GET").json() == [patched.json(), other]
    del data["phone"], data["city"]
    full = call("PUT", path, json=data | dict(customerType="individual"))
    assert full.status_code == 200
    assert full.json() == ada | dict(phone=None, city=None, customerType="individual")
    for _ in range(2):
        deleted = call("DELETE", path)
        assert deleted.status_code == 204 and deleted.content == b""
    assert call("GET").json() == [other]
    for method, kwargs in [("GET", {}), ("PUT", {"json": data}), ("PATCH", {"json": {}})]:
        response = call(method, path, **kwargs)
        assert response.status_code == 404
        assert response.json()["detail"] == "Client introuvable."


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
def test_conflict(call, data, method):
    first = call("POST", json=data).json()
    second = call("POST", json=data | {"email": "b@test.fr"}).json()
    path = URL if method == "POST" else URL + "/" + second["id"]
    response = call(method, path, json=data | {"email": " ADA@EXEMPLE.FR "})
    assert response.status_code == 409
    assert response.json() == dict(field="email", detail="Cette adresse e-mail est déjà utilisée.")
    assert call("GET").json() == [first, second]


@pytest.mark.parametrize("field,value", [
    ("id", "42"), ("other", None), ("lastname", " "), ("firstname", "\t"),
    ("email", "x"), ("email", None), ("city", 75), ("phone", 123),
    ("smsNotifications", 1), ("emailNotifications", "false"),
    ("emailNotifications", None), ("civility", "Mme."), ("customerType", "Particulier"),
])
def test_validation_without_mutation(call, data, field, value):
    client = call("POST", json=data).json()
    path = URL + "/" + client["id"]
    for method in ["POST", "PUT", "PATCH"]:
        body = {} if method == "PATCH" else data
        response = call(method, URL if method == "POST" else path, json=body | {field: value})
        assert response.status_code == 422
        assert response.json()["field"] == field
    assert call("GET").json() == [client]


def test_omission(call, data):
    response = call("POST", json=data | {"phone": "  "})
    assert response.json()["phone"] is None
    path = response.headers["location"]
    assert call("PUT", path, json={}).status_code == 422
    assert call("POST", json={}).status_code == 422
    assert call("PATCH", path, json={}).json() == response.json()
