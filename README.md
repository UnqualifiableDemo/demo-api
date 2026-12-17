# demo-api

[FastAPI — gestion des clients](docs/release-v1.md) pour Unqualifiable Demo V2. La version 1.0.0 fournit le contrat HTTP sous `/api/v1`. Elle fonctionne seule ou avec [demo-mobile 2.0.0+4](https://github.com/UnqualifiableDemo/demo-mobile). Licence [MIT](LICENSE).

## Démarrage rapide

Avec uv et CPython 3.14.6 installés, depuis la racine du dépôt, exécuter

```sh
scripts/api install
scripts/api test
scripts/api local
```

Ouvrir [Swagger UI](http://127.0.0.1:8000/docs). Dans un autre terminal,
exécuter `scripts/api health`. Arrêter avec Ctrl+C. Chaque redémarrage
efface les données. Un seul worker et aucune authentification. Utiliser
uniquement des données fictives en environnement pédagogique isolé.

## Documentation

- [Rapport de développement et qualification](docs/development-api-v1.md)
- [Contrat REST et exemples curl](docs/api-contract.md) et [OpenAPI](docs/openapi.json)
- [Installation](docs/setup-api-dev.md) et [exploitation locale et réseau](docs/run-api.md)
- [Spécifications issues de Flutter V1](docs/specifications-api-v1.md)
- [Architecture et évolutions](docs/architecture.md)

Pour régénérer le contrat, exécuter `scripts/api export`. Pour contrôler le
cycle de vie sur un port local temporaire, exécuter `scripts/api smoke`.
