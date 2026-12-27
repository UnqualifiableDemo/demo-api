# Exploitation locale

Après [installation](setup-api-dev.md), lancer `scripts/api local` au premier
plan. Dans un autre terminal, exécuter `scripts/api health`. Utiliser Ctrl+C
pour arrêter le serveur. Le prochain démarrage repart avec une liste vide.
Un seul worker, sans rechargement automatique. Un échec de réservation du
port interrompt le lancement sans arrêter le processus occupant.

| Variable | Défaut | Rôle |
|---|---|---|
| API_HOST | 127.0.0.1 en local, 0.0.0.0 en démo | Adresse IPv4 d’écoute |
| API_PORT | 8000 | Port de 1 à 65535 |
| API_WEB_ORIGIN | absente | Origine Web autorisée pour /api/v2 uniquement |
| API_LOG_LEVEL | info | critical, error, warning, info ou debug |

```sh
API_PORT=8080 API_LOG_LEVEL=warning scripts/api local
# Dans un second terminal
API_PORT=8080 scripts/api health
```

Sur le Mac, ouvrir [Swagger](http://127.0.0.1:8000/docs),
[ReDoc](http://127.0.0.1:8000/redoc) ou
[OpenAPI](http://127.0.0.1:8000/openapi.json).
Les interfaces HTML utilisent des ressources CDN. Le contrat JSON reste
disponible sans elles.

## Démonstration sur réseau isolé

HTTP en clair, aucune authentification. Tout appareil ayant accès au port
peut lire, modifier et supprimer les clients. Utiliser uniquement des données
fictives. Aucune exposition Internet, aucune redirection de port, aucun usage
en production.

- localhost désigne l’appareil qui appelle. 127.0.0.1 reste limité au Mac
  quand le serveur y écoute. Sur l’iPhone, localhost désigne l’iPhone.
- Relever l’IPv4 du Mac dans les détails de la connexion réseau.
  Pour limiter l’écoute à cette interface, renseigner la variable shell
  IP_DU_MAC puis lancer `API_HOST="${IP_DU_MAC:?IPv4 requise}" scripts/api demo`.
  Reprendre la même variable API_HOST pour health. La commande seule
  `scripts/api demo` écoute sur 0.0.0.0, donc toutes les interfaces IPv4.
  Ne l’utiliser que sur un réseau de confiance isolé.
- Depuis le téléphone sur le même réseau, viser `http://<IPv4-du-Mac>:8000/health`.
  Vérifier la joignabilité entre appareils et les éventuelles restrictions
  de connexions entrantes du pare-feu macOS. Ne désactiver aucune protection.
- Pour Flutter, valider sur iPhone l’[autorisation réseau local](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy)
  et les règles [App Transport Security](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsallowslocalnetworking)
  applicables à la cible HTTP avant intégration.
- [CORS](https://developer.mozilla.org/fr/docs/Web/HTTP/Guides/CORS)
  concerne les appels interorigines des navigateurs. Swagger sur la même
  origine, les clients natifs et curl ne nécessitent aucune ouverture CORS.
  Aucune origine supplémentaire autorisée.

## Autoriser Flutter Web en local

```sh
API_HOST=127.0.0.1 API_PORT=8000 \
  API_WEB_ORIGIN=http://127.0.0.1:8080 scripts/api local
```

Sans API_WEB_ORIGIN, aucun middleware CORS n’est installé. Si elle est
définie, fournir une seule origine HTTP ou HTTPS telle que sérialisée par le
navigateur, en minuscules, avec port non standard éventuel. Une valeur vide,
un joker, une liste, des identifiants, un chemin même réduit à /, une requête
ou un fragment empêchent le démarrage. localhost et 127.0.0.1 sont distincts.

Seule la sous-application /api/v2 répond aux prévols CORS pour GET, POST,
PUT, PATCH et DELETE. Content-Type permet le JSON. Aucun credential et
aucune exposition supplémentaire de Location. La v1 et /health sont inchangés.
Après modification de la variable, redémarrer le processus. CORS contrôle
la lecture par le navigateur et ne remplace pas la restriction d’écoute à
la boucle locale.
