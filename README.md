# demo-api

API des clients d’Unqualifiable Demo V2. La version interne du dépôt est
`0.1.0`, la première release stable prévue est `v1.0.0` et le contrat HTTP
est versionné sous `/api/v1`.

## Démarrage local

Depuis la racine du dépôt, avec uv et CPython 3.14.6 installé sur l’iMac, exécuter

```sh
uv venv --python /Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14
uv sync --locked --no-build
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Créer le venv uniquement à la première installation. Ouvrir
[Swagger UI](http://127.0.0.1:8000/docs) ou le
[schéma OpenAPI](http://127.0.0.1:8000/openapi.json). Arrêter avec Ctrl+C.
Un seul processus partage les données entre les requêtes. Tout redémarrage
vide le dépôt. Utiliser des données fictives en local, sans authentification.

## Essai

```sh
curl -i http://127.0.0.1:8000/api/v1/clients \
  -H 'Content-Type: application/json' \
  -d '{"civility":"female","lastname":"Martin","firstname":"Ada","email":"Ada@example.org","phone":"0123456789","city":"Paris","customerType":"professional","emailNotifications":true,"smsNotifications":false}'
curl -G http://127.0.0.1:8000/api/v1/clients --data-urlencode 'email=ada@example.org'
```

| Méthode | Chemin | Succès |
|---|---|---|
| GET | /health | 200 `{"status":"ok"}` |
| GET | /api/v1/clients | 200 tableau en ordre de création, initialement `[]` |
| GET | /api/v1/clients?email=… | 200 tableau de zéro ou un élément |
| GET | /api/v1/clients/{id} | 200 client |
| POST | /api/v1/clients | 201 client avec id et en-tête Location |
| PUT | /api/v1/clients/{id} | 200 client remplacé |
| PATCH | /api/v1/clients/{id} | 200 client modifié |
| DELETE | /api/v1/clients/{id} | 204 sans corps, même si déjà absent |

### Données

- `id` est une chaîne UUID v4 générée par le serveur, stable en modification.
  Toute propriété inconnue, y compris `id` en écriture, donne 422.
- `civility` accepte `male` ou `female`. `customerType` accepte `individual`,
  `professional` ou `association`. Respecter la casse.
- `lastname`, `firstname` et `email` sont des chaînes non vides après
  suppression des espaces périphériques. La syntaxe e-mail reprend la V1.
  La casse est conservée. Filtrage exact et unicité ignorent la casse et les
  espaces périphériques. Un filtre sans correspondance donne `[]`.
- `emailNotifications` et `smsNotifications` exigent des booléens JSON.
- Seuls `phone` et `city` sont facultatifs et acceptent null en POST et PUT.
  Ce sont des chaînes sans espaces périphériques. Un champ vide ou omis
  devient null. Le téléphone conserve ses zéros initiaux.
- PATCH préserve les champs omis. Seuls téléphone et ville sont effaçables
  par null. `{}` conserve le client. Une modification maintient sa position.

### Erreurs

Les erreurs de saisie (422), d’unicité (409) et de client absent en lecture
ou modification (404) renvoient `detail` et `field` (null si non applicable).
Par exemple, une adresse déjà prise renvoie
`{"detail":"Cette adresse e-mail est déjà utilisée.","field":"email"}`.
Aucune écriture en cas d’erreur de validation ou de conflit.

## Architecture et tests

`main.py` assemble une application et un dépôt par instance. FastAPI injecte
le service dans les routes. `schemas.py` définit le JSON et `errors.py` traduit
les erreurs. Le domaine normalise les valeurs. Le service utilise le protocole
ClientRepository pour vérifier l’unicité et enregistrer les changements sous
un même verrou. Un futur adaptateur SQL devra garantir cette atomicité,
l’unicité normalisée et l’ordre de création. Pour les tests, créer une app
neuve ou remplacer `get_repository` via `app.dependency_overrides`.

```sh
uv lock --check
uv pip check
.venv/bin/python -m pytest -q
.venv/bin/python scripts/smoke.py
```

Voir [l’analyse V1](docs/v1.md) et [la qualification locale](docs/qualification.md).
