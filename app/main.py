import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import API_PREFIX, VERSION, web_origin
from .errors import install_handlers
from .repository import InMemoryClientRepository
from .routes import router
from .routes_fr import router as router_fr


def create_app() -> FastAPI:
    app = FastAPI(title="Unqualifiable Demo · Clients", version=VERSION)
    match os.getenv("CLIENT_REPOSITORY", "memory"):
        case "memory":
            app.state.repository = InMemoryClientRepository()
        case "postgres":
            from .postgres import PostgresRepository

            app.state.repository = PostgresRepository()
        case _:
            raise ValueError("CLIENT_REPOSITORY invalide")
    install_handlers(app)
    app.include_router(router, prefix=API_PREFIX)

    api_fr = FastAPI(
        title="Gestion des clients",
        version=VERSION,
        servers=[{"url": "/api/v2"}],
        root_path_in_servers=False,
    )
    if origin := web_origin():
        api_fr.add_middleware(
            CORSMiddleware,
            allow_origins=[origin],
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Content-Type"],
        )
    api_fr.state.repository = app.state.repository
    install_handlers(api_fr, francais=True)
    api_fr.include_router(router_fr)
    app.mount("/api/v2", api_fr)
    app.state.api_fr = api_fr

    @app.get("/health", tags=["Technique"], summary="Vérifier la disponibilité")
    def health() -> dict[str, str]:
        if hasattr(app.state.repository, "engine"):
            with app.state.repository.engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1 FROM clients LIMIT 0")
        return {"status": "ok"}

    return app


app = create_app()
