# Presentation plan — TaskFlow API (≈ 10 minutes)

9 slides, about 7 minutes of talk + live demo moments, leaving 2–3 minutes for questions.
Speaker notes are in French (language of the defence); slide content is in English.

| # | Slide | Duration |
|---|-------|----------|
| 1 | Title & goal | 0:30 |
| 2 | Architecture | 1:00 |
| 3 | GitHub workflow | 0:45 |
| 4 | Backend & tests | 0:45 |
| 5 | Docker & Compose | 0:45 |
| 6 | CI/CD pipeline | 1:30 |
| 7 | Observability | 1:30 |
| 8 | Security & Kubernetes | 1:15 |
| 9 | Lessons learned & conclusion | 0:45 |
| | Questions | 2:00 |

---

## Slide 1 — TaskFlow API: an end-to-end DevOps pipeline

**Content**
- Name, course, date, repository URL
- Goal: a small REST API (task list) delivered through a complete DevOps chain
- Keywords: GitHub flow · CI/CD · Docker · Observability · SAST/DAST · Kubernetes

**Screenshot:** none (optional: Swagger UI in the background)

**Notes orales (FR)**
> « Bonjour. Mon projet s'appelle TaskFlow API. L'application elle-même est volontairement
> simple : une API REST qui gère une liste de tâches, en moins de 150 lignes. L'intérêt du projet
> est tout ce qui l'entoure : l'organisation sur GitHub, le pipeline CI/CD, les conteneurs,
> l'observabilité, la sécurité et le déploiement sur Kubernetes. »

---

## Slide 2 — Architecture

**Content**
- Mermaid diagram from the README (developer → GitHub → Actions → Docker Hub → Kind; Compose stack)
- FastAPI app: CRUD `/tasks`, `/health`, `/metrics`, `/docs`
- Local stack: API + Prometheus + Grafana + Jaeger

**Screenshot:** architecture diagram (README rendered on GitHub)

**Notes orales (FR)**
> « Le code est poussé sur GitHub. Chaque pull request déclenche GitHub Actions, qui teste,
> analyse, construit l'image, la déploie dans un cluster Kind temporaire, puis, uniquement sur
> main, publie l'image sur Docker Hub. En local, Docker Compose lance l'API avec Prometheus,
> Grafana et Jaeger, et un cluster Kind fait tourner la même image. »

---

## Slide 3 — GitHub workflow

**Content**
- 12 issues with acceptance criteria and labels
- 1 branch + 1 pull request per issue, `Closes #N`
- Conventional Commits, PR template, CI status on every PR
- Findings discussed in PRs (ZAP alert raised and fixed in PR #22)

**Screenshots:** Issues list · Pull requests list · one PR with CI checks and its comment

**Notes orales (FR)**
> « J'ai découpé le travail en 12 issues, chacune avec des critères d'acceptation. Pour chaque
> issue : une branche dédiée, des commits au format Conventional Commits, et une pull request
> liée à l'issue. La CI tourne sur chaque PR et bloque si quelque chose échoue : par exemple, ici dans la
> PR #22, ZAP a détecté un en-tête manquant, je l'ai documenté en commentaire puis corrigé. »

---

## Slide 4 — Backend & tests

**Content**
- FastAPI + Pydantic validation: blank titles rejected (422), 201 on create, 204 on delete, 404 when missing
- 145 lines including metrics, logs and tracing
- 29 Pytest tests, 99 % coverage, store reset between tests

**Screenshots:** Swagger UI · `pytest --cov` output

**Notes orales (FR)**
> « L'API respecte les codes HTTP REST. Pydantic valide les entrées : un titre vide ou composé
> d'espaces est refusé. Le stockage est en mémoire, donc les données sont perdues au redémarrage :
> c'est une limite assumée, et c'est pour ça qu'on a une seule réplique. Les 29 tests sont
> indépendants grâce à une fixture qui vide le stockage. »

---

## Slide 5 — Docker & Docker Compose

**Content**
- `python:3.12-slim`, non-root UID 10001, cached dependency layer, HEALTHCHECK, 198 MB
- `.dockerignore`: no tests, docs, `.git` or `.env` in the image
- `docker compose up --build -d` → 4 services on an internal network

**Screenshots:** `docker compose ps` (api healthy)

**Notes orales (FR)**
> « L'image est basée sur python slim, tourne avec un utilisateur non-root, et copie
> requirements.txt avant le code pour profiter du cache. Une seule commande Compose démarre toute
> la stack, avec un réseau interne et des volumes nommés. »

---

## Slide 6 — CI/CD pipeline

**Content**
- `test` + `sast` → `build` → `deploy-kind` (smoke tests + ZAP) → `publish` (main only)
- The published image is the exact tested image (artifact `image.tar`)
- PRs run without secrets; tags `latest` + commit SHA
- CI Kind cluster ≠ local Kind cluster

**Screenshots:** successful GitHub Actions run (job graph) · artifacts list · Docker Hub tags

**Notes orales (FR)**
> « Le pipeline a cinq jobs. Les tests et Bandit tournent en parallèle ; si les deux passent,
> l'image est construite et sauvegardée comme artifact. Ce même fichier est déployé dans un
> cluster Kind créé dans le runner, testé avec des smoke tests et scanné par ZAP. Sur main
> seulement, ce même fichier est publié sur Docker Hub : l'image publiée est donc exactement celle
> testée. Le cluster Kind de la CI est détruit à la fin ; mon cluster local récupère l'image
> publiée, car un runner GitHub ne peut pas accéder à mon PC. »

---

## Slide 7 — Observability

**Content**
- Metrics: `http_requests_total`, latency histograms → Prometheus → Grafana (provisioned dashboard)
- Logs: JSON with `request_id` and `trace_id`
- Traces: OpenTelemetry → Jaeger; log ↔ trace correlation

**Screenshots:** Grafana dashboard with traffic · Prometheus target UP · a JSON log line · Jaeger trace

**Notes orales (FR)** — *démo live : lancer `generate_traffic.py`, montrer Grafana puis Jaeger*
> « Les trois piliers sont en place. Les métriques alimentent ce dashboard Grafana, créé
> automatiquement par provisioning : requêtes par seconde, latence p95, taux d'erreur. Chaque
> requête produit une ligne de log JSON qui contient un trace_id ; si je copie ce trace_id dans
> Jaeger, je retrouve la trace exacte de la requête. »

---

## Slide 8 — Security & Kubernetes

**Content**
- SAST Bandit: fails on medium/high; `app/`: 0 findings
- DAST OWASP ZAP on the API deployed in Kind (OpenAPI, passive): 2 real alerts found and fixed
- Kubernetes: Deployment (1 replica, probes, limits, non-root, read-only FS) + ClusterIP Service

**Screenshots:** Bandit report · ZAP report (0 alerts) · `kubectl get pods,svc` · API via port-forward

**Notes orales (FR)**
> « Bandit analyse le code statiquement et bloque le pipeline sur les sévérités moyennes ou
> hautes. ZAP teste l'API réellement déployée en s'appuyant sur la spécification OpenAPI : il a
> trouvé deux en-têtes de sécurité manquants, que j'ai corrigés. Sur Kubernetes, le pod a des
> sondes sur /health, des limites de ressources et tourne en non-root avec un système de fichiers
> en lecture seule. »

---

## Slide 9 — Lessons learned & conclusion

**Content**
- 150 lines → reuse existing instrumentation libraries
- Diagnose before fixing (antivirus TLS interception, encoding, full disk)
- Strict pipelines surface real issues
- Next steps: database, GitOps (Argo CD), alerting

**Screenshot:** none

**Notes orales (FR)**
> « J'ai appris à m'appuyer sur des bibliothèques existantes pour rester sous les 150 lignes,
> et à diagnostiquer avant de corriger, par exemple un antivirus qui interceptait le HTTPS. Un
> pipeline strict trouve de vrais problèmes. Pour aller plus loin : une base de données, un outil
> GitOps pour déployer automatiquement, et des alertes. Merci de votre attention, place à vos questions. »
