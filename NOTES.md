# Notes

## Design & trade-offs

- `TaskStore` wraps the dict so lookup/filter/update logic lives in one place; route handlers stay thin.
- UUIDs instead of incrementing ints — avoids id-guessing and matches how a DB-backed version would generate ids, so swapping the store later doesn't change the API contract.
- PATCH treats explicit `null` the same as an omitted field: `{"title": null, "status": "done"}` updates status only and leaves `title` unchanged. A request with no applicable changes — `{"title": null}` or `{}` — returns 400. This avoids a subtle issue where using `exclude_unset` instead of `exclude_none` could pass `{"title": None}` into `model_copy(update=...)`; that update path does not re-run field validation, so it could produce a `Task` with an invalid `null` title.
- Given more time: pagination/sort on `GET /tasks`; an `ETag` or version field on `PATCH` for optimistic concurrency (right now it's last-write-wins).
- Left out on purpose: locking around the store. Routes are sync `def`, so FastAPI runs them in a threadpool — `update()`'s read-then-write isn't atomic, so two concurrent PATCHes on the same task could race. Acceptable at this scope (in-memory toy, not under real load); a real service would make updates atomic via a DB transaction or per-key lock.

## Scaling work off the request path

If marking a task `done` had to fan out notifications, recompute aggregates, or call a slow third party, I'd take it out of the request: `PATCH` validates, writes the new status, enqueues a job (SQS/Redis Streams/Celery), and returns immediately. A worker pool drains the queue and does the slow work, so endpoint latency no longer depends on the third party.

Trade-offs:
- **Eventual consistency** — the client sees `done` before side effects finish. Usually fine, but the API is now promising the record, not the side effects.
- **At-least-once delivery** — queues retry on failure, so the worker must be idempotent. I'd key jobs on `task_id` + status transition and no-op on replays.
- **Durability** — the status write and the enqueue need to happen together (transactional outbox), or a crash between them leaves a task marked done with no job ever sent.

## Security & performance

- **Auth**: token-based (OAuth2/JWT or API keys), scoped per user/team — every task is currently globally visible.
- **Rate limiting**: per-client limits, especially on `POST`, to bound abuse and retry storms.
- **Input handling**: Pydantic covers shape/type validation; I'd add request body size limits on top.
- **Performance**: swap the dict for Postgres with an index on `status`; add connection pooling; cache the list endpoint once traffic is read-heavy.
- **Observability**: structured logs with request ids, plus latency/error-rate metrics, so regressions show up as alerts, not complaints.

## Production readiness

Priority order:
1. **Persistence** — in-memory loses everything on restart; the biggest gap between toy and service.
2. **Auth** — the API is currently wide open.
3. **Structured logging/error tracking** — so failures are visible, not silent.
4. **Rate limiting.**
5. **Pagination** — once task volume actually grows.

Persistence and auth are most important because they determine whether the service can safely hold real user data at all.