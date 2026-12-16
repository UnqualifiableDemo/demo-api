from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from .repository import ClientRepository
from .schemas import ClientCreate, ClientPatch, ClientReplace, ClientResponse, Error
from .service import ClientService


def get_repository(request: Request) -> ClientRepository:
    return request.app.state.repository


def get_service(repository: Annotated[ClientRepository, Depends(get_repository)]):
    return ClientService(repository)


Service = Annotated[ClientService, Depends(get_service)]
router = APIRouter(prefix="/clients", tags=["Clients"])
missing = {404: {"model": Error}}
invalid = {409: {"model": Error}, 422: {"model": Error}}


@router.get("", response_model=list[ClientResponse])
def list_clients(service: Service, email: str | None = None):
    return service.list_clients(email)


@router.get("/{id}", response_model=ClientResponse, responses=missing)
def get_client(id: str, service: Service):
    return service.get(id)


@router.post("", status_code=201, response_model=ClientResponse, responses=invalid)
def create_client(body: ClientCreate, service: Service, request: Request, response: Response):
    client = service.create(body.model_dump())
    response.headers["Location"] = request.url_for("get_client", id=client.id).path
    return client


@router.put("/{id}", response_model=ClientResponse, responses=missing | invalid)
def replace_client(id: str, body: ClientReplace, service: Service):
    return service.update(id, body.model_dump())


@router.patch("/{id}", response_model=ClientResponse, responses=missing | invalid)
def patch_client(id: str, body: ClientPatch, service: Service):
    return service.update(id, body.model_dump(exclude_unset=True))


@router.delete("/{id}", status_code=204)
def delete_client(id: str, service: Service) -> None:
    service.delete(id)
