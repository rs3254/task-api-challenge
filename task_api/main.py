from typing import List, Optional
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .models import Task, TaskCreate, TaskStatus, TaskUpdate
from .store import TaskStore

app = FastAPI(title="Task Management API")
store = TaskStore()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Match the {"detail": {"error": ..., ...}} envelope FastAPI's default
    handler already gives our hand-raised HTTPExceptions below, so a client
    reads the error code the same way regardless of which one fired:
    response.json()["detail"]["error"]."""
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "error": "validation_error",
                "errors": jsonable_encoder(exc.errors()),
            }
        },
    )


@app.post("/tasks", response_model=Task, status_code=201)
def create_task(payload: TaskCreate) -> Task:
    return store.create(payload)


@app.get("/tasks", response_model=List[Task])
def list_tasks(status: Optional[TaskStatus] = Query(default=None)) -> List[Task]:
    return store.list(status=status)


@app.patch("/tasks/{task_id}", response_model=Task)
def update_task(task_id: UUID, payload: TaskUpdate) -> Task:
    if payload.title is None and payload.status is None:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "empty_update",
                "message": "Provide at least one of 'title' or 'status' to update.",
            },
        )

    updated = store.update(task_id, payload)
    if updated is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "task_not_found",
                "message": f"No task found with id '{task_id}'.",
            },
        )
    return updated
