# GitHub Workflow

This project follows a simple **issue → branch → pull request → review → merge** flow.

## 1. Issues and branches

| # | Issue | Branch | Label |
|---|-------|--------|-------|
| 1 | Initialize project structure | `feature/project-setup` | documentation |
| 2 | Implement Task CRUD REST API | `feature/task-api` | backend |
| 3 | Add automated API tests | `feature/api-tests` | testing |
| 4 | Dockerize the application and add Docker Compose | `feature/docker` | docker |
| 5 | Configure GitHub Actions CI pipeline | `ci/github-actions` | ci-cd |
| 6 | Add structured logging and Prometheus metrics | `feature/observability` | observability |
| 7 | Configure Grafana dashboard and distributed tracing | `feature/grafana-tracing` | observability |
| 8 | Implement SAST security scanning | `security/sast` | security |
| 9 | Deploy the application to Kubernetes | `feature/kubernetes` | kubernetes |
| 10 | Implement DAST security scanning | `security/dast` | security |
| 11 | Configure Docker Hub publishing and continuous deployment | `ci/docker-publish` | ci-cd |
| 12 | Complete documentation and project deliverables | `docs/final-report` | documentation |

Issues are created with `scripts/create-issues.ps1` (requires an authenticated GitHub CLI).

## 2. Commit convention (Conventional Commits)

```
<type>(<scope>): <short description>

feat(api): add task CRUD endpoints
test(api): cover 404 and validation errors
ci: add ruff and pytest jobs
docs(readme): add Kubernetes section
```

Types used: `feat`, `fix`, `test`, `ci`, `build`, `docs`, `chore`, `refactor`.

## 3. Per-task cycle

```bash
git switch main && git pull
git switch -c feature/task-api
# ... edit, test ...
git add .
git commit -m "feat(api): add task CRUD endpoints"
git push -u origin feature/task-api
gh pr create --base main --title "feat: implement Task CRUD REST API" --body "Closes #2"
```

`Closes #2` in the PR body links the PR to the issue and closes it automatically on merge.
Merge only after CI is green (and after review when a reviewer is assigned).

## 4. Initial GitHub setup (one time)

```powershell
winget install --id GitHub.cli -e      # then open a NEW terminal
gh auth login                          # GitHub.com > HTTPS > login with browser
gh repo create taskflow-api --public --source . --remote origin --push
.\scripts\create-issues.ps1
```

Repository secrets for Docker Hub publishing (Settings → Secrets and variables → Actions):

```powershell
gh secret set DOCKERHUB_USERNAME     # type your Docker Hub username
gh secret set DOCKERHUB_TOKEN        # paste a Docker Hub access token (Read & Write)
```

Recommended: protect `main` (Settings → Branches → Add rule: require PR + require status checks).

## 5. Peer review guide (optional — declared not required by the instructor)

The PDF grades **the feedback you give** to a classmate. Never fake a review: it must come
from a real classmate's GitHub account, and yours must be written on their real repository.

### Invite a classmate to review your project

```powershell
gh api -X PUT repos/<your-user>/taskflow-api/collaborators/<classmate-user> -f permission=push
```
(or Settings → Collaborators → Add people). The classmate must accept the invitation e-mail.

### Request a review on one of your PRs

```powershell
gh pr edit <pr-number> --add-reviewer <classmate-user>
```
(or the "Reviewers" gear on the PR page). Keep the PR open until the review is done.

### Review a classmate's project

1. Open their PR → **Files changed**.
2. Click `+` next to a line to add an inline comment.
3. Finish with **Review changes** → *Comment*, *Approve* or *Request changes*.

What to look at: does it run? are HTTP codes correct? are inputs validated? are tests meaningful?
is the Dockerfile non-root and slim? are secrets kept out of the repo? does CI really fail on errors?

### Writing constructive comments

Be specific, explain *why*, propose a solution, stay respectful. Examples:

- "Nice use of a multi-stage build. Small suggestion: add `USER app` so the container does not run
  as root — it limits the impact of a compromised process."
- "`POST /tasks` returns 200; REST convention is `201 Created` for resource creation. Would you
  consider `status_code=201` on the route?"
- "The test `test_delete` depends on the task created in `test_create`. Resetting the store in a
  fixture would make tests independent and order-safe."

Avoid: "LGTM" alone, "this is wrong" without explanation, comments on personal style only.

### Responding to comments received

- Reply to each comment: agree and push a fix commit (`fix: return 201 on create (review)`), or
  explain politely why you keep the current approach.
- Click **Resolve conversation** once addressed, then re-request review.

### Keeping evidence

- Screenshot the PR "Conversation" tab showing the reviewer's comments and your replies.
- Screenshot the review **you** wrote on the classmate's PR.
- Save the PR URLs in `docs/evidence/README.md`.
