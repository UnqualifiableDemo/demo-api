# demo-api 2.0.0

Le préfixe /api/v2 est conservé. Deux ruptures depuis v1.2.0 concernent les clients français. POST et PUT exigent au moins deux caractères après trim pour nom et prenom. PATCH applique cette règle aux champs présents. Une initiale produit 422 CHAMP_INVALIDE. Le 405 disparaît du schéma français. Lire detail et Allow pour un POST sur une route de détail. CORS facultatif via API_WEB_ORIGIN.
