# Project Checklist

Maps every requirement of *DevOps Project.pdf* to files, verification commands and evidence.

Statuses: `TODO` · `IN PROGRESS` · `IMPLEMENTED` (written, not yet tested) · `VERIFIED` (actually tested) · `MANUAL ACTION REQUIRED`

## Backend functionality (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| REST API with Task CRUD (in-memory) | `app/main.py` | `uvicorn app.main:app` + Swagger `/docs` | Swagger screenshot | VERIFIED (all endpoints called on a live uvicorn server) |
| Backend < 150 lines | `app/main.py` | `(Get-Content app/main.py).Count` | line count output | VERIFIED (145 lines incl. logging, metrics and tracing) |
| Correct HTTP codes / validation / 404 / empty title | `app/main.py`, `tests/test_main.py` | `pytest --cov=app` | test output | VERIFIED (29 passed, 99 % coverage — only the OTLP exporter line, enabled by env var, is not run in tests) |
| Automated tests, isolated (store reset per test), coverage | `tests/test_main.py` | `pytest --cov=app --cov-report=term-missing` | test output screenshot | VERIFIED (incl. metrics, JSON logs, 500 error path) |

## GitHub workflow (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Repository skeleton & templates | `.github/`, `.gitignore`, `pyproject.toml` | `git ls-files` | — | VERIFIED |
| Issues breaking down the work | `scripts/create-issues.ps1` | `gh issue list --state all` | Issues screenshot | VERIFIED (issues #1–#12 created) |
| One branch + PR per task, Conventional Commits | `docs/github-workflow.md` | `gh pr list --state all` | PR list screenshot | VERIFIED (PRs #13–#25 merged, one branch per task — `docs/evidence/02-branches.png`) |
| ≥ 1 peer review exchange with a classmate | `docs/github-workflow.md` §5 | — | — | NOT REQUIRED (instructor's decision) |

## CI/CD pipeline (15 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Lint (Ruff), tests, coverage, Docker build + container smoke test | `.github/workflows/ci-cd.yml` | GitHub Actions run (`gh run list`) | green run screenshot | VERIFIED (green run: https://github.com/WiTamb/DevOps/actions/runs/51307368729) |
| Docker build, Kind deploy, smoke tests | `.github/workflows/ci-cd.yml`, `scripts/smoke_test.sh` | GitHub Actions run | job logs | VERIFIED (temporary Kind cluster in CI, rollout + 16 smoke checks green: https://github.com/WiTamb/DevOps/actions/runs/51322107170) |
| Publish tested image to Docker Hub (main only, tags `latest` + SHA, same tar as tested) | `.github/workflows/ci-cd.yml` job `publish` | Docker Hub tags, job summary | Docker Hub screenshot | VERIFIED (run 51792296278 on main all green; `wiemta/taskflow-api:latest` and `:96c9c6c…` pulled, same image ID, user 10001) |
| Local deployment of the published image | `k8s/README.md` §7 | `kubectl set image ... wiemta/taskflow-api:<sha>` | screenshot | VERIFIED (published SHA image loaded into Kind, rollout OK, `/health` OK via ClusterIP — checked inside the node, then from the host via port-forward) |

## Containerization (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Slim non-root Dockerfile with healthcheck | `Dockerfile`, `.dockerignore` | `docker build`, `docker ps` (healthy), `docker exec taskflow-api id` | screenshot | VERIFIED (python:3.12-slim, uid 10001, healthy, 198 MB, dependency layer cached on rebuild) |
| Docker Compose (API, Prometheus, Grafana, Jaeger) | `docker-compose.yml` | `docker compose up --build -d` | `docker compose ps` | VERIFIED (api healthy, prometheus, grafana, jaeger up; internal network, named volumes, health-based depends_on) |

## Observability (15 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Prometheus metrics on `/metrics` | `app/main.py`, `monitoring/prometheus.yml` | `curl /metrics`, http://localhost:9090/targets | screenshot | VERIFIED (target `api:8000` health=up, scrape every 5 s) |
| Grafana dashboard (provisioned) | `monitoring/grafana/` | open http://localhost:3000 (anonymous viewer) | dashboard screenshot | VERIFIED (datasource + 9-panel dashboard auto-provisioned; every PromQL query returns real data, p95 ≈ 10 ms) |
| Structured JSON logs | `app/main.py` | `docker compose logs api` | log sample | VERIFIED (timestamp, level, method, path, status_code, duration_ms, request_id, trace_id) |
| Tracing (OpenTelemetry → Jaeger) | `app/main.py`, `docker-compose.yml` | http://localhost:16686, service `taskflow-api` | trace screenshot | VERIFIED (OTLP/HTTP export; trace_id from a log line found in Jaeger with 4 spans) |
| Traffic generator | `scripts/generate_traffic.py` | `python scripts/generate_traffic.py --duration 60` | — | VERIFIED (40 s run: 200/201/204/404/422 responses) |

## Security (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| SAST (Bandit) local + CI, JSON report, severity policy | `security/README.md`, `pyproject.toml`, workflow job `sast` | `bandit -r app scripts -c pyproject.toml --severity-level medium --confidence-level medium` | `sast-report` artifact | VERIFIED (local: app/ 0 findings, 3 LOW triaged; gate proven to fail on a vulnerable sample; green CI: https://github.com/WiTamb/DevOps/actions/runs/51314282257) |
| DAST (OWASP ZAP passive API scan on deployed API, OpenAPI-driven) | `security/README.md`, `scripts/smoke_test.sh`, workflow job `deploy-kind` | ZAP report | `dast-report` artifact (HTML/JSON/MD) | VERIFIED (2 real alerts found — 10021 locally, 90004 in CI — both fixed; CI scan: 0 WARN / 0 FAIL / 120 PASS, run 51322107170) |

## Kubernetes (10 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| Deployment (1 replica, probes, resources, non-root) + ClusterIP Service + ConfigMap | `k8s/*.yaml` | `kubectl get pods,svc` | screenshots | VERIFIED (Kind v0.33 / k8s 1.37: pod 1/1 Running, uid 10001, read-only FS, API answers through the ClusterIP Service, rolling update + rollback OK, runs without observability stack) |
| Local Kind cluster, access via port-forward | `k8s/README.md` | `kubectl port-forward svc/taskflow-api 18080:8000` | `docs/evidence/19-k8s-access.png` | VERIFIED (from the host: `/health` and `/tasks` answered through the port-forward; Avast workaround in `k8s/README.md`) |

## Report & presentation (20 %)

| Requirement | Files | Verification | Evidence | Status |
|---|---|---|---|---|
| README with setup, Docker, API examples | `README.md` | review | — | VERIFIED (all sections; Docker Hub image `wiemta/taskflow-api`) |
| Final report (1–2 pages) | `docs/report/report.tex` → `docs/report/report.pdf` (2 pages), `docs/report.md` | `tectonic docs/report/report.tex` | PDF | VERIFIED (compiled, 2 pages) |
| Presentation (9 slides) + Q&A prep (20 questions) | `docs/presentation.md`, `docs/qa.md` | review | — | VERIFIED (15-slide animated deck with real screenshots: `presentation/TaskFlow-API-presentation.html`) |
| Demo guide (FR) & evidence list | `docs/demo-guide.md`, `docs/evidence/README.md` | review | screenshots | VERIFIED (all captures in `docs/evidence/`, raw outputs in `docs/evidence/raw/`) |
