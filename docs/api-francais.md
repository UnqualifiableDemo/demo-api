# Gérer les clients en français

Démarrer le serveur avec `scripts/api local` puis ouvrir [Swagger en français](http://127.0.0.1:8000/api/v2/docs). Le schéma est disponible sous `/api/v2/openapi.json` et dans [openapi-v2.json](openapi-v2.json).

## Créer une fiche

Envoyer cette fiche à `POST /api/v2/clients`.

```json
{
  "civilite": "madame",
  "nom": "Aumaly",
  "prenom": "Anne",
  "mail": "anne@example.org",
  "telephone": "0612345678",
  "ville": "Paris",
  "typeClient": "professionnel",
  "notificationsMail": true,
  "notificationsSms": false
}
```

Le serveur renvoie 201 et ajoute un `id` généré. L’en-tête `Location` contient le chemin de la fiche. Conserver ce chemin pour les opérations suivantes.

- La civilité accepte `madame` et `monsieur`. Le type accepte `particulier`, `professionnel` et `association`.
- Seuls `telephone` et `ville` sont facultatifs. Les chaînes vides y deviennent `null`. Utiliser une chaîne pour conserver le zéro du téléphone.
- Les deux préférences sont des booléens JSON.
- En POST et PUT, `nom` et `prenom` sont obligatoires et doivent chacun contenir au moins **2 caractères** après retrait des espaces en début et en fin. En PATCH, la règle s’applique aux champs fournis. Les accents sont conservés. Par exemple, `" Li "` devient `"Li"` et `" É "` est refusé avec le statut 422 et le code `CHAMP_INVALIDE`.
- Le mail est unique, sans distinction de casse ni d’espaces périphériques.

## Relire, modifier et supprimer

| Requête | Résultat |
|---|---|
| `GET /api/v2/clients` | 200, liste dans l’ordre de création |
| `GET /api/v2/clients?mail=anne@example.org` | 200, liste de zéro ou un client |
| `GET /api/v2/clients/{id}` | 200, fiche avec son identifiant |
| `PUT /api/v2/clients/{id}` | 200, remplacement complet sans fournir l’identifiant dans le corps |
| `PATCH /api/v2/clients/{id}` | 200, envoyer par exemple `{"ville":"Lyon"}` pour conserver les autres champs |
| `DELETE /api/v2/clients/{id}` | 204, corps vide, même si la fiche a déjà été supprimée |

## Vérifier une erreur

Dans Robot Framework, vérifier le statut HTTP puis le champ `code`. Une deuxième création avec le même mail renvoie 409 et ce corps.

```json
{"code":"MAIL_DEJA_UTILISE","detail":"Cette adresse e-mail est déjà utilisée.","champ":"mail"}
```

Une erreur globale indique `"champ": null`. Les autres codes sont `CLIENT_INTROUVABLE` ou `ROUTE_INTROUVABLE` (404), `REQUETE_INVALIDE` ou `CHAMP_INVALIDE` (422) et `ERREUR_INTERNE` (500).

## Compatibilité

Les fiches créées via la v1 avec un nom ou un prénom d’un seul caractère restent lisibles en v2. Le [contrat v1](api-contract.md) et le contrat français accèdent aux mêmes fiches dans un processus. Une suppression via une version affecte donc aussi l’autre. Le serveur vide la mémoire à chaque redémarrage. Le contrôle technique commun reste `GET /health`.
