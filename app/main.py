"""Task management REST API (FastAPI). In-memory storage: data is lost on restart."""

import logging
import os
import sys
import time
import uuid
from typing import Annotated

from fastapi import FastAPI, HTTPException, Request, Response, status
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel, Field, StringConstraints
from pythonjsonlogger.json import JsonFormatter

APP_NAME = os.getenv("APP_NAME", "taskflow-api")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
SECURITY_HEADERS = {"X-Content-Type-Options": "nosniff",  # OWASP ZAP alerts 10021 and 90004
                    "Cross-Origin-Resource-Policy": "same-origin"}

# JSON logs: one object per line with timestamp, level, message and the request fields.
_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(
    JsonFormatter("%(levelname)s %(message)s", rename_fields={"levelname": "level"}, timestamp=True)
)
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), handlers=[_handler])
logger = logging.getLogger(APP_NAME)

app = FastAPI(title="TaskFlow API", version=APP_VERSION, description=__doc__)

# Prometheus metrics on /metrics: request count, duration histograms, exact status codes.
instrumentator = Instrumentator(should_group_status_codes=False, excluded_handlers=["/metrics"])
instrumentator.instrument(app).expose(app, include_in_schema=False)

# Tracing: spans are always created (trace_id in logs); exported via OTLP only if configured.
provider = TracerProvider(resource=Resource.create({"service.name": APP_NAME}))
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
FastAPIInstrumentor.instrument_app(app, excluded_urls="health,metrics")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """One JSON log line per request. Body, query string and headers are never logged."""
    start = time.perf_counter()
    request_id = request.headers.get("X-Request-ID", "")[:64] or uuid.uuid4().hex
    fields = {"method": request.method, "path": request.url.path, "request_id": request_id}
    status_code, error = 500, None
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers.update({"X-Request-ID": request_id, **SECURITY_HEADERS})
        return response
    except Exception as exc:
        error = exc
        raise
    finally:
        fields["status_code"] = status_code
        fields["duration_ms"] = round((time.perf_counter() - start) * 1000, 2)
        if (span_context := trace.get_current_span().get_span_context()).is_valid:
            fields["trace_id"] = format(span_context.trace_id, "032x")  # log/trace correlation
        quiet = request.url.path == "/health" and status_code < 500  # probes logged at DEBUG
        level = logging.ERROR if status_code >= 500 else logging.DEBUG if quiet else logging.INFO
        logger.log(level, "request completed", exc_info=error, extra=fields)


# Whitespace is stripped first, so "" and "   " are both rejected (422).
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TaskIn(BaseModel):
    title: Title = Field(examples=["Prepare DevOps presentation"])
    description: str | None = Field(default=None, max_length=1000)
    completed: bool = False


class Task(TaskIn):
    id: int


# In-memory storage. Requires a single process / single replica to stay consistent.
tasks: dict[int, Task] = {}
next_id = 1


def reset_store() -> None:
    """Remove all tasks and restart ids at 1 (used by tests)."""
    global next_id
    tasks.clear()
    next_id = 1


def get_task_or_404(task_id: int) -> Task:
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return tasks[task_id]


@app.get("/", tags=["info"])
def root() -> dict:
    return {"name": APP_NAME, "version": APP_VERSION, "docs": "/docs", "metrics": "/metrics"}


@app.get("/health", tags=["info"])
def health() -> dict:
    return {"status": "ok"}


@app.get("/tasks", tags=["tasks"])
def list_tasks() -> list[Task]:
    return list(tasks.values())


@app.get("/tasks/{task_id}", tags=["tasks"])
def get_task(task_id: int) -> Task:
    return get_task_or_404(task_id)


@app.post("/tasks", status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: TaskIn) -> Task:
    global next_id
    task = Task(id=next_id, **payload.model_dump())
    tasks[task.id] = task
    next_id += 1
    return task


@app.put("/tasks/{task_id}", tags=["tasks"])
def update_task(task_id: int, payload: TaskIn) -> Task:
    get_task_or_404(task_id)
    tasks[task_id] = Task(id=task_id, **payload.model_dump())
    return tasks[task_id]


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
def delete_task(task_id: int) -> Response:
    get_task_or_404(task_id)
    del tasks[task_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)
