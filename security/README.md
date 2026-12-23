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

Documented with issue #10.
