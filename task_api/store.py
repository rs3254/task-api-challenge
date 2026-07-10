from typing import Dict, List, Optional
from uuid import UUID

from .models import Task, TaskCreate, TaskStatus, TaskUpdate


class TaskStore:
    """A tiny in-memory store. FastAPI runs sync handlers like ours in a
    threadpool, so requests can genuinely run on different threads at
    once — this isn't single-event-loop-safe. Single dict ops are fine
    under the GIL, but update()'s read-then-write isn't atomic: two
    concurrent PATCHes on the same task could race. Left unfixed at this
    scope (see NOTES.md); a real service would make updates atomic via a
    DB transaction or per-key lock.
    """

    def __init__(self) -> None:
        self._tasks: Dict[UUID, Task] = {}

    def create(self, data: TaskCreate) -> Task:
        task = Task.new(title=data.title, status=data.status)
        self._tasks[task.id] = task
        return task

    def list(self, status: Optional[TaskStatus] = None) -> List[Task]:
        tasks = list(self._tasks.values())
        if status is not None:
            tasks = [t for t in tasks if t.status == status]
        return sorted(tasks, key=lambda t: t.created_at)

    def get(self, task_id: UUID) -> Optional[Task]:
        return self._tasks.get(task_id)

    def clear(self) -> None:
        """Reset all tasks. Exists so callers (tests) don't need to reach
        into the store's internal representation directly."""
        self._tasks.clear()

    def update(self, task_id: UUID, data: TaskUpdate) -> Optional[Task]:
        existing = self.get(task_id)
        if existing is None:
            return None

        # exclude_none (not just exclude_unset) is deliberate: a client
        # explicitly sending {"title": null} should be a no-op, not an
        # attempt to null out a field the Task model requires to be a
        # non-empty string. Treat "omitted" and "explicitly null" the same.
        changes = data.model_dump(exclude_none=True)
        updated = existing.model_copy(update=changes)
        self._tasks[task_id] = updated
        return updated