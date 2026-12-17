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
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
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
    anne = response.json()
    assert UUID(anne["id"]).version == 4
    path = response.headers["location"]
    assert path == URL + "/" + anne["id"]
    assert anne == data | {
        "id": anne["id"],
        "lastname": "Aumaly",
        "firstname": "Anne",
        "email": "Anne@exemple.fr",
        "phone": "01234",
        "city": "Paris",
    }
    assert call("GET", path).json() == anne
    other = call(
        "POST",
        json=data
        | {"email": "b+c@test.fr", "civility": "male", "customerType": "association"},
    ).json()
    assert call("GET", params={"email": " ANNE@EXEMPLE.FR "}).json() == [anne]
    assert call("GET", params={"email": "b+c@test.fr"}).json() == [other]
    assert call("GET", params={"email": "none@test.fr"}).json() == []
    changes = {"email": "ANNE@exemple.fr", "city": None, "smsNotifications": True}
    patched = call("PATCH", path, json=changes)
    assert patched.status_code == 200
    assert patched.json() == anne | changes
    assert call("GET").json() == [patched.json(), other]
    del data["phone"], data["city"]
    full = call("PUT", path, json=data | {"customerType": "individual"})
    assert full.status_code == 200
    assert full.json() == anne | {
        "phone": None,
        "city": None,
        "customerType": "individual",
    }
    for _ in range(2):
        deleted = call("DELETE", path)
        assert deleted.status_code == 204 and deleted.content == b""
    assert call("GET").json() == [other]
    for method, kwargs in [
        ("GET", {}),
        ("PUT", {"json": data}),
        ("PATCH", {"json": {}}),
    ]:
        response = call(method, path, **kwargs)
        assert response.status_code == 404
        assert response.json()["detail"] == "Client introuvable."


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
def test_conflict(call, data, method):
    first = call("POST", json=data).json()
    second = call("POST", json=data | {"email": "b@test.fr"}).json()
    path = URL if method == "POST" else URL + "/" + second["id"]
    response = call(method, path, json=data | {"email": " ANNE@EXEMPLE.FR "})
    assert response.status_code == 409
    assert response.json() == {
        "code": "EMAIL_ALREADY_EXISTS",
        "field": "email",
        "detail": "Cette adresse e-mail est déjà utilisée.",
    }
    assert call("GET").json() == [first, second]


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", "42"),
        ("other", None),
        ("lastname", " "),
        ("firstname", "\t"),
        ("email", "x"),
        ("email", None),
        ("city", 75),
        ("phone", 123),
        ("smsNotifications", 1),
        ("emailNotifications", "false"),
        ("emailNotifications", None),
        ("civility", "Mme."),
        ("customerType", "Particulier"),
    ],
)
def test_validation_without_mutation(call, data, field, value):
    client = call("POST", json=data).json()
    path = URL + "/" + client["id"]
    for method in ["POST", "PUT", "PATCH"]:
        body = {} if method == "PATCH" else data
        response = call(
            method, URL if method == "POST" else path, json=body | {field: value}
        )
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


def test_contract(call):
    import json
    from pathlib import Path

    spec = call("GET", "/openapi.json").json()
    assert spec == json.loads(
        (Path(__file__).parents[2] / "docs/openapi.json").read_text()
    )
    assert "Location" in spec["paths"][URL]["post"]["responses"]["201"]["headers"]
    for path in ["/health", URL]:
        response = call("GET", path)
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
    response = call("POST", URL + "/x")
    assert response.status_code == 405
    assert response.headers["allow"]
    assert response.json()["code"] == "METHOD_NOT_ALLOWED"


def test_internal_error(caplog):
    from app.routes import get_repository

    app = create_app()

    def failing_repository():
        raise RuntimeError("sensitive-example")

    app.dependency_overrides[get_repository] = failing_repository

    async def check():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get(URL, params={"email": "hidden@example.org"})

    response = asyncio.run(check())
    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert "RuntimeError" in caplog.text
    for secret in ("sensitive-example", "hidden@example.org"):
        assert secret not in response.text + caplog.text


def test_parallel_requests(data):
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app()), base_url="http://test"
        ) as client:
            responses = await asyncio.gather(
                *(client.post(URL, json=data) for _ in range(12))
            )
            assert sorted(r.status_code for r in responses) == [201] + [409] * 11
            assert len((await client.get(URL)).json()) == 1

    asyncio.run(run())


def test_patch_empty_and_invalid(call, data):
    path = call("POST", json=data).headers["location"]
    assert call("PATCH", path, json={"city": "  "}).json()["city"] is None
    assert call("PATCH", path, json={"firstname": ""}).json()["code"] == "INVALID_FIELD"
    assert (
        call("PATCH", path, json={"firstname": None}).json()["code"]
        == "INVALID_REQUEST"
    )
    assert call("GET", path).json()["firstname"] == "Anne"
