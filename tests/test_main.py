"""API tests for TaskFlow. Each test starts with an empty in-memory store."""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.main import _handler, app, reset_store


@pytest.fixture
def client():
    reset_store()
    with TestClient(app) as c:
        yield c
    reset_store()


def create(client, **fields):
    response = client.post("/tasks", json={"title": "Write report", **fields})
    assert response.status_code == 201
    return response.json()


def test_root_returns_api_info(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "taskflow-api"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_task_with_defaults(client):
    task = create(client)
    assert task == {"id": 1, "title": "Write report", "description": None, "completed": False}


def test_ids_are_incremented(client):
    assert create(client)["id"] == 1
    assert create(client, title="Second")["id"] == 2


def test_list_tasks(client):
    assert client.get("/tasks").json() == []
    create(client)
    create(client, title="Deploy to Kind")
    titles = [t["title"] for t in client.get("/tasks").json()]
    assert titles == ["Write report", "Deploy to Kind"]


def test_get_task_by_id(client):
    created = create(client, description="1-2 pages")
    response = client.get(f"/tasks/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_update_task(client):
    created = create(client)
    response = client.put(f"/tasks/{created['id']}", json={"title": "Done", "completed": True})
    assert response.status_code == 200
    assert response.json() == {"id": 1, "title": "Done", "description": None, "completed": True}
    assert client.get("/tasks/1").json()["completed"] is True


def test_delete_task(client):
    created = create(client)
    response = client.delete(f"/tasks/{created['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/tasks/{created['id']}").status_code == 404


@pytest.mark.parametrize(
    ("method", "body"),
    [("get", None), ("put", {"title": "x"}), ("delete", None)],
)
def test_unknown_task_returns_404(client, method, body):
    kwargs = {"json": body} if body else {}
    response = getattr(client, method)("/tasks/999", **kwargs)
    assert response.status_code == 404
    assert response.json() == {"detail": "Task 999 not found"}


@pytest.mark.parametrize("title", ["", "   "])
def test_empty_title_is_rejected(client, title):
    response = client.post("/tasks", json={"title": title})
    assert response.status_code == 422
    assert client.get("/tasks").json() == []


@pytest.mark.parametrize(
    "body",
    [{}, {"description": "missing title"}, {"title": "x", "completed": "maybe"}, {"title": 123}],
)
def test_invalid_payload_is_rejected(client, body):
    response = client.post("/tasks", json=body)
    assert response.status_code == 422
    assert "detail" in response.json()


def test_non_integer_id_is_rejected(client):
    assert client.get("/tasks/abc").status_code == 422


def test_title_is_trimmed(client):
    assert create(client, title="  Trim me  ")["title"] == "Trim me"


def test_metrics_endpoint_exposes_prometheus_metrics(client):
    create(client)
    client.get("/tasks/999")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert 'http_requests_total{handler="/tasks",method="POST",status="201"}' in body
    assert 'http_requests_total{handler="/tasks/{task_id}",method="GET",status="404"}' in body
    assert "http_request_duration_seconds_bucket" in body
    assert 'handler="/metrics"' not in body


@pytest.mark.parametrize("path", ["/", "/tasks", "/tasks/999", "/openapi.json"])
def test_security_headers(client, path):
    headers = client.get(path).headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cross-Origin-Resource-Policy"] == "same-origin"


def test_request_id_is_returned_and_propagated(client):
    assert len(client.get("/health").headers["X-Request-ID"]) == 32
    assert client.get("/health", headers={"X-Request-ID": "abc"}).headers["X-Request-ID"] == "abc"


def logged_entry(caplog, request_id):
    """Find the log record of a request and render it with the application's JSON formatter."""
    record = next(r for r in caplog.records if getattr(r, "request_id", None) == request_id)
    return json.loads(_handler.formatter.format(record))


def test_requests_are_logged_as_json(client, caplog):
    with caplog.at_level(logging.INFO):
        client.get("/tasks/42", headers={"X-Request-ID": "req-1"})
    log = logged_entry(caplog, "req-1")
    assert log["message"] == "request completed"
    assert log["level"] == "INFO"
    assert log["method"] == "GET"
    assert log["path"] == "/tasks/42"
    assert log["status_code"] == 404
    assert isinstance(log["duration_ms"], float)
    assert "timestamp" in log


def test_logs_contain_trace_id_for_correlation(client, caplog):
    with caplog.at_level(logging.INFO):
        client.get("/tasks", headers={"X-Request-ID": "traced"})
    trace_id = logged_entry(caplog, "traced")["trace_id"]
    assert len(trace_id) == 32
    assert int(trace_id, 16) != 0


def test_health_probes_are_logged_at_debug(client, caplog):
    with caplog.at_level(logging.DEBUG):
        client.get("/health", headers={"X-Request-ID": "probe"})
    assert logged_entry(caplog, "probe")["level"] == "DEBUG"


def test_unhandled_error_returns_500_and_is_logged(caplog):
    def boom():
        raise RuntimeError("simulated failure")

    app.add_api_route("/test-boom", boom, include_in_schema=False)
    with caplog.at_level(logging.INFO), TestClient(app, raise_server_exceptions=False) as c:
        response = c.get("/test-boom", headers={"X-Request-ID": "req-500"})
    assert response.status_code == 500
    log = logged_entry(caplog, "req-500")
    assert log["level"] == "ERROR"
    assert log["status_code"] == 500
    assert "simulated failure" in log["exc_info"]
