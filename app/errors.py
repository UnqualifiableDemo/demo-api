from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .domain import ClientNotFound, DuplicateEmail, InvalidField
from .schemas import Error

_REQUIRED = {
    "lastname": "Le nom est obligatoire.",
    "firstname": "Le prénom est obligatoire.",
    "email": "L’adresse e-mail est obligatoire.",
    "civility": "La civilité est obligatoire.",
    "customerType": "Le type de client est obligatoire.",
}


def error(status: int, detail: str, field: str | None = None):
    return JSONResponse(Error(detail=detail, field=field).model_dump(), status_code=status)


def install_handlers(app: FastAPI):
    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        issue = exc.errors()[0]
        loc = issue["loc"]
        field = loc[1] if len(loc) > 1 and isinstance(loc[1], str) else None
        message = issue["msg"]
        if issue["type"] == "missing" or issue.get("input") is None:
            message = _REQUIRED.get(field, message)
        return error(422, message, field)

    @app.exception_handler(InvalidField)
    async def invalid(request: Request, exc: InvalidField):
        return error(422, str(exc), exc.field)

    @app.exception_handler(DuplicateEmail)
    async def duplicate(request: Request, exc: DuplicateEmail):
        return error(409, str(exc), "email")

    @app.exception_handler(ClientNotFound)
    async def missing(request: Request, exc: ClientNotFound):
        return error(404, str(exc))
