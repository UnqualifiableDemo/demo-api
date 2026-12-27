# Journal des modifications

## 3.0.0 — 27 décembre 2026

Le dépôt PostgreSQL optionnel partage les clients entre v1 et v2. Compose initialise le volume local et Alembic applique la migration 001. La mémoire reste le choix par défaut. Les deux contrats OpenAPI changent uniquement de version.

## 2.0.0

Le préfixe /api/v2 est conservé. Deux ruptures depuis v1.2.0 concernent les clients français. POST et PUT exigent au moins deux caractères après trim pour nom et prenom. PATCH applique cette règle aux champs présents. Une initiale produit 422 CHAMP_INVALIDE. Le 405 disparaît du schéma français. Lire detail et Allow pour un POST sur une route de détail. CORS facultatif via API_WEB_ORIGIN.

## Non publié

- CORS facultatif sur /api/v2 via API_WEB_ORIGIN. POST, PUT et PATCH exigent deux caractères après élagage pour nom et prenom fournis. La v2 délègue désormais les erreurs 405 à FastAPI.

- Retrait de la réponse 405 du contrat OpenAPI v2 sans ajout de réponse de remplacement.
- En v2, les champs `nom` et `prenom` exigent chacun deux caractères minimum après retrait des espaces périphériques en POST, PUT et PATCH.

## 1.2.0 — 2026-12-25

- Ajout du contrat français sous `/api/v2/clients`, avec filtre par `mail`, énumérations et erreurs en français.
- Partage des fiches et des identifiants avec le contrat v1.
- Ajout de Swagger sous `/api/v2/docs`, de l’export OpenAPI v2 et de tests de compatibilité.

## 1.0.0 — Candidate

- Ajout du contrôle de disponibilité et du contrat REST v1 des clients.
- Stockage en mémoire, unicité de l’e-mail, recherche et modifications partielles.
- Ajout des tests unitaires, des tests ASGI et du contrôle HTTP local.
- Codes d’erreur stables, journalisation filtrée et export OpenAPI vérifié.
- Lanceur local et réseau, qualification après redémarrage, contrôle Ruff.
