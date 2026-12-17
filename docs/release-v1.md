# demo-api v1.0.0 — notes proposées

Première version stable proposée pour Unqualifiable Demo V2. Le service crée, liste, filtre par courriel, consulte, remplace, modifie partiellement et supprime des clients sous `/api/v1/clients`. Le serveur génère les UUID et vérifie les champs et l’unicité des adresses sans distinction de casse. Les erreurs métier disposent de codes stables.

Swagger est disponible sous `/docs`, le contrat sous `/openapi.json` et la santé sous `/health`. Prévoir Python 3.14.6 et uv. Suivre le [guide réseau](run-api.md). Une seule instance en mémoire conserve les données jusqu’à son arrêt. HTTP sans authentification impose un réseau de démonstration isolé et des données fictives.

Utiliser [demo-mobile 2.0.0+4](https://github.com/UnqualifiableDemo/demo-mobile) et [demo-automation 2.0.0](https://github.com/UnqualifiableDemo/demo-automation) avec Anne Aumaly et une adresse unique sur example.org. Le rapport de développement décrit la version antérieure 0.1.0.
