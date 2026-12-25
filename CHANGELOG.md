# Journal des modifications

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
