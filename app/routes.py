from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response

from .repository import ClientRepository
from .schemas import ClientCreate, ClientPatch, ClientReplace, ClientResponse, Error
from .service import ClientService


def get_repository(request: Request) -> ClientRepository:
    return request.app.state.repository


def get_service(repository: Annotated[ClientRepository, Depends(get_repository)]):
    return ClientService(repository)


Service = Annotated[ClientService, Depends(get_service)]
ClientId = Annotated[
    str, Path(description="Identifiant opaque attribué par le serveur")
]
router = APIRouter(
    prefix="/clients",
    tags=["Clients"],
    responses={
        405: {"model": Error, "description": "Méthode non autorisée"},
        500: {"model": Error, "description": "Erreur interne"},
        422: {"model": Error, "description": "Requête ou champ invalide"},
    },
)
missing = {404: {"model": Error, "description": "CLIENT_NOT_FOUND"}}
invalid = {409: {"model": Error, "description": "EMAIL_ALREADY_EXISTS"}}


@router.get(
    "",
    summary="Lister par ordre de création ou filtrer",
    response_model=list[ClientResponse],
)
def list_clients(
    service: Service,
    email: Annotated[
        str | None, Query(description="Adresse exacte, sans distinction de casse")
    ] = None,
):
    return service.list_clients(email)


@router.get(
    "/{id}",
    summary="Consulter un client",
    response_model=ClientResponse,
    responses=missing,
)
def get_client(id: ClientId, service: Service):
    return service.get(id)


@router.post(
    "",
    summary="Créer un client",
    status_code=201,
    response_model=ClientResponse,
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
def create_client(
    body: ClientCreate, service: Service, request: Request, response: Response
):
    client = service.create(body.model_dump())
    response.headers["Location"] = request.url_for("get_client", id=client.id).path
    return client


@router.put(
    "/{id}",
    summary="Remplacer le client et effacer les options absentes",
    response_model=ClientResponse,
    responses=missing | invalid,
)
def replace_client(id: ClientId, body: ClientReplace, service: Service):
    return service.update(id, body.model_dump())


@router.patch(
    "/{id}",
    summary="Modifier uniquement les champs fournis",
    response_model=ClientResponse,
    responses=missing | invalid,
)
def patch_client(id: ClientId, body: ClientPatch, service: Service):
    return service.update(id, body.model_dump(exclude_unset=True))


@router.delete(
    "/{id}", summary="Supprimer un client, même déjà absent", status_code=204
)
def delete_client(id: ClientId, service: Service) -> None:
    service.delete(id)
