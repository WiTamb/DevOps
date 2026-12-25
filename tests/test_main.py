"""API tests for TaskFlow. Each test starts with an empty in-memory store."""

import pytest
from fastapi.testclient import TestClient

from app.main import app, reset_store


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
