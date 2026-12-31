# Kubernetes deployment (Kind)

| File | Object | Key points |
|------|--------|-----------|
| `configmap.yaml` | ConfigMap | `APP_NAME`, `APP_VERSION`, `LOG_LEVEL`, `OTEL_EXPORTER_OTLP_ENDPOINT` (empty → no trace export) |
| `deployment.yaml` | Deployment | 1 replica, readiness + liveness probes on `/health`, CPU/memory requests & limits, non-root UID 10001, read-only root FS, all capabilities dropped |
| `service.yaml` | Service (ClusterIP) | port 8000 → container port `http`; reached locally with `kubectl port-forward` |

All objects share the label `app.kubernetes.io/name: taskflow-api`, used by the Deployment
selector and by the Service selector.

**Why one replica?** Tasks are stored in process memory. Two pods would each hold different
data and the Service would load-balance between them. A rollout also starts a fresh pod,
so tasks are reset on every deployment (documented limitation).

The app does **not** need the observability stack in Kubernetes: `/metrics` and JSON logs
always work; trace ids are generated and logged, but spans are only exported when
`OTEL_EXPORTER_OTLP_ENDPOINT` is set.

## Commands

The commands are identical in PowerShell and Linux unless stated otherwise.
Run them from the repository root.

### 1. Create the cluster

```bash
kind create cluster --name taskflow
kubectl cluster-info --context kind-taskflow
kubectl get nodes
```

### 2. Build and load the local image

Kind nodes cannot see images of your local Docker engine: the image must be loaded into the node.

```bash
docker build -t taskflow-api:local .
kind load docker-image taskflow-api:local --name taskflow
```

### 3. Deploy

```bash
kubectl apply -f k8s/
kubectl rollout status deployment/taskflow-api --timeout=120s
```

### 4. Check pods, services, logs

```bash
kubectl get pods -l app.kubernetes.io/name=taskflow-api -o wide
kubectl get svc taskflow-api
kubectl describe deployment taskflow-api
kubectl logs deploy/taskflow-api --tail=20      # add -f to follow
```

### 5. Access the API

```bash
kubectl port-forward svc/taskflow-api 8080:8000
```

Port 8080 is used locally because Docker Compose may already use 8000. In a second terminal:

```bash
# Linux / Git Bash
curl http://localhost:8080/health
curl -X POST http://localhost:8080/tasks -H "Content-Type: application/json" -d '{"title":"From Kubernetes"}'
```

```powershell
# PowerShell
Invoke-RestMethod http://localhost:8080/health
Invoke-RestMethod -Method Post http://localhost:8080/tasks -ContentType "application/json" -Body '{"title":"From Kubernetes"}'
```

Swagger UI: http://localhost:8080/docs

### 6. Update the image (rolling update)

```bash
docker build -t taskflow-api:v2 .
kind load docker-image taskflow-api:v2 --name taskflow
kubectl set image deployment/taskflow-api taskflow-api=taskflow-api:v2
kubectl rollout status deployment/taskflow-api
kubectl rollout history deployment/taskflow-api
kubectl rollout undo deployment/taskflow-api       # back to the previous version
```

### 7. Deploy the image published on Docker Hub

The CI pipeline publishes the tested image as `wiemta/taskflow-api:latest` and
`wiemta/taskflow-api:<commit-sha>` (Docker Hub: https://hub.docker.com/r/wiemta/taskflow-api):

```bash
kubectl set image deployment/taskflow-api taskflow-api=wiemta/taskflow-api:<commit-sha>
kubectl rollout status deployment/taskflow-api
```

If the node cannot pull from the internet, pull on the host and load it:

```bash
docker pull wiemta/taskflow-api:<commit-sha>
kind load docker-image wiemta/taskflow-api:<commit-sha> --name taskflow
```

Prefer the commit SHA tag over `latest`: it identifies exactly which tested build is running.

### 8. Delete

```bash
kubectl delete -f k8s/          # remove the app only
kind delete cluster --name taskflow
```

## CI Kind cluster vs local Kind cluster

| | GitHub Actions Kind cluster | Your local Kind cluster |
|---|---|---|
| Where | inside the ephemeral GitHub-hosted runner VM | Docker Desktop on your PC |
| Lifetime | created and destroyed in every pipeline run | until `kind delete cluster` |
| Purpose | prove the image deploys, becomes Ready and answers (smoke tests + DAST) | demo and manual testing |
| Access | only from the runner | `kubectl port-forward` from your PC |

A GitHub-hosted runner **cannot** reach the cluster on your PC (it is not exposed to the
internet and should not be). "Continuous deployment" to the local cluster is therefore done by
pulling the published, tested image (section 7).

## Troubleshooting

| Symptom | Cause / fix |
|---------|-------------|
| `ErrImagePull` / `ImagePullBackOff` with `taskflow-api:local` | image not loaded: run `kind load docker-image ...` again |
| Pod `Running` but `0/1 READY` | readiness probe failing: `kubectl describe pod ...`, `kubectl logs ...` |
| `x509: certificate signed by unknown authority` from kubectl on Windows | an antivirus with HTTPS scanning (e.g. Avast Web Shield) intercepts the connection to the local API server. Add an exception for `127.0.0.1` / `kubectl.exe` in the antivirus HTTPS scanning settings. Local-only workaround: `kubectl --insecure-skip-tls-verify ...` (never against a remote cluster). |
| `port-forward` fails: address already in use / access forbidden | port 8080 is taken on this machine: choose another local port, e.g. `kubectl port-forward svc/taskflow-api 18080:8000` |
