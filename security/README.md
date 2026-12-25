# Security scans

| Type | Tool | Target | When |
|------|------|--------|------|
| SAST (static) | [Bandit](https://bandit.readthedocs.io/) | Python source (`app/`, `scripts/`) | every CI run + locally |
| DAST (dynamic) | [OWASP ZAP](https://www.zaproxy.org/) API scan | the running API (Kind in CI, or local) | every CI run + locally |

Generated reports go to `security/reports/` (git-ignored) and are uploaded as
GitHub Actions artifacts (`sast-report`, `dast-report`).

## SAST — Bandit

### Severity policy

| Finding | Pipeline |
|---------|----------|
| **HIGH** or **MEDIUM** severity (with MEDIUM+ confidence) | ❌ fails |
| **LOW** severity | ⚠️ reported in the JSON report, reviewed manually, does not fail |

Rationale: MEDIUM/HIGH findings (e.g. `eval`, shell injection, hard-coded secrets,
unsafe deserialization, disabled TLS checks) are real risks for an API. LOW findings
are often context-dependent and are triaged below.

### Run locally (PowerShell and Linux — same commands)

```bash
pip install -r requirements-dev.txt
# 1. Full report (all severities) — informational, written to JSON
bandit -r app scripts -c pyproject.toml -f json -o security/reports/bandit.json --exit-zero
# 2. Gate — exits with code 1 if a MEDIUM/HIGH finding exists
bandit -r app scripts -c pyproject.toml --severity-level medium --confidence-level medium
```

On Windows create the folder first if needed: `mkdir security/reports`.

### Current results and triage

`app/` (the API): **0 findings**.

| ID | Severity | Location | Decision |
|----|----------|----------|----------|
| B311 (`random` is not cryptographically secure) | LOW | `scripts/generate_traffic.py` ×3 | **Accepted / false positive**: `random` only picks demo task titles and ids in a traffic generator; no security decision depends on it. |
| B310 (`urllib.urlopen` with arbitrary scheme) | MEDIUM | `scripts/generate_traffic.py` | **Suppressed with `# nosec B310`**: the URL is the demo target passed by the user on the command line; the script is a local dev tool, not deployed. |

Design choices that keep the scan clean: no `eval`/`exec`, no `subprocess`, no secrets in
code (configuration through environment variables), Pydantic validation of all inputs.

## DAST — OWASP ZAP

### What is scanned

- **Target**: only this project's API — the Kind deployment inside the CI runner
  (`kubectl port-forward` → `http://localhost:8000`), or the local Docker Compose API.
- **Tool**: `zaproxy/zap-stable:2.17.1`, script `zap-api-scan.py` with the OpenAPI definition
  (`/openapi.json`), so every REST operation (`GET/POST/PUT/DELETE /tasks…`, `/`, `/health`)
  is requested — not only pages a spider could find.
- **Mode**: `-S` (safe mode) = **passive scan only**: ZAP inspects requests/responses (headers,
  information leaks, cookies, content types) and does not launch attacks.
- **Test traffic**: `scripts/smoke_test.sh` runs first and seeds tasks #1–#12, so ZAP sees
  real `200`/`204` responses on `/tasks/{task_id}` and not only `404`.

### Policy

ZAP exits with a non-zero code on any **WARN** or **FAIL** alert → the CI job fails.
No `-I` flag and no `|| true`: alerts are fixed, or an accepted risk must be documented here
(and configured with a ZAP rules file `-c`). Reports (`zap-report.html|json|md`) are uploaded
as the `dast-report` artifact and the Markdown summary is shown in the job summary.

### Run locally (against Docker Compose)

```bash
docker compose up --build -d
bash scripts/smoke_test.sh http://localhost:8000        # Git Bash / Linux
```

```powershell
# PowerShell
docker run --rm --network taskflow -v "${PWD}\security\reports:/zap/wrk:rw" zaproxy/zap-stable:2.17.1 `
  zap-api-scan.py -t http://api:8000/openapi.json -f openapi -S -r zap-report.html -J zap-report.json -w zap-report.md
```

```bash
# Linux
docker run --rm --network taskflow -v "$PWD/security/reports:/zap/wrk:rw" zaproxy/zap-stable:2.17.1 \
  zap-api-scan.py -t http://api:8000/openapi.json -f openapi -S -r zap-report.html -J zap-report.json -w zap-report.md
```

`--network taskflow` puts ZAP on the Compose network so it reaches the API as `http://api:8000`.

### Results and fixes

| Run | Alerts | Action |
|-----|--------|--------|
| First scan | **WARN 10021 — X-Content-Type-Options header missing** on `/`, `/health`, `/tasks`, `/openapi.json` | Without `nosniff`, a browser may "sniff" a response and interpret it as HTML/JS (XSS vector). **Fixed**: the middleware now adds `X-Content-Type-Options: nosniff` to every response (covered by a unit test). |
| Local re-scan | 0 WARN, 0 FAIL, 114 rules passed | — |
| First CI scan (Kind) | **WARN 90004 — Cross-Origin-Resource-Policy header missing** on all 6 URLs (the CI scan ran 119 rules vs 114 locally, so it caught one more issue) | Without CORP, another website can embed the API's responses in its own page (cross-origin read / Spectre-style leaks). The API has no browser front-end, so the strictest value is used. **Fixed**: `Cross-Origin-Resource-Policy: same-origin` added to every response (unit test). |
| After both fixes | see the latest `dast-report` artifact | — |

Why no other alerts: the API returns JSON only, sets no cookies, exposes no stack traces
(unhandled errors return a generic 500 and are logged server-side), and the `server` header
only says `uvicorn`, without a version number.
