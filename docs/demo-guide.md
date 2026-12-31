# Guide de démonstration (soutenance)

Toutes les commandes dans l'ordre, pour **Windows PowerShell**, depuis la racine du dépôt.
Durée de la démo live : 4 à 5 minutes, intégrée aux slides 4 à 8.

## 0. Préparation (AVANT la soutenance, 15 min avant)

```powershell
# Docker Desktop lancé, au moins 15 Go libres sur C:
docker info --format "{{.ServerVersion}}"

# 1. Stack complète
docker compose up --build -d
docker compose ps                       # api doit être "healthy"

# 2. Cluster Kubernetes
kind get clusters                       # si "taskflow" absent :
kind create cluster --name taskflow
docker build -t taskflow-api:local .
kind load docker-image taskflow-api:local --name taskflow
kubectl apply -f k8s/
kubectl rollout status deployment/taskflow-api

# 3. Données dans les dashboards (laisser tourner pendant la présentation)
.\.venv\Scripts\python.exe scripts\generate_traffic.py --duration 600
```

Onglets à ouvrir dans le navigateur :
- http://localhost:8000/docs (Swagger)
- http://localhost:3000 (Grafana, dashboard « TaskFlow API »)
- http://localhost:16686 (Jaeger)
- http://localhost:9090/targets (Prometheus)
- https://github.com/WiTamb/DevOps (issues, pull requests, Actions)
- la page Docker Hub de l'image

> Si `kubectl` affiche une erreur `x509`, l'antivirus intercepte le HTTPS local : ajoute
> l'exception Avast (voir `k8s/README.md`) **avant** la soutenance, ou, en local uniquement,
> ajoute `--insecure-skip-tls-verify` à la commande. Le port 8080 étant déjà pris sur ce PC,
> utilise `kubectl port-forward svc/taskflow-api 18080:8000`.

## 1. GitHub (slide 3) — 45 s

1. Onglet **Issues** → filtre `is:issue` : les 12 issues et leurs labels.
2. Onglet **Pull requests** → `is:pr` : une PR par issue.
3. Ouvrir une PR (par ex. DAST) : description, `Closes #10`, checks verts, commits.
4. Ouvrir la PR #22 : le commentaire qui explique l'alerte ZAP trouvée par la CI et sa correction.

## 2. API et tests (slide 4) — 1 min

```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing -q
(Get-Content app\main.py).Count           # < 150
```

Dans Swagger (http://localhost:8000/docs) :
1. `POST /tasks` → body `{"title": "Demo soutenance"}` → **201**
2. `GET /tasks` → la tâche apparaît
3. `POST /tasks` → body `{"title": "   "}` → **422** (titre vide refusé)
4. `GET /tasks/9999` → **404** `Task 9999 not found`
5. `DELETE /tasks/{id}` → **204**

## 3. Docker (slide 5) — 30 s

```powershell
docker compose ps
docker exec taskflow-api id                # uid=10001(appuser) → non-root
```

## 4. CI/CD (slide 6) — 1 min

Sur GitHub → **Actions** → dernier run sur `main` :
- graphe des jobs : test + sast → build → deploy-kind → publish
- ouvrir `deploy-kind` : étapes Kind, smoke tests, ZAP
- en bas : artifacts `test-reports`, `sast-report`, `dast-report`
- résumé du job `publish` : tags SHA + latest

Puis Docker Hub : les tags `latest` et `<sha>`.

## 5. Observabilité (slide 7) — 1 min 30

```powershell
curl.exe -s http://localhost:8000/metrics | Select-String "^http_requests_total" | Select-Object -First 5
```

1. **Prometheus** (http://localhost:9090/targets) : `taskflow-api` UP.
2. **Grafana** (http://localhost:3000) : dashboard rempli par le générateur de trafic
   (req/s, p95, taux d'erreur, codes HTTP, endpoints).
3. **Logs JSON + corrélation** :

```powershell
Invoke-WebRequest -UseBasicParsing -Headers @{"X-Request-ID"="soutenance"} http://localhost:8000/tasks | Out-Null
docker logs taskflow-api 2>&1 | Select-String "soutenance"
```

4. Copier le `trace_id` de la ligne affichée → **Jaeger** → champ « Trace ID » (en haut)
   → la trace de cette requête s'affiche (service `taskflow-api`).

## 6. Sécurité (slide 8) — 45 s

```powershell
.\.venv\Scripts\bandit.exe -r app scripts -c pyproject.toml --severity-level medium --confidence-level medium
```

Ouvrir le rapport ZAP : télécharger l'artifact `dast-report` du dernier run et ouvrir
`zap-report.html` (0 alerte). Expliquer les 2 alertes corrigées (`security/README.md`).

## 7. Kubernetes (slide 8) — 1 min

```powershell
kubectl get pods,svc -l app.kubernetes.io/name=taskflow-api -o wide
kubectl describe deployment taskflow-api | Select-String "Replicas|Liveness|Readiness|Limits|Requests" -Context 0,2
kubectl logs deploy/taskflow-api --tail=5
kubectl port-forward svc/taskflow-api 8080:8000
```

Dans un deuxième terminal :

```powershell
Invoke-RestMethod http://localhost:8080/health
Invoke-RestMethod -Method Post http://localhost:8080/tasks -ContentType "application/json" -Body '{"title":"Depuis Kubernetes"}'
```

Option : déployer l'image publiée sur Docker Hub (remplacer `<sha>` par le SHA du commit) :

```powershell
kubectl set image deployment/taskflow-api taskflow-api=wiemta/taskflow-api:<sha>
kubectl rollout status deployment/taskflow-api
```

## 8. Après la soutenance

```powershell
docker compose down
kind delete cluster --name taskflow
```

## Plan B si quelque chose ne marche pas

| Problème | Réaction |
|----------|----------|
| Docker ne démarre pas | montrer les captures de `docs/evidence/` et le run GitHub Actions (qui prouve build, Kind, smoke tests et ZAP) |
| Grafana vide | relancer `generate_traffic.py`, régler la période sur « Last 15 minutes » |
| `kubectl` x509 | expliquer la cause (antivirus) et montrer le job `deploy-kind` de la CI |
| Pas d'Internet | tout fonctionne en local sauf GitHub et Docker Hub : utiliser les captures |
