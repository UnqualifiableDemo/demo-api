import asyncio

import httpx
import pytest

from app.main import create_app

WEB = "http://127.0.0.1:8080"
CLIENTS = "/api/v2/clients"
ALLOW = "access-control-allow-origin"


@pytest.fixture
def request_api(monkeypatch):
    monkeypatch.setenv("API_WEB_ORIGIN", WEB)

    def send(method="GET", path=CLIENTS, origin=WEB, **kwargs):
        transport = httpx.ASGITransport(app=create_app())

        async def run():
            async with httpx.AsyncClient(
                transport=transport, base_url="http://test", headers={"Origin": origin}
            ) as client:
                return await client.request(method, path, **kwargs)

        return asyncio.run(run())

    return send


def test_disabled_by_default(request_api, monkeypatch):
    monkeypatch.delenv("API_WEB_ORIGIN")
    response = request_api()
    assert response.status_code == 200 and ALLOW not in response.headers


@pytest.mark.parametrize("path", ["/api/v1/clients", "/health"])
def test_only_french_api(request_api, path):
    response = request_api(path=path)
    assert response.status_code == 200 and ALLOW not in response.headers


@pytest.mark.parametrize(
    "origin", [WEB, "https://demo.example.org", "http://[::1]:8080"]
)
def test_allowed_origin(request_api, monkeypatch, origin):
    monkeypatch.setenv("API_WEB_ORIGIN", origin)
    response = request_api(origin=origin)
    assert response.status_code == 200 and response.headers[ALLOW] == origin
    assert "access-control-allow-credentials" not in response.headers
    assert "access-control-expose-headers" not in response.headers


def test_other_origin(request_api):
    assert ALLOW not in request_api(origin="http://localhost:8080").headers


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "*",
        "https://*.test",
        "null",
        "ftp://host",
        "http://",
        WEB + "/",
        WEB + "?q",
        WEB + "#",
        WEB + ",http://localhost",
        "https://user@host",
        "http://host:65536",
        "http://host:0",
        "http://host:",
        "http://[:::]",
        "http://127.0.0.999",
        "http://bad..example",
        "http://host\n",
    ],
)
def test_bad_configuration(monkeypatch, origin):
    monkeypatch.setenv("API_WEB_ORIGIN", origin)
    with pytest.raises(ValueError, match="API_WEB_ORIGIN"):
        create_app()


@pytest.mark.parametrize(
    "origin,method,header,status",
    [
        (WEB, "POST", "content-type", 200),
        ("http://localhost:8080", "POST", "content-type", 400),
        (WEB, "TRACE", "content-type", 400),
        (WEB, "PATCH", "authorization", 400),
    ],
)
def test_preflight(request_api, origin, method, header, status):
    response = request_api(
        "OPTIONS",
        origin=origin,
        headers={
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": header,
        },
    )
    assert response.status_code == status
    assert (
        response.headers["access-control-allow-methods"]
        == "GET, POST, PUT, PATCH, DELETE"
    )
    assert response.headers.get(ALLOW) == (WEB if origin == WEB else None)


def test_validation_error(request_api):
    response = request_api(
        "POST",
        json={
            "nom": " X ",
            "prenom": "Anne",
            "civilite": "madame",
            "mail": "anne@example.org",
            "notificationsSms": False,
            "notificationsMail": True,
            "typeClient": "professionnel",
        },
    )
    assert response.headers[ALLOW] == WEB
    assert response.status_code == 422
    assert response.json()["code"] == "CHAMP_INVALIDE"
    assert response.json()["champ"] == "nom"
