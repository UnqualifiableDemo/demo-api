import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.skipif(os.getenv("CLIENT_REPOSITORY") != "postgres", reason="PostgreSQL")
def test_concurrent_email(data):
    app = create_app()
    barrier = Barrier(2)

    def create(email):
        with TestClient(app) as api:
            barrier.wait(timeout=5)
            return api.post("/api/v1/clients", json=data | {"email": email}).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(create, [" Test@example.org ", "test@example.org"])) == [
            201,
            409,
        ]
    with TestClient(app) as api:
        rows = api.get("/api/v2/clients").json()
        assert len(rows) == 1
        assert (
            api.get("/api/v1/clients", params={"email": " TEST@example.org "}).json()[
                0
            ]["id"]
            == rows[0]["id"]
        )
