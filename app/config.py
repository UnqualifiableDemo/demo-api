from pathlib import Path
import tomllib

PROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"
VERSION = tomllib.loads(PROJECT.read_text())["project"]["version"]
API_PREFIX = "/api/v1"
