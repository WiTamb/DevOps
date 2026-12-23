# Project Checklist

Maps every requirement of *DevOps Project.pdf* to files, verification commands and evidence.

Statuses: `TODO` · `IN PROGRESS` · `IMPLEMENTED` (written, not yet tested) · `VERIFIED` (actually tested) · `MANUAL ACTION REQUIRED`

## Backend functionality (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| REST API with Task CRUD (in-memory) | `app/main.py` | `uvicorn app.main:app` + Swagger `/docs` | Swagger screenshot | VERIFIED (all endpoints called on a live uvicorn server) |
| Backend < 150 lines | `app/main.py` | `(Get-Content app/main.py).Count` | line count output | VERIFIED (134 lines incl. logging + metrics) |
| Correct HTTP codes / validation / 404 / empty title | `app/main.py`, `tests/test_main.py` | `pytest --cov=app` | test output | VERIFIED (24 passed, 100 % coverage) |
| Automated tests, isolated (store reset per test), coverage | `tests/test_main.py` | `pytest --cov=app --cov-report=term-missing` | test output screenshot | VERIFIED (incl. metrics, JSON logs, 500 error path) |

## GitHub workflow (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Repository skeleton & templates | `.github/`, `.gitignore`, `pyproject.toml` | `git ls-files` | — | IMPLEMENTED |
| Issues breaking down the work | `scripts/create-issues.ps1` | `gh issue list --state all` | Issues screenshot | VERIFIED (issues #1–#12 created) |
| One branch + PR per task, Conventional Commits | `docs/github-workflow.md` | `gh pr list --state all` | PR list screenshot | IN PROGRESS (PRs opened per issue; merging is done by the student) |
| ≥ 1 peer review exchange with a classmate | `docs/github-workflow.md` §5 | PR conversation | review screenshots | MANUAL ACTION REQUIRED |

## CI/CD pipeline (15 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Lint (Ruff), tests, coverage, Docker build + container smoke test | `.github/workflows/ci-cd.yml` | GitHub Actions run (`gh run list`) | green run screenshot | VERIFIED (green run: https://github.com/WiTamb/DevOps/actions/runs/51307368729) |
| Docker build, Kind deploy, smoke tests | `.github/workflows/ci-cd.yml` | GitHub Actions run | job logs | TODO |
| Publish tested image to Docker Hub (main only) | `.github/workflows/ci-cd.yml` | Docker Hub tags | Docker Hub screenshot | TODO |

## Containerization (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Slim non-root Dockerfile with healthcheck | `Dockerfile`, `.dockerignore` | `docker build`, `docker ps` (healthy), `docker exec taskflow-api id` | screenshot | VERIFIED (python:3.12-slim, uid 10001, healthy, 198 MB, dependency layer cached on rebuild) |
| Docker Compose (API, Prometheus, Grafana, Jaeger) | `docker-compose.yml` | `docker compose up --build -d` | `docker compose ps` | IN PROGRESS (API service verified; monitoring services added in #7) |

## Observability (15 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Prometheus metrics on `/metrics` | `app/main.py`, `monitoring/prometheus.yml` | `curl /metrics`, Prometheus targets UP | screenshot | IN PROGRESS (`/metrics` VERIFIED in container: `http_requests_total{handler,method,status}`, `http_request_duration_seconds`; Prometheus scrape in #7) |
| Grafana dashboard (provisioned) | `monitoring/grafana/` | open http://localhost:3000 | dashboard screenshot | TODO |
| Structured JSON logs | `app/main.py` | `docker compose logs api` | log sample | IN PROGRESS (timestamp, level, method, path, status_code, duration_ms, request_id VERIFIED in container; trace_id added in #7) |
| Tracing (OpenTelemetry → Jaeger) | `app/main.py`, `docker-compose.yml` | http://localhost:16686 | trace screenshot | TODO |
| Traffic generator | `scripts/` | run script | — | TODO |

## Security (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| SAST (Bandit) local + CI, JSON report, severity policy | `security/`, workflow | `bandit -r app -f json` | report artifact | TODO |
| DAST (OWASP ZAP API scan on deployed API) | `security/`, workflow | ZAP report | HTML report | TODO |

## Kubernetes (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Deployment (1 replica, probes, resources, non-root) + ClusterIP Service | `k8s/` | `kubectl get pods,svc` | screenshots | TODO |
| Local Kind cluster, access via port-forward | `docs/demo-guide.md` | `curl localhost:8000/health` | screenshot | TODO |

## Report & presentation (20 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| README with setup, Docker, API examples | `README.md` | review | — | IN PROGRESS |
| Final report (1–2 pages) | `docs/report.md` | review | — | TODO |
| Presentation (8–10 slides) + Q&A prep | `docs/presentation.md`, `docs/qa.md` | review | — | TODO |
| Demo guide & evidence list | `docs/demo-guide.md`, `docs/evidence/README.md` | review | — | TODO |
