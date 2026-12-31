# Evidence

Real screenshots of real results, nothing edited or simulated. All captures are present:
01–17 and 19. Terminal captures (02, 07, 08, 13, 15, 17, 19) are renderings of the real command
output saved verbatim in `raw/*.txt`. `raw/zap-report.*` is the ZAP report of CI run 51792296278.
`17-k8s.png` covers pods + service + image + non-root user (17 and 18); `19-k8s-access.png` shows
the API reached from the host through `kubectl port-forward` (local port 18080, as 8080 is taken).
`02-branches.png` lists every PR with its branch: merged branches were deleted on GitHub.

| # | File name | Where / command | What must be visible |
|---|-----------|-----------------|----------------------|
| 1 | `01-github-issues.png` | https://github.com/WiTamb/DevOps/issues?q=is%3Aissue | the 12 issues, labels, open/closed state |
| 2 | `02-branches.png` | https://github.com/WiTamb/DevOps/branches (or `git branch -a`) | one branch per task (`feature/…`, `ci/…`, `security/…`, `docs/…`) |
| 3 | `03-pull-requests.png` | https://github.com/WiTamb/DevOps/pulls?q=is%3Apr | one PR per issue, merged state, linked issues |
| 4 | `04-pr-detail.png` | https://github.com/WiTamb/DevOps/pull/22 → Conversation | description, `Closes #10`, the ZAP finding comment, merged state |
| 5 | `05-pr-checks.png` | a PR → Checks tab | CI jobs run on the pull request (publish skipped on PRs) |
| 6 | `06-github-actions.png` | Actions → latest run on `main` | all jobs green: test, sast, build, deploy-kind, publish + artifacts list |
| 7 | `07-pytest.png` | `pytest --cov=app --cov-report=term-missing` | `29 passed` and the coverage table |
| 8 | `08-docker-containers.png` | `docker compose ps` | 4 containers up, `taskflow-api` **healthy** |
| 9 | `09-dockerhub.png` | Docker Hub repository page → Tags | tags `latest` and the commit SHA, push date |
| 10 | `10-swagger.png` | http://localhost:8000/docs | list of endpoints; optionally a `POST /tasks` → 201 |
| 11 | `11-prometheus.png` | http://localhost:9090/targets and a query `sum(rate(http_requests_total[1m]))` | target `taskflow-api` UP, graph with data |
| 12 | `12-grafana.png` | http://localhost:3000 (after `generate_traffic.py`) | "TaskFlow API" dashboard with all panels filled |
| 13 | `13-json-logs.png` | `docker logs taskflow-api` (or `kubectl logs deploy/taskflow-api`) | JSON lines with `request_id`, `status_code`, `duration_ms`, `trace_id` |
| 14 | `14-jaeger.png` | http://localhost:16686 → service `taskflow-api` → a trace | spans of one request; ideally the same `trace_id` as in #13 |
| 15 | `15-bandit.png` | `bandit -r app scripts -c pyproject.toml` or the `sast-report` artifact | `app/` with 0 findings, severity totals |
| 16 | `16-zap.png` | `zap-report.html` from the `dast-report` artifact | summary with 0 alerts, scanned URLs |
| 17 | `17-k8s.png` | `kubectl get pods -o wide` | pod `taskflow-api-…` `1/1 Running`, 0 restarts |
| 18 | (in `17-k8s.png`) | `kubectl get svc taskflow-api` | type `ClusterIP`, port 8000 |
| 19 | `19-k8s-access.png` | `kubectl port-forward svc/taskflow-api 18080:8000` + `curl http://localhost:18080/health` (or `/docs` in the browser) | the API answering through Kubernetes |

## Links to keep

- Successful pipeline run on `main` (incl. publish): https://github.com/WiTamb/DevOps/actions/runs/51792296278
- Docker Hub image: https://hub.docker.com/r/wiemta/taskflow-api

## Already verified during development (for reference)

| Evidence | Where |
|----------|-------|
| Green CI including Kind deployment, smoke tests and ZAP | https://github.com/WiTamb/DevOps/actions/runs/51322107170 |
| ZAP finding in CI (CORP header) and its fix | PR #22 comment |
| SAST green with report artifact | https://github.com/WiTamb/DevOps/actions/runs/51314282257 |
