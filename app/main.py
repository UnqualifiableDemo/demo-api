from fastapi import FastAPI

from .config import API_PREFIX, VERSION
from .errors import install_handlers
from .repository import InMemoryClientRepository
from .routes import router


def create_app() -> FastAPI:
    app = FastAPI(title="Unqualifiable Demo · Clients", version=VERSION)
    app.state.repository = InMemoryClientRepository()
    install_handlers(app)
    app.include_router(router, prefix=API_PREFIX)

    @app.get("/health", tags=["Technique"], summary="Vérifier la disponibilité")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
