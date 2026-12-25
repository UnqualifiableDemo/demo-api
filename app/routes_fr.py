from typing import Annotated

from fastapi import APIRouter, Path, Query, Request, Response

from .francais import ClientEnregistre, Erreur, FicheClient, Modification
from .routes import Service

ClientId = Annotated[
    str, Path(description="Identifiant du client", json_schema_extra={"format": "uuid"})
]

router = APIRouter(
    prefix="/clients",
    tags=["Clients"],
    responses={
        405: {"model": Erreur, "description": "Méthode non autorisée"},
        500: {"model": Erreur, "description": "Erreur interne"},
        422: {"model": Erreur, "description": "Requête ou champ invalide"},
    },
)
missing = {404: {"model": Erreur, "description": "CLIENT_INTROUVABLE"}}
invalid = {409: {"model": Erreur, "description": "MAIL_DEJA_UTILISE"}}


@router.get(
    "",
    summary="Lister par ordre de création ou filtrer",
    response_model=list[ClientEnregistre],
)
def lister_clients(
    service: Service,
    mail: Annotated[
        str | None, Query(description="Adresse exacte, sans distinction de casse")
    ] = None,
):
    return [ClientEnregistre.depuis(c) for c in service.list_clients(mail)]


@router.get(
    "/{id}",
    summary="Consulter un client",
    response_model=ClientEnregistre,
    responses=missing,
)
def consulter_client(id: ClientId, service: Service):
    return ClientEnregistre.depuis(service.get(id))


@router.post(
    "",
    summary="Créer un client",
    status_code=201,
    response_model=ClientEnregistre,
    responses={
        **invalid,
        201: {
            "headers": {
                "Location": {
                    "description": "Chemin du client créé",
                    "schema": {"type": "string"},
                }
            }
        },
    },
)
def creer_client(
    body: FicheClient, service: Service, request: Request, response: Response
):
    client = service.create(body.pour_service())
    response.headers["Location"] = request.url_for(
        "consulter_client", id=client.id
    ).path
    return ClientEnregistre.depuis(client)


@router.put(
    "/{id}",
    summary="Remplacer le client et effacer les options absentes",
    response_model=ClientEnregistre,
    responses=missing | invalid,
)
def remplacer_client(id: ClientId, body: FicheClient, service: Service):
    return ClientEnregistre.depuis(service.update(id, body.pour_service()))


@router.patch(
    "/{id}",
    summary="Modifier uniquement les champs fournis",
    response_model=ClientEnregistre,
    responses=missing | invalid,
)
def modifier_client(id: ClientId, body: Modification, service: Service):
    return ClientEnregistre.depuis(service.update(id, body.pour_service()))


@router.delete(
    "/{id}", summary="Supprimer un client, même déjà absent", status_code=204
)
def supprimer_client(id: ClientId, service: Service) -> None:
    service.delete(id)
