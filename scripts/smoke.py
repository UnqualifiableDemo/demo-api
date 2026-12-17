"""Qualification sur boucle locale avec deux processus successifs."""

import json
import os
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

import httpx

URL = "/api/v1/clients"
DATA = {
    "civility": "female",
    "firstname": "Anne",
    "lastname": "Aumaly",
    "email": "anne@example.org",
    "customerType": "individual",
    "emailNotifications": True,
    "smsNotifications": False,
}


@contextmanager
def server(port: int):
    env = dict(
        os.environ, API_HOST="127.0.0.1", API_PORT=str(port), API_LOG_LEVEL="info"
    )
    process = subprocess.Popen(["scripts/api", "local"], env=env)
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=3
        ) as client:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Échec du lancement Uvicorn")
                try:
                    health = client.get("/health")
                    assert health.status_code == 200 and health.json() == {
                        "status": "ok"
                    }
                    break
                except httpx.ConnectError:
                    time.sleep(0.05)
            else:
                raise TimeoutError("API indisponible")
            subprocess.run(["scripts/api", "health"], env=env, check=True)
            busy = subprocess.run(
                ["scripts/api", "local"],
                env=env,
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
            assert busy.returncode and "port indisponible" in busy.stderr
            assert process.poll() is None
            yield client
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise


def check(client, method, path, status, **kwargs):
    response = client.request(method, path, **kwargs)
    assert response.status_code == status, response
    if status == 204:
        assert not response.content
    else:
        assert response.headers["content-type"] == "application/json"
    print(method, response.request.url.raw_path.decode(), status, response.text)
    return response


def qualify(client):
    for path, marker in [("/docs", "SwaggerUIBundle"), ("/redoc", "redoc")]:
        page = client.get(path)
        assert (
            page.status_code == 200
            and marker in page.text
            and "text/html" in page.headers["content-type"]
        )
    schema = client.get("/openapi.json")
    assert schema.status_code == 200 and schema.json() == json.loads(
        Path("docs/openapi.json").read_text()
    )
    assert check(client, "GET", URL, 200).json() == []
    created = check(client, "POST", URL, 201, json=DATA)
    path = created.headers["location"]
    entity = DATA | {"id": created.json()["id"], "phone": None, "city": None}
    assert created.json() == entity and path == URL + "/" + entity["id"]
    assert check(client, "GET", path, 200).json() == entity
    assert check(
        client, "GET", URL, 200, params={"email": " ANNE@EXAMPLE.ORG "}
    ).json() == [entity]
    full = DATA | {"phone": "0123"}
    entity["phone"] = "0123"
    assert check(client, "PUT", path, 200, json=full).json() == entity
    entity["city"] = "Paris"
    assert check(client, "PATCH", path, 200, json={"city": "Paris"}).json() == entity
    check(client, "DELETE", path, 204)
    assert check(client, "GET", path, 404).json()["code"] == "CLIENT_NOT_FOUND"
    assert check(client, "POST", URL, 422, json={}).json()["code"] == "INVALID_REQUEST"
    seed = check(client, "POST", URL, 201, json=DATA)
    path = seed.headers["location"]
    assert (
        check(client, "POST", URL, 409, json=DATA).json()["code"]
        == "EMAIL_ALREADY_EXISTS"
    )
    assert (
        check(client, "GET", URL + "/absent", 404).json()["code"] == "CLIENT_NOT_FOUND"
    )
    assert (
        check(client, "PATCH", path, 422, json={"email": "x"}).json()["code"]
        == "INVALID_FIELD"
    )
    refused = check(client, "POST", path, 405)
    assert refused.headers["allow"] and refused.json()["code"] == "METHOD_NOT_ALLOWED"
    with httpx.Client(base_url=client.base_url, trust_env=False) as other:
        assert check(other, "GET", path, 200).json() == seed.json()


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with server(port) as client:
        qualify(client)
    with server(port) as client:
        assert check(client, "GET", URL, 200).json() == []


if __name__ == "__main__":
    main()
