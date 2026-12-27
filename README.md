# demo-api

[Démarrage et CORS](docs/run-api.md)

Avec demo-api 3.0.0 et demo-mobile 2.3.0, utiliser [le contrat français et ses exemples](docs/api-francais.md) sous `/api/v2/clients`. Le serveur partage les mêmes fiches avec la v1.

[FastAPI — gestion des clients](docs/release-v1.md) pour Unqualifiable Demo V3. Le contrat historique `/api/v1` reste compatible avec [demo-mobile 2.0.0+4](https://github.com/UnqualifiableDemo/demo-mobile). Licence [MIT](LICENSE).

## Démarrage rapide

Avec uv et CPython 3.14.6 installés, depuis la racine du dépôt, exécuter

```sh
scripts/api install
scripts/api test
scripts/api local
```

Ouvrir [Swagger UI](http://127.0.0.1:8000/api/v2/docs). Dans un autre terminal,
exécuter `scripts/api health`. Arrêter avec Ctrl+C. Chaque redémarrage
efface les données. Un seul worker et aucune authentification. Utiliser
uniquement des données fictives en environnement pédagogique isolé.

## Documentation

- [Rapport de développement et qualification](docs/development-api-v1.md)
- [Contrat REST v1 et exemples curl](docs/api-contract.md) et [OpenAPI](docs/openapi.json)
- [Installation](docs/setup-api-dev.md) et [exploitation locale et réseau](docs/run-api.md)
- [Spécifications issues de Flutter V1](docs/specifications-api-v1.md)
- [Architecture et évolutions](docs/architecture.md)

Pour régénérer les deux contrats, exécuter `scripts/api export`. Pour contrôler le
cycle de vie sur un port local temporaire, exécuter `scripts/api smoke`.

[PostgreSQL V3, migrations et qualification locale](docs/v3.md)
