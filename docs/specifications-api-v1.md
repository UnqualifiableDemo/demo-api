# Référence fonctionnelle avant définition du contrat

Lecture par git show et git grep de demo-mobile v1.0.0 (3d1d29f).

- lib/domain/client.dart définit ClientDetails et Client. L’id est une String.
  Le compteur de lib/data/in_memory_client_repository.dart commence à 1.
  Aucun calcul sur cet id dans le contrat. Un UUID v4 textuel convient pour
  PostgreSQL et évite de réattribuer les mêmes chaînes après redémarrage.
- lib/domain/client_repository.dart expose create, findAll, findById, update,
  delete. La Map conserve l’ordre d’insertion, également repris par
  clients_screen.dart. Une modification ne déplace pas la ligne.
- Le constructeur retire les espaces aux extrémités et transforme téléphone
  et ville vides en null. ClientValidation vérifie nom, prénom puis e-mail
  avec une expression ASCII spécifique. Pas de format de téléphone imposé.
  Le dépôt compare en minuscules en excluant l’id courant, sans changer
  la casse stockée. Une erreur laisse les données intactes.
- client_form.dart exige civilité et type. Les libellés M., Mme., Particulier,
  Professionnel et Association diffèrent des noms internes. Le formulaire
  fournit les deux booléens attendus par le constructeur.
- test/client_repository_test.dart couvre normalisation, isolation, unicité,
  stabilité, non-réutilisation et échecs sans mutation. client_app_test.dart
  couvre aussi validation, annulation, édition préremplie, confirmation de
  suppression, clavier, défilement et thème. Seuls les comportements métier
  sont transposés.

## Points à traduire en HTTP

La V1 retourne null en lecture absente, lève « Client introuvable. » en
modification et ignore une suppression absente. Conserver cette asymétrie
(404, 404, 204). Aucun PATCH ni filtre V1. Appliquer la même validation
après fusion et comparer le filtre comme pour l’unicité. PUT remplace tout,
y compris les champs facultatifs omis. Pas de contradiction métier relevée.

## Comportement attendu en V2

Le serveur arbitre les règles pour tous les consommateurs. Civilité
(male, female), type (individual, professional, association), nom, prénom,
e-mail et les deux préférences sont requis à la création. Les préférences
sont indépendantes, y compris sans numéro de téléphone. Un client supprimé
libère son adresse. Aucune valeur de démonstration n’est préchargée.

Le suivi d’un client repose sur son id immuable. Consulter le
[contrat](api-contract.md) pour les noms JSON, les valeurs nulles et
les erreurs. La future application Flutter devra conserver cet id, mapper
les noms internes des énumérations et interpréter les codes d’erreur.
