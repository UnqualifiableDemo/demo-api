# Qualification locale du 16 décembre 2026

> Note de publication V2. Le dépôt demo-automation est privé. Son accès est facultatif pour utiliser cette application. Les constats ci-dessous datent des essais d’origine.

macOS 26.6.2 (25G83), arm64, 143 Gio disponibles au contrôle initial.
Git 2.54.0, uv 0.13.7. Python détectés par uv avec cache temporaire
3.9.6, 3.11.18, 3.14.6, 3.14.10 et 3.15.2. Sélection explicite de
3.14.6 du framework Python, isolé dans .venv sans paquets globaux.

Lecture GitHub par Git HTTPS vérifiée sur les deux tags privés v1.0.0.
gh absent du PATH. Les copies DEMO-v1 sont propres et détachées sur
3d1d29f (mobile) et 9b5cb85 (automation). Les deux branches develop
existantes comportent des changements locaux antérieurs. Le POC historique
n’a pas de dépôt Git à sa racine.

Inventaire en lecture seule des exécutables et métadonnées V1, sans lancer
les outils mobiles ni les tests V1. Flutter 3.50.1, Dart 3.14.0, Xcode 27.2,
Node 26.10.0, npm 11.19.1, Appium 4.0.2, XCUITest Driver 13.1.0,
WebDriverAgent 17.0.2, Inspector 2026.11.5, Robot Framework 7.5.1,
AppiumLibrary 3.2.1, Appium Python Client 5.3.1 et Selenium 4.46.0.
L’iPhone et sa version iOS ne sont pas intervenus dans cette qualification.

## Sources et décisions

Les métadonnées JSON PyPI des cinq projets déclarent Python 3.14 et
des roues universelles py3-none-any. Versions stables fixées après contrôle
des prérequis, puis vérifiées ensemble sur l’hôte.

| Source officielle | Python minimum | Usage retenu |
|---|---|---|
| [FastAPI 0.168.1](https://pypi.org/project/fastapi/0.168.1/) | 3.11 | Routage, injection et OpenAPI, accepte Pydantic ≥ 2.9 |
| [Pydantic 2.14.4](https://pypi.org/project/pydantic/2.14.4/) | 3.10 | Booléens stricts et MISSING pour distinguer omission et null |
| [Uvicorn 0.58.0](https://pypi.org/project/uvicorn/0.58.0/) | 3.11 | Serveur ASGI sans extras |
| [pytest 9.2.0](https://pypi.org/project/pytest/9.2.0/) | 3.10 | Tests paramétrés et fixtures |
| [HTTPX 0.29.0](https://pypi.org/project/httpx/0.29.0/) | 3.10 | ASGITransport et requêtes HTTP réelles |
| [Ruff 0.17.7](https://pypi.org/project/ruff/0.17.7/) | 3.7 | Analyse statique et formatage dans un seul outil de développement |

Les trois premières dépendances suffisent à l’exécution. pytest, HTTPX et
Ruff appartiennent au groupe dev. Parmi les 23 distributions installées,
[pydantic-core 2.50.5](https://pypi.org/project/pydantic-core/2.50.5/#files)
utilise une roue cp314-cp314-macosx_11_0_arm64 et Ruff une roue
py3-none-macosx_11_0_arm64. Les autres sont universelles. Le verrou
conserve les sources et empreintes des distributions.

## Reproduire depuis la racine du dépôt

Installer au préalable uv et CPython 3.14.6 ARM64. Le premier téléchargement
nécessite l’accès à PyPI ou un cache déjà alimenté.

```sh
uv --version
uv --cache-dir .uv-cache python list --only-installed
scripts/api install
.venv/bin/python -V
uv --cache-dir .uv-cache pip check
scripts/api test
scripts/api smoke
```

Le lanceur définit le cache local et exécute
`uv sync --locked --no-build --no-python-downloads --python 3.14.6`.
L’installation échoue si le verrou diverge ou si cette version manque.
Pour reformater, utiliser `.venv/bin/ruff format app scripts tests`.
Après modification du contrat, exécuter `scripts/api export` et examiner
le diff de [l’export](openapi.json) avant les tests.

Voir [le bilan des essais](development-api-v1.md).
