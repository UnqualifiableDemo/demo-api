# Architecture de demo-api

La fabrique create_app crée une instance de dépôt par application.
Le routeur Clients reçoit un ClientService par Depends. get_repository
lit app.state.repository. Les tests isolent les données avec une nouvelle
application et peuvent substituer cette dépendance via dependency_overrides.

1. routes.py traite les méthodes, les statuts et Location. schemas.py valide
   les types et convertit les noms Python en camelCase. MISSING différencie
   un champ PATCH absent d’une valeur nulle.
2. domain.py construit un Client immuable, normalise les chaînes et valide
   les règles de la [V1](specifications-api-v1.md).
3. service.py attribue les UUID, vérifie l’existence, fusionne les données
   puis contrôle l’e-mail normalisé hors id courant avant toute sauvegarde.
4. repository.py expose le protocole ClientRepository. find_all retourne
   une copie ordonnée, find_by_id et find_by_email renvoient un client ou
   None, save insère ou remplace et delete ignore une absence.
   transaction protège lecture, contrôle et écriture par un verrou réentrant.
   Le dictionnaire est partagé entre requêtes d’un seul processus. La
   recherche d’e-mail est linéaire, adaptée aux petits jeux pédagogiques.
5. errors.py traduit les exceptions. Seule la frontière HTTP intercepte
   les erreurs inattendues. Le journal conserve la classe, la méthode et
   le chemin générique sans corps, paramètres ni message d’exception.
   Le lanceur désactive les journaux d’accès pour éviter d’inscrire le filtre.

## Évolutions hors périmètre

En V3, injecter un adaptateur PostgreSQL à la place du dépôt mémoire.
Conserver le champ original et une clé normalisée unique, un UUID et
un ordre d’insertion explicite. Une transaction devra protéger la fusion
des mises à jour concurrentes, annuler les échecs et traduire un conflit
de contrainte unique en DuplicateEmail. Le verrou Python ne couvre que
le processus courant. Aucun changement de contrat HTTP n’est requis.

Pour une future authentification, ajouter une dépendance à include_router
dans main.py. /health reste déclaré séparément. Un utilisateur authentifié
sera distinct du client géré. Le portefeuille est prévu pour rester partagé.
Les services ne traitent aucune identité ni session.
