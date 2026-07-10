from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    status: TaskStatus = TaskStatus.todo


class TaskUpdate(BaseModel):
    """Partial update. Any field left out (or sent as null) is left unchanged."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    status: Optional[TaskStatus] = None


class Task(BaseModel):
    id: UUID
    title: str
    status: TaskStatus
    created_at: datetime

    @staticmethod
    def new(title: str, status: TaskStatus) -> "Task":
        
        return Task(
            id=uuid4(),
            title=title,
            status=status,
            created_at=datetime.now(timezone.utc),
        )
