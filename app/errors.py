import logging

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .domain import ClientNotFound, DuplicateEmail, InvalidField
from .francais import CHAMPS, NOMS, Erreur
from .schemas import Error

_REQUIRED = {
    "lastname": "Le nom est obligatoire.",
    "firstname": "Le prénom est obligatoire.",
    "email": "L’adresse e-mail est obligatoire.",
    "civility": "La civilité est obligatoire.",
    "customerType": "Le type de client est obligatoire.",
}


_CODES = {
    "CLIENT_NOT_FOUND": "CLIENT_INTROUVABLE",
    "ROUTE_NOT_FOUND": "ROUTE_INTROUVABLE",
    "EMAIL_ALREADY_EXISTS": "MAIL_DEJA_UTILISE",
    "INVALID_REQUEST": "REQUETE_INVALIDE",
    "INVALID_FIELD": "CHAMP_INVALIDE",
    "INTERNAL_ERROR": "ERREUR_INTERNE",
    "HTTP_ERROR": "ERREUR_HTTP",
}


def install_handlers(app: FastAPI, *, francais: bool = False):
    def error(
        status: int, code: str, detail: str, field: str | None = None, headers=None
    ):
        if francais:
            body = Erreur(code=_CODES[code], detail=detail, champ=field)
        else:
            body = Error(code=code, detail=detail, field=field)
        return JSONResponse(body.model_dump(), status_code=status, headers=headers)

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
        if exc.status_code == 404:
            return error(404, "ROUTE_NOT_FOUND", "Route introuvable.")
        if francais:
            return await http_exception_handler(request, exc)
        if exc.status_code == 405:
            return error(
                405, "METHOD_NOT_ALLOWED", "Méthode non autorisée.", headers=exc.headers
            )
        return error(
            exc.status_code, "HTTP_ERROR", "Requête refusée.", headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        issue = exc.errors()[0]
        loc = issue["loc"]
        field = loc[1] if len(loc) > 1 and isinstance(loc[1], str) else None
        if francais:
            message = {
                "json_invalid": "Le corps de la requête doit être un JSON valide.",
                "extra_forbidden": "Ce champ est inconnu.",
                "string_type": "Une chaîne de caractères est attendue.",
                "bool_type": "Un booléen est attendu.",
                "enum": {
                    "civilite": "La civilité doit être monsieur ou madame.",
                    "typeClient": "Le type doit être particulier, professionnel ou association.",
                }.get(field, "Valeur inconnue."),
            }.get(issue["type"], "Le corps de la requête doit être un objet JSON.")
            if issue["type"] == "missing" or (
                field in CHAMPS and issue.get("input") is None
            ):
                key = "customerType" if field == "typeClient" else CHAMPS.get(field)
                message = _REQUIRED.get(
                    key,
                    "Ce champ est obligatoire."
                    if field
                    else "Le corps de la requête est obligatoire.",
                )
            return error(422, "INVALID_REQUEST", message, field)
        message = issue["msg"]
        if issue["type"] == "missing" or issue.get("input") is None:
            message = _REQUIRED.get(field, message)
        return error(422, "INVALID_REQUEST", message, field)

    @app.exception_handler(InvalidField)
    async def invalid(request: Request, exc: InvalidField):
        return error(
            422, "INVALID_FIELD", str(exc), NOMS[exc.field] if francais else exc.field
        )

    @app.exception_handler(DuplicateEmail)
    async def duplicate(request: Request, exc: DuplicateEmail):
        return error(
            409, "EMAIL_ALREADY_EXISTS", str(exc), "mail" if francais else "email"
        )

    @app.exception_handler(ClientNotFound)
    async def missing(request: Request, exc: ClientNotFound):
        return error(404, "CLIENT_NOT_FOUND", str(exc))
