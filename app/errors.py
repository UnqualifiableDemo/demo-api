import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .domain import ClientNotFound, DuplicateEmail, InvalidField
from .schemas import Error

_REQUIRED = {
    "lastname": "Le nom est obligatoire.",
    "firstname": "Le prénom est obligatoire.",
    "email": "L’adresse e-mail est obligatoire.",
    "civility": "La civilité est obligatoire.",
    "customerType": "Le type de client est obligatoire.",
}


def error(status: int, code: str, detail: str, field: str | None = None, headers=None):
    body = Error(code=code, detail=detail, field=field)
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


def install_handlers(app: FastAPI):
    @app.middleware("http")
    async def internal_error(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:  # noqa: BLE001 - dernière frontière HTTP, réponse 500 filtrée
            route = getattr(request.scope.get("route"), "path", "?")
            logging.getLogger("uvicorn.error").error(
                "Erreur %s sur %s %s", type(exc).__name__, request.method, route
            )
            return error(500, "INTERNAL_ERROR", "Erreur interne.")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        if exc.status_code == 405:
            return error(
                405, "METHOD_NOT_ALLOWED", "Méthode non autorisée.", headers=exc.headers
            )
        if exc.status_code == 404:
            return error(404, "ROUTE_NOT_FOUND", "Route introuvable.")
        return error(
            exc.status_code, "HTTP_ERROR", "Requête refusée.", headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        issue = exc.errors()[0]
        loc = issue["loc"]
        field = loc[1] if len(loc) > 1 and isinstance(loc[1], str) else None
        message = issue["msg"]
        if issue["type"] == "missing" or issue.get("input") is None:
            message = _REQUIRED.get(field, message)
        return error(422, "INVALID_REQUEST", message, field)

    @app.exception_handler(InvalidField)
    async def invalid(request: Request, exc: InvalidField):
        return error(422, "INVALID_FIELD", str(exc), exc.field)

    @app.exception_handler(DuplicateEmail)
    async def duplicate(request: Request, exc: DuplicateEmail):
        return error(409, "EMAIL_ALREADY_EXISTS", str(exc), "email")

    @app.exception_handler(ClientNotFound)
    async def missing(request: Request, exc: ClientNotFound):
        return error(404, "CLIENT_NOT_FOUND", str(exc))
