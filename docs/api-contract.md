# Contrat REST v1 — Clients

La [description OpenAPI](openapi.json) provient de l’application via
`scripts/api export`. Elle décrit les objets ClientCreate, ClientReplace,
ClientPatch et ClientResponse. Le serveur lit les corps en
`Content-Type: application/json` et répond en JSON sauf pour 204.
L’en-tête Location contient le chemin relatif à l’origine du serveur.
Le paramètre de chemin id reste opaque. Encoder les valeurs de query,
en particulier le signe + dans une adresse.

## Essai

```sh
curl -i http://127.0.0.1:8000/api/v1/clients \
  -H 'Content-Type: application/json' \
  -d '{"civility":"female","lastname":"Aumaly","firstname":"Anne","email":"Anne@example.org","phone":"0123456789","city":"Paris","customerType":"professional","emailNotifications":true,"smsNotifications":false}'
curl -G http://127.0.0.1:8000/api/v1/clients --data-urlencode 'email=anne@example.org'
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

Chaque réponse indique un code stable, un message et le champ concerné
(null si l’erreur est globale). Tester le statut puis le code.

| Statut | code | Signification |
|---|---|---|
| 404 | CLIENT_NOT_FOUND | Client absent sur GET, PUT ou PATCH |
| 404 | ROUTE_NOT_FOUND | Chemin inconnu |
| 405 | METHOD_NOT_ALLOWED | Méthode refusée, en-tête Allow conservé |
| 409 | EMAIL_ALREADY_EXISTS | E-mail attribué à un autre client |
| 422 | INVALID_REQUEST | Première erreur FastAPI/Pydantic, par exemple champ absent, mauvais type, JSON invalide ou clé inconnue |
| 422 | INVALID_FIELD | Règle métier, par exemple adresse mal formée ou nom vide |
| 500 | INTERNAL_ERROR | Erreur inattendue, sans trace dans la réponse |

```json
{"code":"EMAIL_ALREADY_EXISTS","detail":"Cette adresse e-mail est déjà utilisée.","field":"email"}
```

La validation de structure précède le traitement métier. Une requête
incorrecte ne modifie aucun client. PUT et PATCH ne créent jamais de client.

### Enchaîner les requêtes

Sur un serveur vide, utiliser ce scénario indépendamment du premier essai.
Le script extrait l’id, contrôle le conflit, puis nettoie sa propre donnée.

```sh
set -e
base=http://127.0.0.1:8000/api/v1/clients
body='{"civility":"female","firstname":"Anne","lastname":"Aumaly","email":"anne@example.org","customerType":"individual","emailNotifications":true,"smsNotifications":false}'
created=$(curl -fsS "$base" --json "$body")
id=$(printf '%s' "$created" | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["id"])')
curl -i "$base/$id"
curl -i -G "$base" --data-urlencode 'email=ANNE@example.org'
curl -i -X PUT "$base/$id" --json "$body"
curl -i -X PATCH "$base/$id" --json '{"phone":"0123","city":null}'
curl -i "$base" --json "$body"
curl -i -X DELETE "$base/$id"
curl -i "$base/$id"
```

Pour les futurs tests, générer une adresse unique par exécution, mémoriser
l’id dès le 201 et supprimer uniquement cette ressource en fin de test,
même si une assertion échoue. Voir [les règles V1](specifications-api-v1.md).
