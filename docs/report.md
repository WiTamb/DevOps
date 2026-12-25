# TaskFlow API — DevOps Project Report

**Author:** Wiem Tamboura · **Repository:** https://github.com/WiTamb/DevOps

## 1. Introduction

The goal of this individual project was to practise DevOps end to end on a small backend
service. I built **TaskFlow API**, a REST API to manage a to-do list, and focused on everything
around the code: task planning on GitHub, automated testing, containerization, a CI/CD
pipeline, observability, security scanning and deployment on Kubernetes.

## 2. Architecture

The application is a single FastAPI service (`app/main.py`, **145 lines** including all
instrumentation) storing tasks in memory. It exposes CRUD endpoints on `/tasks`, `/health`
for probes, `/metrics` for Prometheus and an automatic Swagger UI on `/docs`.

Locally, Docker Compose runs four containers on an internal network: the API, **Prometheus**
(scrapes `/metrics`), **Grafana** (provisioned dashboard) and **Jaeger** (receives OpenTelemetry
traces over OTLP). The same image is deployed on a **Kind** Kubernetes cluster behind a
ClusterIP Service. GitHub Actions builds, tests, scans, deploys to a temporary Kind cluster and
publishes the validated image to Docker Hub.

## 3. Tools and technologies

Python 3.12, FastAPI, Pydantic, Uvicorn · Pytest, pytest-cov, Ruff · Docker, Docker Compose ·
GitHub Issues, Pull Requests, GitHub Actions · prometheus-fastapi-instrumentator, Prometheus,
Grafana, python-json-logger, OpenTelemetry, Jaeger · Bandit, OWASP ZAP · Kind, kubectl, Docker Hub.

## 4. GitHub workflow

The work was split into **12 issues** (structure, API, tests, Docker, CI, logs/metrics,
Grafana/tracing, SAST, Kubernetes, DAST, publishing, documentation), each with acceptance
criteria and a label. Every issue had a dedicated branch (`feature/…`, `ci/…`, `security/…`,
`docs/…`) and a pull request linked with `Closes #N`. Commits follow Conventional Commits
(`feat(api): …`, `ci(security): …`). Issue and PR templates standardize descriptions.
Each PR shows its test evidence and the CI result. Findings were discussed in the PRs
themselves (e.g. the ZAP CORP alert raised and fixed in PR #22). The cross-review with a
classmate was declared optional by the instructor and was not carried out.

## 5. CI/CD implementation

The pipeline (`.github/workflows/ci-cd.yml`) runs on every pull request and on pushes to `main`:

1. **test** — Ruff lint, Pytest (29 tests, 99 % coverage), reports as artifacts;
2. **sast** — Bandit, in parallel with the tests;
3. **build** — Docker image build with layer cache, container smoke test, check of the non-root
   user, then `docker save` as an artifact;
4. **deploy-kind** — temporary Kind cluster in the runner, image loaded, manifests applied,
   rollout awaited, 16 smoke tests through `kubectl port-forward`, OWASP ZAP scan;
5. **publish** — only on `main`: the *same* image file is tagged with the commit SHA and
   `latest` and pushed to Docker Hub using repository secrets.

Pull requests never reach the publish job, so they are fully tested without secrets. The
temporary Kind cluster exists only inside the GitHub runner; my local cluster is updated by
pulling the published image, because a hosted runner cannot reach a personal machine.

## 6. Containerization

The Dockerfile uses `python:3.12-slim`, installs dependencies before copying the code (cached
layer), runs as UID 10001, defines a `HEALTHCHECK` on `/health` and is configured with
environment variables. `.dockerignore` keeps tests, documentation, Git data and `.env` files out
of the image (198 MB). Docker Compose starts the full stack with one command, uses named
volumes for Prometheus and Grafana, and waits for the API to be healthy before Prometheus starts.

## 7. Observability

- **Metrics:** `http_requests_total{handler,method,status}` and latency histograms. The Grafana
  dashboard (provisioned as code) shows total requests, requests per second, average and p95
  latency, error rate, status codes and requests per endpoint.
- **Logs:** one JSON line per request with timestamp, level, method, path, status code,
  duration, `request_id` and `trace_id`; errors are logged with their stack trace; no bodies or
  headers are logged.
- **Tracing:** OpenTelemetry auto-instrumentation exports spans to Jaeger. Because the
  `trace_id` is written in each log line, a log entry can be matched with its trace.

A traffic generator (`scripts/generate_traffic.py`) feeds the dashboard during the demo.

## 8. Security

**SAST:** Bandit scans the code on every run. The pipeline fails on medium or high severity
findings; the full JSON report is kept as an artifact. The API code has no findings; three low
findings in the demo script (non-cryptographic `random`) were reviewed and accepted.

**DAST:** OWASP ZAP runs an API scan driven by the OpenAPI specification against the
application deployed in Kind, in passive (safe) mode, after smoke tests have created data. Any
warning fails the pipeline. ZAP found two real issues — missing `X-Content-Type-Options` and
`Cross-Origin-Resource-Policy` headers — which I fixed in the middleware; the scan is now clean.

## 9. Kubernetes deployment

The manifests define a ConfigMap, a Deployment and a ClusterIP Service. The Deployment uses
**one replica** (in-memory storage), readiness and liveness probes on `/health`, CPU and memory
requests and limits, and a hardened security context (non-root, read-only filesystem, no
capabilities). I verified the rollout, access through the Service, a rolling update and a
rollback on a local Kind cluster. The application runs without the observability stack.

## 10. Challenges and lessons learned

- **The 150-line limit** forced me to rely on existing libraries (instrumentator,
  python-json-logger, OpenTelemetry auto-instrumentation) instead of writing custom code.
- **Windows environment:** an antivirus intercepting HTTPS broke `git` and `kubectl` (x509
  errors), PowerShell 5.1 corrupted UTF-8 files, and a full disk crashed Docker Desktop. I
  learned to diagnose from the evidence (e.g. inspecting the certificate issuer) before fixing.
- **Version drift:** Jaeger 2.x removed the legacy API used by Grafana's Jaeger datasource, so
  traces are explored in the Jaeger UI instead.
- **Security scans find real issues:** the CI scan caught a header that the local scan missed.
  Keeping the pipeline strict (no forced success) made the fix visible in the history.
- Saving the image as an artifact guarantees that the published image is the tested one.

## 11. Conclusion

TaskFlow API is deliberately small, but it goes through a complete, automated delivery chain:
planned work, pull requests checked by CI, tested and scanned code, a reproducible container, a
verified Kubernetes deployment and a published image, with metrics, logs and traces to observe
it. The main limitation is in-memory storage; the next steps would be a database, a GitOps tool
to deploy automatically to a cluster, and alerting rules on the metrics already collected.
