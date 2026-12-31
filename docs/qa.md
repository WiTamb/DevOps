# Questions probables du professeur — réponses courtes

## Backend

**1. Pourquoi FastAPI ?**
Il génère automatiquement la documentation OpenAPI et Swagger UI, valide les entrées avec
Pydantic, et il est très concis : indispensable pour rester sous 150 lignes. La spécification
OpenAPI sert aussi au scan DAST de ZAP.

**2. Que se passe-t-il si on redémarre l'application ?**
Toutes les tâches sont perdues : le stockage est un dictionnaire en mémoire. C'est une limite
documentée. En production, on utiliserait une base de données (PostgreSQL par exemple).

**3. Pourquoi une seule réplique dans Kubernetes ?**
Avec deux pods, chaque pod aurait sa propre mémoire, donc ses propres tâches. Le Service
répartirait les requêtes au hasard : on créerait une tâche sur un pod et on ne la retrouverait
pas sur l'autre. Pour monter en charge, il faut d'abord un stockage partagé.

**4. Comment refusez-vous un titre vide ?**
Le titre est typé avec `StringConstraints(strip_whitespace=True, min_length=1)` : Pydantic
enlève les espaces puis exige au moins un caractère. `""` et `"   "` donnent un 422.

**5. Quels codes HTTP renvoyez-vous ?**
200 pour lecture/modification, 201 pour la création, 204 pour la suppression (corps vide), 404
si la tâche n'existe pas, 422 si les données sont invalides, 500 en cas d'erreur inattendue.

## Tests et CI/CD

**6. Comment les tests restent-ils indépendants ?**
Une fixture Pytest appelle `reset_store()` avant et après chaque test : chaque test part d'un
stockage vide, l'ordre d'exécution n'a pas d'importance.

**7. Décrivez votre pipeline.**
`test` (Ruff + Pytest + couverture) et `sast` (Bandit) en parallèle → `build` (image Docker) →
`deploy-kind` (cluster Kind temporaire, smoke tests, scan ZAP) → `publish` (Docker Hub,
uniquement sur main). Chaque étape dépend du succès des précédentes.

**8. Comment garantissez-vous que l'image publiée est celle qui a été testée ?**
L'image est construite une seule fois puis sauvegardée en artifact (`docker save`). Le job Kind
et le job de publication téléchargent ce même fichier : il n'y a pas de reconstruction.

**9. Les pull requests ont-elles accès aux secrets Docker Hub ?**
Non. Le job `publish` a la condition `push sur main`. Les PR exécutent tout le reste sans
secrets ; de plus, GitHub ne transmet jamais les secrets aux PR venant de forks.

**10. Votre pipeline déploie-t-il sur votre cluster local ?**
Non, et c'est volontaire : un runner hébergé par GitHub ne peut pas atteindre mon PC. La CI
déploie dans un cluster Kind créé dans le runner pour prouver que le déploiement fonctionne.
En local, je récupère l'image publiée avec `kubectl set image`. Pour automatiser, il faudrait
un runner auto-hébergé ou un outil GitOps comme Argo CD.

**11. Pourquoi deux tags, `latest` et le SHA ?**
`latest` est pratique pour essayer. Le SHA du commit est immuable et traçable : il indique
exactement quel code tourne, et permet de revenir à une version précise.

## Docker

**12. Quelles bonnes pratiques dans votre Dockerfile ?**
Image `slim`, utilisateur non-root (UID 10001), `requirements.txt` copié avant le code pour le
cache, `HEALTHCHECK`, pas de cache pip, `.dockerignore` qui exclut `.env`, tests et `.git`.

**13. Quelle différence entre le healthcheck Docker et les probes Kubernetes ?**
Le healthcheck Docker marque le conteneur healthy/unhealthy (utilisé par Compose pour
`depends_on`). Kubernetes ignore ce healthcheck et utilise ses propres probes : la readiness
décide si le pod reçoit du trafic, la liveness redémarre le conteneur s'il ne répond plus.

## Observabilité

**14. Quelle différence entre métriques, logs et traces ?**
Les métriques sont des nombres agrégés dans le temps (combien de requêtes, quelle latence). Les
logs décrivent chaque événement (cette requête, ce statut). Les traces montrent le parcours
d'une requête et le temps passé dans chaque étape.

**15. Comment calculez-vous la latence p95 ?**
Avec un histogramme : `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_highr_seconds_bucket[1m])))`.
95 % des requêtes de la dernière minute sont plus rapides que cette valeur.

**16. Comment reliez-vous un log à une trace ?**
Chaque ligne de log contient le `trace_id` du span OpenTelemetry actif. On copie ce `trace_id`
dans la recherche de Jaeger et on retrouve la trace de cette requête précise.

**17. Pourquoi les logs sont-ils en JSON ?**
Un outil (Loki, ELK…) peut les analyser sans regex : on peut filtrer par `status_code`,
`path` ou `request_id`. On ne journalise ni corps, ni en-têtes, ni paramètres, pour ne pas
enregistrer de données sensibles.

## Sécurité et Kubernetes

**18. Quelle différence entre SAST et DAST ?**
Le SAST (Bandit) lit le code source sans l'exécuter et repère des motifs dangereux (eval,
shell=True, secrets en dur). Le DAST (ZAP) teste l'application en fonctionnement, de l'extérieur,
via HTTP. Ils sont complémentaires : ZAP a trouvé des en-têtes manquants que Bandit ne peut pas voir.

**19. Qu'a trouvé ZAP et qu'avez-vous corrigé ?**
Deux alertes : `X-Content-Type-Options` manquant (le navigateur pourrait interpréter une réponse
comme du HTML/JS) et `Cross-Origin-Resource-Policy` manquant (un autre site pourrait intégrer
nos réponses). J'ai ajouté `nosniff` et `same-origin` sur toutes les réponses. Le scan est
maintenant propre. ZAP tourne en mode passif : il analyse le trafic sans lancer d'attaques.

**20. Pourquoi un Service ClusterIP et pas NodePort ou LoadBalancer ?**
ClusterIP n'expose l'API qu'à l'intérieur du cluster, c'est le plus sûr. En local, j'y accède
avec `kubectl port-forward`. Dans le cloud, on ajouterait un Ingress ou un LoadBalancer.

## Questions bonus

**Que feriez-vous avec plus de temps ?** Une base de données, un Ingress, des alertes
Prometheus (taux d'erreur > 5 %), un déploiement GitOps avec Argo CD, et un déploiement cloud.

**Quelle a été la plus grande difficulté ?** L'environnement Windows : l'antivirus Avast
interceptait le HTTPS (erreurs x509 sur git et kubectl). J'ai trouvé la cause en inspectant
le certificat présenté (« Avast Web/Mail Shield Untrusted Root »).
