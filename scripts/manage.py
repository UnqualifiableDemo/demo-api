"""Commandes appelées depuis la racine par scripts/api."""

import json
import os
import socket
import sys
from ipaddress import IPv4Address
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

import uvicorn

from app.main import app


def address(mode: str) -> tuple[str, int]:
    default = "0.0.0.0" if mode == "demo" else "127.0.0.1"
    try:
        host = IPv4Address(os.getenv("API_HOST", default))
        port = int(os.getenv("API_PORT", "8000"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        sys.exit(
            "API_HOST doit être une IPv4 et API_PORT doit être compris entre 1 et 65535."
        )
    if mode == "local" and not host.is_loopback:
        sys.exit("Utiliser le mode demo pour une écoute réseau.")
    if mode == "health" and host.is_unspecified:
        host = IPv4Address("127.0.0.1")
    return str(host), port


def main(mode: str) -> None:
    if mode == "export":
        for name, api in [("openapi", app), ("openapi-v2", app.state.api_fr)]:
            content = json.dumps(
                api.openapi(), ensure_ascii=False, indent=2, sort_keys=True
            )
            Path(f"docs/{name}.json").write_text(content + "\n", encoding="utf-8")
        return
    host, port = address(mode)
    if mode == "health":
        try:
            with build_opener(ProxyHandler({})).open(
                f"http://{host}:{port}/health", timeout=3
            ) as r:
                if r.status != 200 or json.load(r) != {"status": "ok"}:
                    sys.exit("Réponse /health inattendue")
        except (URLError, OSError, ValueError) as exc:
            sys.exit(f"API indisponible sur {host}:{port} ({exc})")
        print("API disponible")
        return
    level = os.getenv("API_LOG_LEVEL", "info")
    if level not in {"critical", "error", "warning", "info", "debug"}:
        sys.exit("API_LOG_LEVEL attendu : critical, error, warning, info ou debug")
    config = uvicorn.Config(
        app, host=host, port=port, workers=1, log_level=level, access_log=False
    )
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            sock.listen()
        except OSError as exc:
            sys.exit(f"Adresse ou port indisponible {host}:{port} ({exc})")
        print(f"Écoute sur {host}:{port}", flush=True)
        uvicorn.Server(config).run(sockets=[sock])


if __name__ == "__main__":
    main(sys.argv[1])
