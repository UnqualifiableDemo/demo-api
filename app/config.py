import os
import re
import tomllib
from ipaddress import IPv4Address, IPv6Address
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"
VERSION = tomllib.loads(PROJECT.read_text())["project"]["version"]
API_PREFIX = "/api/v1"


def web_origin() -> str | None:
    """Accepte uniquement une origine sérialisée, sans chemin ni identifiants."""
    origin = os.getenv("API_WEB_ORIGIN")
    if origin is None:
        return None
    invalid = ValueError("API_WEB_ORIGIN doit être une origine HTTP(S) exacte")
    match = re.fullmatch(
        r"https?://(?P<host>\[[0-9a-f:.]+\]|[a-z0-9.-]+)(?::(?P<port>[1-9][0-9]{0,4}))?",
        origin,
    )
    if not match or int(match["port"] or 0) > 65535:
        raise invalid
    host = match["host"]
    try:
        if host.startswith("["):
            IPv6Address(host[1:-1])
        elif host.split(".")[-1].isdigit():
            IPv4Address(host)
        elif len(host) > 253 or not all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in host.split(".")
        ):
            raise ValueError("Hôte invalide")
    except ValueError as exc:
        raise invalid from exc
    return origin
