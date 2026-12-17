# Rapport de développement et qualification de demo-api

> Note de publication V2. Le dépôt demo-automation est privé. Son accès est facultatif pour utiliser cette application. Les constats ci-dessous datent des essais d’origine.

16 décembre 2026 · Unqualifiable Demo V2 · dépôt 0.1.0 · contrat REST v1

**GO technique pour préparer l’intégration Flutter après validation du jalon.**
Les 34 tests passent. Les échanges HTTP sur le Mac confirment les opérations,
les erreurs et la remise à zéro après redémarrage. La liaison avec l’iPhone
reste à qualifier dans le prochain jalon. Aucune intégration engagée.

## 1. Périmètre et environnement

Le dépôt indépendant `~/Code/demo-api` contient une API FastAPI, un dépôt
mémoire, les tests, les scripts et la documentation. Aucun accès à une base,
aucune authentification, aucun ajout à Flutter ou Robot Framework.

iMac arm64, macOS 26.6.2, 143 Gio disponibles à l’audit. Git 2.54.0,
uv 0.13.7 et CPython 3.14.6 isolé. FastAPI 0.168.1, Pydantic 2.14.4,
Uvicorn 0.58.0, pytest 9.2.0, HTTPX 0.29.0 et Ruff 0.17.7.
Voir [l’inventaire et les sources](setup-api-dev.md).

## 2. Référence fonctionnelle et décisions

La [lecture du tag mobile v1.0.0](specifications-api-v1.md) confirme que
l’id est une chaîne. Un UUID v4 remplace le compteur et reste stable
pendant les mises à jour. Le serveur retire les espaces périphériques,
préserve les zéros du téléphone et la casse de l’e-mail, refuse une adresse
déjà prise sans distinction de casse et exclut le client courant du contrôle.
Le modèle reprend les énumérations internes, les deux préférences indépendantes
et les champs obligatoires du formulaire. Une erreur laisse l’état intact.

Le [contrat](api-contract.md) décrit les huit opérations, le filtrage
et les erreurs. L’ordre est celui de création. PUT efface les options
omises, PATCH conserve les champs absents, null ou une chaîne vide
effacent téléphone et ville. Une seconde suppression réussit avec 204,
conformément à la suppression silencieuse de la V1.

Le [découpage](architecture.md) isole schémas, routes, domaine et stockage.
Les services utilisent ClientRepository. Un verrou couvre la lecture,
la vérification et l’écriture. Une future implémentation PostgreSQL devra
garantir l’unicité normalisée et les transactions. Une dépendance au routeur
permettra de protéger le portefeuille partagé tout en laissant /health public.

## 3. Arborescence versionnée

```text
demo-api/
├── .gitignore, .python-version, pyproject.toml, uv.lock
├── AGENTS.md, CHANGELOG.md, README.md
├── app/
│   ├── __init__.py, config.py, main.py, routes.py, schemas.py
│   └── domain.py, errors.py, repository.py, service.py
├── docs/
│   ├── api-contract.md, architecture.md, development-api-v1.md
│   ├── openapi.json, run-api.md, setup-api-dev.md
│   └── specifications-api-v1.md
├── scripts/
│   └── api, manage.py, smoke.py
└── tests/
    ├── conftest.py
    ├── integration/test_api.py
    └── unit/test_service.py
```

## 4. Tests développeur

| Contrôle | Résultat observé |
|---|---|
| Unitaire | 11/11, dont format e-mail, normalisation, isolation, unicité et stabilité de l’id |
| Intégration HTTP ASGI | 23/23, dont CRUD, types JSON, conflits, absence de mutation, statuts, en-têtes et OpenAPI |
| Concurrence dans le service | 32 tentatives, 8 threads, une seule création et 31 conflits |
| Concurrence ASGI | 12 POST concurrents, un 201, onze 409 et un seul client en mémoire |
| Incident simulé par injection | 500 INTERNAL_ERROR, journal sans message sensible ni valeur de filtre |
| Ruff | Analyse et formatage validés sur 14 fichiers Python |

Les cas de concurrence et d’incident sont inclus dans les 34 tests. Aucun
test de charge prolongée ni incident 500 provoqué sur le serveur réseau.

## 5. Qualification HTTP réelle

`scripts/api smoke` a démarré deux processus Uvicorn successifs sur le
même port dynamique de 127.0.0.1. HTTPX a émis des requêtes TCP. /health
a renvoyé 200 et le statut ok. /docs et /redoc ont renvoyé 200 et les pages
HTML attendues. /openapi.json a renvoyé 200 et le contenu de
[l’export](openapi.json). Les réponses du CRUD hors 204 sont en
application/json. Le tableau abrège le chemin en C pour /api/v1/clients.

| Requête | Statut | Observation |
|---|---|---|
| GET C | 200 | [] |
| POST C | 201 | Location correspond à C/{id}, téléphone et ville null |
| GET C/{id} | 200 | Corps identique à la création |
| GET C avec email entouré d’espaces en majuscules | 200 | Tableau contenant le seul client |
| PUT C/{id} | 200 | Téléphone « 0123 », même id |
| PATCH C/{id} | 200 | Ville Paris, téléphone conservé |
| DELETE C/{id} | 204 | Corps vide |
| GET C/{id} | 404 | CLIENT_NOT_FOUND |
| POST C avec {} | 422 | INVALID_REQUEST, champ civility |
| POST C valide | 201 | Nouvelle donnée témoin |
| POST C identique | 409 | EMAIL_ALREADY_EXISTS |
| GET C/absent | 404 | CLIENT_NOT_FOUND |
| PATCH du témoin avec e-mail « x » | 422 | INVALID_FIELD |
| POST sur l’URL individuelle | 405 | METHOD_NOT_ALLOWED et Allow présent |
| GET du témoin depuis un second client HTTP | 200 | Témoin intact |
| GET C après arrêt et redémarrage | 200 | [] sans suppression du témoin |

Extrait du POST réel avec données fictives, réponse 201 et emplacement
`/api/v1/clients/da5147d1-d3ae-4206-bc90-3bef9bdb451e`.

```json
{"civility":"female","lastname":"Aumaly","firstname":"Anne","email":"anne@example.org","phone":null,"city":null,"customerType":"individual","emailNotifications":true,"smsNotifications":false,"id":"da5147d1-d3ae-4206-bc90-3bef9bdb451e"}
```

Les [requêtes exécutées](../scripts/smoke.py) et les
[exemples curl](api-contract.md) permettent de rejouer le scénario.
La qualification a utilisé HTTPX. Les exemples curl et le rendu JavaScript
interactif des interfaces dans un navigateur n’ont pas été testés séparément.

## 6. Reproductibilité et exploitation

Une copie propre des fichiers de l’index Git, sans .venv, a servi à recréer
l’environnement avec `scripts/api install` en utilisant le cache uv hors ligne.
23 distributions installées sous 3.14.6, uv pip check réussi, 34 tests
réussis et export OpenAPI identique octet pour octet après régénération.
Le premier téléchargement PyPI avait été effectué sur le Mac.

`scripts/api local` puis `scripts/api health` sur 127.0.0.1:8000.
Arrêt manuel par Ctrl+C. Les essais automatisés ont utilisé SIGTERM et
observé l’arrêt propre. Un deuxième lancement sur le port occupé a échoué
sans arrêter le premier. Un port invalide et une écoute hors boucle locale
en mode local ont été refusés.

La commande `API_HOST=127.0.0.1 scripts/api demo` a aussi été vérifiée.
Le [mode réseau](run-api.md) est documenté. Aucun essai depuis l’iPhone,
aucune écoute sur les interfaces LAN et aucun changement de pare-feu, iOS
ou routeur. Vérifier la connexion locale et les règles ATS avant Flutter.

## 7. Difficultés, limites et revue des critères

La première spécification reçue était coupée dans POST. La reprise des
30 sections a conduit à compléter les erreurs codifiées, l’export, les
scripts et les essais négatifs et de redémarrage. Le cache uv par défaut
était inaccessible dans le bac à sable. Le cache du projet permet de
reproduire l’installation. Les accès PyPI et les écoutes locales ont été
réalisés avec autorisation d’exécution adaptée.

| Critères d’acceptation regroupés | Vérification |
|---|---|
| Environnement, dépôt, venv, compatibilité, verrou et réinstallation | Validés par l’audit et la copie propre |
| Modèle V1, JSON, méthodes REST, règles et erreurs | Validés par lecture du tag, tests et échanges réels |
| Concurrence, unicité, mémoire et redémarrage | Validés dans le périmètre mono-processus |
| Swagger, ReDoc, export et documentation | Pages servies, contrat vérifié et documents présents. Rendu navigateur non évalué |
| Tests, CRUD, cas négatifs, démarrage et arrêt | Réussis |
| Préparation réseau, SQL et authentification | Procédures et points d’extension documentés. Aucune authentification implémentée |
| Confidentialité et préservation V1 | Revue des fichiers suivis et des états Git, aucun secret détecté |

Risques résiduels connus : perte des données à l’arrêt, stockage sans limite
et recherche linéaire, accès partagé sans authentification ni chiffrement,
ressources CDN nécessaires aux interfaces. Usage pédagogique isolé uniquement.
Les essais ne couvrent ni la production ni la connectivité mobile.

## 8. État Git et décision

Dépôt local sur develop, socle 3294e3b complété par la revue du contrat.
main reste sur fcc82e7. Aucun distant configuré, push, merge, tag ou release.
Les modifications préexistantes de demo-mobile et demo-automation sont
toujours présentes. Les tags v1.0.0 pointent sur 3d1d29f et 9b5cb85,
les deux copies DEMO-v1 sont propres et détachées. Aucune écriture dans
le POC, les environnements V1 ou leurs configurations.

**GO pour le jalon API local.** Aucun blocage identifié pour passer à la
préparation Flutter après validation explicite. La qualification de bout
en bout sur iPhone reste ouverte.
