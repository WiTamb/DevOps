# TaskFlow API

[![CI/CD](https://github.com/WiTamb/DevOps/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/WiTamb/DevOps/actions/workflows/ci-cd.yml)

A small task-management REST API built with FastAPI, used to demonstrate an end-to-end
DevOps workflow: GitHub issues and pull requests, CI/CD with GitHub Actions, Docker,
observability (metrics, logs, traces), security scanning (SAST + DAST) and Kubernetes.

> The application is intentionally simple (in-memory storage, under 150 lines of Python).
> The focus of the project is the delivery pipeline around it.

## Table of contents

- [Features](#features)
- [Technologies](#technologies)
- [Architecture](#architecture)
- [Project structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Local installation and running](#local-installation-and-running)
- [API endpoints](#api-endpoints)
- [Running tests](#running-tests)
- [Docker](#docker)
- [Docker Compose (full stack)](#docker-compose-full-stack)
- [CI/CD pipeline](#cicd-pipeline)
- [Observability](#observability)
- [Security scans](#security-scans)
- [Kubernetes deployment](#kubernetes-deployment)
- [Docker Hub image](#docker-hub-image)
- [Troubleshooting](#troubleshooting)
- [Project limitations](#project-limitations)

## Features

- CRUD REST API for tasks (`id`, `title`, `description`, `completed`) with validation
  (blank titles rejected), proper status codes (200/201/204/404/422) and Swagger UI
- Prometheus metrics on `/metrics`, JSON request logs with `request_id` and `trace_id`,
  OpenTelemetry traces exported to Jaeger
- Pre-provisioned Grafana dashboard (no manual setup)
- 29 automated tests, 99 % coverage
- Slim, non-root Docker image with healthcheck
- GitHub Actions pipeline: lint → tests → SAST → build → deploy to a temporary Kind cluster →
  smoke tests → DAST → publish to Docker Hub (main only)
- Kubernetes manifests with probes, resource limits and a hardened security context

## Technologies

| Area | Tools |
|------|-------|
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic |
| Tests | Pytest, FastAPI TestClient (HTTPX), pytest-cov, Ruff |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions, Docker Hub |
| Observability | prometheus-fastapi-instrumentator, Prometheus, Grafana, python-json-logger, OpenTelemetry, Jaeger |
| Security | Bandit (SAST), OWASP ZAP (DAST) |
| Kubernetes | Kind, kubectl |

## Architecture

```mermaid
flowchart LR
    dev[Developer] -->|push / pull request| gh[GitHub repository]
    gh --> ci

    subgraph ci[GitHub Actions pipeline]
        direction LR
        t[Ruff + Pytest] --> b[Docker build]
        s[Bandit SAST] --> b
        b --> k[Temporary Kind cluster<br/>smoke tests + OWASP ZAP]
        k -->|main only| p[Publish image]
    end
    p --> hub[(Docker Hub<br/>latest + commit SHA)]

    subgraph local[Local machine]
        direction TB
        subgraph compose[Docker Compose]
            api[TaskFlow API :8000]
            prom[Prometheus :9090]
            graf[Grafana :3000]
            jae[Jaeger :16686]
            prom -->|scrape /metrics| api
            graf -->|PromQL| prom
            api -->|OTLP traces| jae
        end
        subgraph kind[Kind cluster]
            svc[Service ClusterIP] --> pod[Pod taskflow-api]
        end
    end
    hub -->|docker pull / kubectl set image| kind
    user[User / Swagger UI] --> api
```

## Project structure

```
.
├── app/
│   ├── __init__.py
│   └── main.py                 # the whole API (145 lines, instrumentation included)
├── tests/test_main.py          # 29 Pytest tests
├── .github/
│   ├── workflows/ci-cd.yml     # CI/CD pipeline
│   ├── ISSUE_TEMPLATE/         # task and bug templates
│   └── pull_request_template.md
├── k8s/                        # ConfigMap, Deployment, Service + README with all commands
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/                # provisioning (datasource, dashboard provider) + dashboard JSON
├── security/README.md          # SAST/DAST policy, commands and results
├── scripts/
│   ├── generate_traffic.py     # demo traffic generator
│   ├── smoke_test.sh           # smoke tests for a deployed API
│   └── create-issues.ps1       # creates the GitHub issues of the project
├── docs/                       # report, presentation, Q&A, demo guide, GitHub workflow, evidence
├── Dockerfile
├── docker-compose.yml
├── requirements.txt / requirements-dev.txt
├── pyproject.toml              # Ruff, Pytest and Bandit configuration
└── CHECKLIST.md                # requirement → files → verification → status
```

## Prerequisites

| Tool | Version used | Needed for |
|------|-------------|------------|
| Python | 3.12 (3.13 also works locally) | running and testing without Docker |
| Docker Desktop / Docker Engine + Compose v2 | 29.x / v5.x | containers and the full stack |
| kubectl | 1.36 | Kubernetes |
| Kind | 0.33 | local Kubernetes cluster |
| Git, GitHub CLI (optional) | — | workflow |

## Local installation and running

```bash
git clone https://github.com/WiTamb/DevOps.git
cd DevOps
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1          # Windows PowerShell
```

```bash
source .venv/bin/activate             # Linux / macOS
```

Install and run:

```bash
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000/docs** (Swagger UI).

Configuration is done with environment variables (see `.env.example`):
`APP_NAME`, `APP_VERSION`, `LOG_LEVEL`, `OTEL_EXPORTER_OTLP_ENDPOINT` (empty = traces not exported).

## API endpoints

| Method | Path | Description | Success | Errors |
|--------|------|-------------|---------|--------|
| GET | `/` | API information | 200 | |
| GET | `/health` | liveness/readiness check | 200 | |
| GET | `/tasks` | list tasks | 200 | |
| GET | `/tasks/{id}` | get one task | 200 | 404, 422 (non-integer id) |
| POST | `/tasks` | create a task | 201 | 422 (missing/blank title, wrong types) |
| PUT | `/tasks/{id}` | replace a task | 200 | 404, 422 |
| DELETE | `/tasks/{id}` | delete a task | 204 | 404 |
| GET | `/metrics` | Prometheus metrics | 200 | |
| GET | `/docs` | Swagger UI | 200 | |

### Request and response examples

```bash
# Linux / Git Bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Write the report", "description": "1-2 pages"}'
```

```powershell
# PowerShell
Invoke-RestMethod -Method Post http://localhost:8000/tasks -ContentType "application/json" `
  -Body '{"title": "Write the report", "description": "1-2 pages"}'
```

Response `201 Created`:

```json
{"title": "Write the report", "description": "1-2 pages", "completed": false, "id": 1}
```

Update (`PUT /tasks/1`, full replacement):

```json
{"title": "Write the report", "completed": true}
```

Errors:

```json
// GET /tasks/999 -> 404
{"detail": "Task 999 not found"}

// POST /tasks {"title": "   "} -> 422
{"detail": [{"type": "string_too_short", "loc": ["body", "title"],
             "msg": "String should have at least 1 character", ...}]}
```

Every response carries `X-Request-ID` (sent back from the client or generated),
`X-Content-Type-Options: nosniff` and `Cross-Origin-Resource-Policy: same-origin`.

## Running tests

```bash
ruff check .
pytest --cov=app --cov-report=term-missing
```

The in-memory store is reset before and after each test, so tests are independent.
Coverage: 99 % (the only line not executed is the OTLP exporter, enabled by an environment variable).

## Docker

```bash
docker build -t taskflow-api:local .
docker run -d --name taskflow -p 8000:8000 taskflow-api:local
docker ps                       # STATUS shows (healthy) after a few seconds
docker logs taskflow            # JSON logs
docker rm -f taskflow
```

Image details: `python:3.12-slim`, unprivileged user UID 10001, dependency layer cached
separately from the code, `HEALTHCHECK` on `/health`, no secrets (`.dockerignore`
excludes `.env`, `.git`, tests and docs). Single Uvicorn process on purpose (in-memory data).

## Docker Compose (full stack)

```bash
docker compose up --build -d
docker compose ps
python scripts/generate_traffic.py --duration 60     # feed metrics, logs and traces
docker compose logs -f api
docker compose down          # add -v to also delete Prometheus/Grafana volumes
```

| Service | URL | Notes |
|---------|-----|-------|
| API | http://localhost:8000/docs | |
| Prometheus | http://localhost:9090 | Status → Targets: `taskflow-api` UP |
| Grafana | http://localhost:3000 | dashboard "TaskFlow API" opens as home page (anonymous viewer; admin/admin or `GRAFANA_ADMIN_PASSWORD`) |
| Jaeger | http://localhost:16686 | service `taskflow-api` |

All services share the internal `taskflow` network; Prometheus starts once the API is healthy.

## CI/CD pipeline

File: `.github/workflows/ci-cd.yml`. Triggered on every pull request and on pushes to `main`.

```
test (Ruff, Pytest + coverage) ─┐
                                ├─> build ─> deploy-kind ─> publish
sast (Bandit)  ─────────────────┘     │         │              │
                                 docker build  Kind cluster   main only:
                                 + container   + smoke tests  push SHA + latest
                                 smoke test    + OWASP ZAP    to Docker Hub
```

| Job | What it does | Artifacts |
|-----|--------------|-----------|
| `test` | checkout, Python 3.12, dependencies, Ruff, Pytest with coverage | `test-reports` |
| `sast` | Bandit full JSON report + gate (fails on medium/high) | `sast-report` |
| `build` | Docker build (layer cache), container smoke test, non-root check, `docker save` | `docker-image` |
| `deploy-kind` | temporary Kind cluster, `kind load`, `kubectl apply`, rollout, port-forward, `scripts/smoke_test.sh`, ZAP API scan | `dast-report` |
| `publish` | push the **same** tested image as `wiemta/taskflow-api:<sha>` and `:latest` | — |

- Pull requests run everything except `publish`, so they never need the Docker Hub secrets.
- Publication uses the repository secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`.
- Nothing is published unless every previous job succeeded.
- **The Kind cluster of the pipeline lives inside the GitHub runner and is deleted after the
  job.** A GitHub-hosted runner cannot reach the Kind cluster on a personal computer; the local
  cluster is updated by pulling the published image (see [Kubernetes](#kubernetes-deployment)).

## Observability

**Metrics** (`/metrics`, scraped every 5 s by Prometheus):

| Metric | Labels | Used for |
|--------|--------|----------|
| `http_requests_total` | `handler`, `method`, `status` | total, req/s, per endpoint, per status code, error rate |
| `http_request_duration_seconds` | `handler`, `method` | average response time |
| `http_request_duration_highr_seconds` | — | p95 latency (fine-grained buckets) |

**Grafana dashboard** (`monitoring/grafana/dashboards/taskflow.json`, provisioned):
total requests, error rate (4xx + 5xx), average response time, p95 latency, requests per second,
latency over time, requests by status code, error rate by class, requests per endpoint.

**Logs**: one JSON line per request on stdout:

```json
{"level": "INFO", "message": "request completed", "method": "GET", "path": "/tasks",
 "request_id": "demo-correlation", "status_code": 200, "duration_ms": 1.1,
 "trace_id": "5af87c1f976bb1f78083d0739331a188", "timestamp": "2026-12-23T10:48:51.748922+00:00"}
```

No body, query string or header is logged. Unhandled errors are logged at `ERROR` with the
stack trace; `/health` probes are logged at `DEBUG` to keep logs readable.

**Traces**: OpenTelemetry auto-instrumentation of FastAPI, exported over OTLP/HTTP to Jaeger,
service name `taskflow-api`. Copy a `trace_id` from a log line into Jaeger's search to see
the matching trace (log ↔ trace correlation).

## Security scans

Details, policy and results: [`security/README.md`](security/README.md).

| | SAST | DAST |
|---|---|---|
| Tool | Bandit | OWASP ZAP `zap-api-scan.py` |
| Target | `app/`, `scripts/` | API deployed in Kind (CI) or Compose (local) |
| Fails the pipeline on | MEDIUM/HIGH severity findings | any WARN/FAIL alert |
| Result | `app/`: 0 findings | 2 alerts found and fixed (missing `nosniff` and CORP headers), now 0 |

```bash
bandit -r app scripts -c pyproject.toml --severity-level medium --confidence-level medium
```

## Kubernetes deployment

Full command reference: [`k8s/README.md`](k8s/README.md).

```bash
kind create cluster --name taskflow
docker build -t taskflow-api:local .
kind load docker-image taskflow-api:local --name taskflow
kubectl apply -f k8s/
kubectl rollout status deployment/taskflow-api
kubectl get pods,svc -l app.kubernetes.io/name=taskflow-api
kubectl logs deploy/taskflow-api
kubectl port-forward svc/taskflow-api 8080:8000     # then http://localhost:8080/docs
kind delete cluster --name taskflow
```

Deployment: 1 replica, readiness and liveness probes on `/health`, requests 100m CPU / 128Mi,
limits 500m CPU / 256Mi, non-root UID 10001, read-only root filesystem, all capabilities dropped.
Service: ClusterIP on port 8000. The app works without the observability stack.

## Docker Hub image

Published by the pipeline for every push to `main`:

```
wiemta/taskflow-api:latest
wiemta/taskflow-api:<commit-sha>
```

Run it or deploy it locally:

```bash
docker run -d -p 8000:8000 wiemta/taskflow-api:latest
kubectl set image deployment/taskflow-api taskflow-api=wiemta/taskflow-api:<commit-sha>
kubectl rollout status deployment/taskflow-api
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `Activate.ps1 cannot be loaded` (PowerShell) | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Port 8000 already in use | stop the other process/container, or `uvicorn ... --port 8001` / `-p 8001:8000` |
| Grafana panels show "No data" | generate traffic (`scripts/generate_traffic.py`), check http://localhost:9090/targets |
| No trace in Jaeger | the API must have `OTEL_EXPORTER_OTLP_ENDPOINT` set (done in Compose); `/health` and `/metrics` are not traced |
| `ImagePullBackOff` in Kind | run `kind load docker-image ...` again |
| `x509: certificate signed by unknown authority` (kubectl / git on Windows) | antivirus HTTPS scanning intercepts TLS: add an exception (see `k8s/README.md`) |
| Docker Desktop crashes (`SIGBUS`) | the disk is full: free space and restart Docker Desktop |

## Project limitations

- **In-memory storage**: tasks are lost on every restart or redeployment, and the app must run
  as a **single process / single replica**. A database (e.g. PostgreSQL) would remove this limit.
- No authentication or authorization (out of scope for the course).
- The Docker Hub image is deployed to the local cluster by a manual `kubectl set image`:
  a GitHub-hosted runner cannot reach a personal cluster (a self-hosted runner or GitOps
  tool such as Argo CD would automate it).
- DAST runs in passive (safe) mode only; no active attack scan.
- Grafana and Jaeger use default demo settings (anonymous viewer, in-memory trace storage).

## Documentation

- [docs/report/report.pdf](docs/report/report.pdf) — final report (2 pages, LaTeX source `report.tex`); [docs/report.md](docs/report.md) — longer Markdown version
- [presentation/TaskFlow-API-presentation.html](presentation/TaskFlow-API-presentation.html) — slides (open in a browser; arrows to navigate, N for notes, F for fullscreen)
- [docs/presentation.md](docs/presentation.md) — presentation plan
- [docs/demo-guide.md](docs/demo-guide.md) — demo script (French)
- [docs/qa.md](docs/qa.md) — likely questions and answers
- [docs/github-workflow.md](docs/github-workflow.md) — issues, branches, PRs, peer review
- [docs/evidence/README.md](docs/evidence/README.md) — screenshots and raw scan outputs
- [CHECKLIST.md](CHECKLIST.md) — requirement tracking
