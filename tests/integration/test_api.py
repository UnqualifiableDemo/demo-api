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
    assert spec["info"]["version"] == "2.0.0"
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


def test_contrat_francais_et_partage_v1(call):
    import json
    from pathlib import Path

    from app.francais import EXEMPLE

    url = "/api/v2/clients"
    spec = call("GET", "/api/v2/openapi.json").json()
    assert spec == json.loads(
        (Path(__file__).parents[2] / "docs/openapi-v2.json").read_text()
    )
    fiche = EXEMPLE | {"prenom": "Élodie"}
    creation = call("POST", url, json=fiche)
    assert creation.status_code == 201, creation.text
    identifiant = creation.json()["id"]
    chemin = f"{url}/{identifiant}"
    assert creation.headers["location"] == chemin
    assert creation.json() == fiche | {"id": identifiant}
    assert call("GET", url, params={"mail": " ANNE@EXAMPLE.ORG "}).json() == [
        creation.json()
    ]
    assert call("GET", url, params={"mail": "autre@example.org"}).json() == []
    ancien = f"{URL}/{identifiant}"
    assert call("GET", ancien).json()["customerType"] == "professional"
    assert call("PATCH", ancien, json={"city": "Nîmes"}).status_code == 200
    assert call("GET", chemin).json()["ville"] == "Nîmes"
    assert call("PATCH", chemin, json={"ville": None}).json()["ville"] is None
    assert call("PATCH", chemin, json={}).json()["prenom"] == "Élodie"
    assert (
        call(
            "PUT",
            chemin,
            json=fiche | {"civilite": "monsieur", "typeClient": "particulier"},
        ).status_code
        == 200
    )
    assert call("GET", ancien).json()["civility"] == "male"
    assert call("DELETE", chemin).status_code == 204
    assert call("GET", chemin).json()["code"] == "CLIENT_INTROUVABLE"


def test_rejets_francais(call):
    from app.francais import EXEMPLE

    url = "/api/v2/clients"
    client = call("POST", url, json=EXEMPLE).json()
    chemin = f"{url}/{client['id']}"
    conflit = call("POST", url, json=EXEMPLE)
    assert conflit.status_code == 409
    assert conflit.json()["champ"] == "mail"
    assert conflit.json()["code"] == "MAIL_DEJA_UTILISE"
    for champ, valeur in [
        ("city", "Paris"),
        ("civilite", "female"),
        ("notificationsSms", 1),
        ("typeClient", None),
        ("nom", " "),
        ("mail", "xxx"),
    ]:
        refus = call("PATCH", chemin, json={champ: valeur})
        assert refus.status_code == 422
        assert refus.json()["champ"] == champ
        assert refus.json()["code"] in {"CHAMP_INVALIDE", "REQUETE_INVALIDE"}
    assert call("GET", chemin).json() == client


@pytest.mark.parametrize("civilite", ["monsieur", "madame"])
@pytest.mark.parametrize("type_client", ["particulier", "professionnel", "association"])
def test_enumerations_francaises(call, civilite, type_client):
    from app.francais import EXEMPLE

    fiche = EXEMPLE | {"civilite": civilite, "typeClient": type_client}
    creation = call("POST", "/api/v2/clients", json=fiche)
    assert creation.status_code == 201
    lecture = call("GET", creation.headers["location"])
    assert lecture.status_code == 200
    for reponse in (creation, lecture):
        assert reponse.json()["civilite"] == civilite
        assert reponse.json()["typeClient"] == type_client


@pytest.mark.parametrize("champ,libelle", [("nom", "nom"), ("prenom", "prénom")])
@pytest.mark.parametrize("methode", ["POST", "PUT", "PATCH"])
def test_longueur_minimale_v2(call, champ, libelle, methode):
    from app.francais import EXEMPLE

    url = "/api/v2/clients"
    chemin = url
    if methode != "POST":
        chemin = call("POST", url, json=EXEMPLE).headers["location"]
    avant = call("GET", url).json()
    base = {} if methode == "PATCH" else EXEMPLE
    for valeur in ("A", " \tÉ\u00a0"):
        refus = call(methode, chemin, json=base | {champ: valeur})
        assert refus.status_code == 422
        assert refus.json() == {
            "code": "CHAMP_INVALIDE",
            "champ": champ,
            "detail": f"Le {libelle} doit contenir au moins 2 caractères.",
        }
        assert call("GET", url).json() == avant
    succes = call(methode, chemin, json=base | {champ: " Éa "})
    assert succes.status_code == (201 if methode == "POST" else 200)
    assert succes.json()[champ] == "Éa"


def test_noms_courts_v1_restent_lisibles_en_v2(call, data):
    creation = call("POST", json=data | {"lastname": "A", "firstname": "B"})
    assert creation.status_code == 201
    chemin = "/api/v2/clients/" + creation.json()["id"]
    assert call("GET", chemin).json()["nom"] == "A"
    assert call("PATCH", chemin, json={"ville": "Lyon"}).json()["prenom"] == "B"


def test_longueur_minimale_openapi_v2(call):
    schemas = call("GET", "/api/v2/openapi.json").json()["components"]["schemas"]
    for modele in ("FicheClient", "Modification"):
        for champ in ("nom", "prenom"):
            assert schemas[modele]["properties"][champ]["minLength"] == 2


def test_methodes_non_prises_en_charge_v2(call):
    from app.francais import EXEMPLE

    url = "/api/v2/clients"
    fiche = call("POST", url, json=EXEMPLE).json()
    for methode, chemin in [("DELETE", url), ("POST", f"{url}/{fiche['id']}")]:
        refus = call(methode, chemin)
        assert refus.status_code != 404
        assert refus.is_client_error
        assert "code" not in refus.json()
    assert call("GET", url).json() == [fiche]
    spec = call("GET", "/api/v2/openapi.json").json()
    for path in spec["paths"].values():
        for operation in path.values():
            assert "405" not in operation["responses"]
