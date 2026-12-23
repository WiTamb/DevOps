# Creates the project labels and the 12 planned GitHub Issues.
# Prerequisites: GitHub CLI installed, `gh auth login` done, run from the repo root
# after the remote repository exists (`gh repo view` must work).
$ErrorActionPreference = "Stop"

$labels = @(
    @{ n = "backend";       c = "1d76db" },
    @{ n = "testing";       c = "0e8a16" },
    @{ n = "docker";        c = "0db7ed" },
    @{ n = "ci-cd";         c = "5319e7" },
    @{ n = "observability"; c = "fbca04" },
    @{ n = "security";      c = "d93f0b" },
    @{ n = "kubernetes";    c = "326ce5" },
    @{ n = "documentation"; c = "c5def5" }
)
foreach ($l in $labels) { gh label create $l.n --color $l.c --force | Out-Null }

$issues = @(
    @{ t = "Initialize project structure"; l = "documentation"; b = "feature/project-setup"; d = @"
Create the repository skeleton: folders, .gitignore, .dockerignore, .env.example,
requirements files, tooling config, issue/PR templates and CHECKLIST.md.
"@; a = @("Folder structure matches the README", "Templates for issues and PRs exist", "No secret is committed") },

    @{ t = "Implement Task CRUD REST API"; l = "backend"; b = "feature/task-api"; d = @"
Implement the FastAPI application with in-memory storage: GET /, GET /health and CRUD on /tasks.
"@; a = @("All endpoints return correct HTTP codes (200/201/204/404/422)", "Empty titles are rejected", "Swagger UI available on /docs", "Backend < 150 lines of Python") },

    @{ t = "Add automated API tests"; l = "testing"; b = "feature/api-tests"; d = @"
Add Pytest tests using FastAPI TestClient with coverage measurement (pytest-cov).
"@; a = @("Tests cover health, CRUD, 404, invalid data, empty title, metrics", "Store reset between tests", "Coverage report generated") },

    @{ t = "Dockerize the application and add Docker Compose"; l = "docker"; b = "feature/docker"; d = @"
Write a slim, non-root Dockerfile with healthcheck, and a docker-compose.yml for the API.
"@; a = @("docker build succeeds", "Container runs as non-root and becomes healthy", "docker compose up --build -d starts the stack") },

    @{ t = "Configure GitHub Actions CI pipeline"; l = "ci-cd"; b = "ci/github-actions"; d = @"
Create the CI workflow: checkout, Python setup, dependencies, Ruff, Pytest, coverage, Docker build.
"@; a = @("Triggered on PRs to main and pushes to main", "Pipeline fails on lint or test failure", "Coverage report uploaded as artifact") },

    @{ t = "Add structured logging and Prometheus metrics"; l = "observability"; b = "feature/observability"; d = @"
Expose Prometheus metrics on /metrics and emit JSON request/error logs.
"@; a = @("/metrics exposes request count, duration, status codes", "Logs are JSON with method, path, status_code, duration_ms, request_id, trace_id") },

    @{ t = "Configure Grafana dashboard and distributed tracing"; l = "observability"; b = "feature/grafana-tracing"; d = @"
Add Prometheus, Grafana (provisioned datasource + dashboard) and Jaeger to Docker Compose;
instrument FastAPI with OpenTelemetry exporting OTLP traces.
"@; a = @("Dashboard visible without manual setup", "PromQL queries match exposed metrics", "Traces for service taskflow-api visible in Jaeger", "trace_id appears in logs") },

    @{ t = "Implement SAST security scanning"; l = "security"; b = "security/sast"; d = @"
Run Bandit locally and in CI, produce a JSON report and fail on a documented severity policy.
"@; a = @("Bandit JSON report kept as artifact", "Pipeline fails on medium/high severity findings", "Policy documented") },

    @{ t = "Deploy the application to Kubernetes"; l = "kubernetes"; b = "feature/kubernetes"; d = @"
Write Deployment and ClusterIP Service manifests and deploy on a local Kind cluster.
"@; a = @("1 replica, readiness/liveness probes on /health", "CPU/memory requests and limits", "Non-root security context", "API reachable through kubectl port-forward") },

    @{ t = "Implement DAST security scanning"; l = "security"; b = "security/dast"; d = @"
Run an OWASP ZAP scan (API scan with OpenAPI spec) against the API deployed in Kind.
"@; a = @("ZAP uses /openapi.json so REST endpoints are covered", "HTML/JSON reports kept as artifacts", "Alerts explained in documentation") },

    @{ t = "Configure Docker Hub publishing and continuous deployment"; l = "ci-cd"; b = "ci/docker-publish"; d = @"
Deploy the built image to a temporary Kind cluster in CI, run smoke tests and DAST,
then publish the same image to Docker Hub on main only.
"@; a = @("PRs run without publication secrets", "Image tagged latest and commit SHA", "Published image is the tested image", "Local deployment procedure for the published image documented") },

    @{ t = "Complete documentation and project deliverables"; l = "documentation"; b = "docs/final-report"; d = @"
Finalize README, final report, presentation, Q&A, demo guide and evidence list.
"@; a = @("README covers setup, Docker, K8s, API examples", "Report is 1-2 pages", "Presentation 8-10 slides", "CHECKLIST.md reflects real status") }
)

foreach ($i in $issues) {
    $criteria = ($i.a | ForEach-Object { "- [ ] $_" }) -join "`n"
    $body = "## Description`n`n$($i.d)`n## Acceptance criteria`n`n$criteria`n`n## Branch`n`n``$($i.b)``"
    $tmp = New-TemporaryFile
    Set-Content -Path $tmp -Value $body -Encoding utf8
    gh issue create --title $i.t --label $i.l --body-file $tmp
    Remove-Item $tmp
}
