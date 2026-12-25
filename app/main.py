"""TaskFlow API - a minimal task management REST API built with FastAPI."""

import os
from typing import Annotated

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field, StringConstraints

APP_NAME = os.getenv("APP_NAME", "taskflow-api")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")

app = FastAPI(
    title="TaskFlow API",
    version=APP_VERSION,
    description="Simple task management REST API. Storage is in memory: "
    "all tasks are lost when the application restarts.",
)

# Whitespace is stripped first, so "" and "   " are both rejected (422).
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TaskIn(BaseModel):
    """Payload accepted by POST and PUT."""

    title: Title = Field(examples=["Prepare DevOps presentation"])
    description: str | None = Field(default=None, max_length=1000)
    completed: bool = False


class Task(TaskIn):
    """Task as returned by the API."""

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
    return {
        "name": APP_NAME,
        "version": APP_VERSION,
        "docs": "/docs",
        "health": "/health",
        "metrics": "/metrics",
    }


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
