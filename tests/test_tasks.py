import pytest
from fastapi.testclient import TestClient

from task_api.main import app, store

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_store():
    """Tasks live in a module-level store shared by the whole app, so we
    reset it before every test. Without this, tests would leak state into
    each other depending on run order (e.g. test_list_tasks_returns_all
    would see tasks created by earlier tests)."""
    store.clear()
    yield
    store.clear()


# ---- create -----------------------------------------------------------


def test_create_task_defaults_to_todo_status():
    response = client.post("/tasks", json={"title": "Write tests"})
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Write tests"
    assert body["status"] == "todo"
    assert "id" in body
    assert "created_at" in body


def test_create_task_with_explicit_status():
    response = client.post(
        "/tasks", json={"title": "Ship it", "status": "in_progress"}
    )
    assert response.status_code == 201
    assert response.json()["status"] == "in_progress"


def test_create_task_rejects_empty_title():
    response = client.post("/tasks", json={"title": ""})
    assert response.status_code == 422


def test_create_task_rejects_missing_title():
    response = client.post("/tasks", json={})
    assert response.status_code == 422


def test_create_task_rejects_invalid_status():
    response = client.post("/tasks", json={"title": "X", "status": "bogus"})
    assert response.status_code == 422


def test_validation_error_shape_matches_hand_raised_errors():
    """The error code must be reachable the same way regardless of which
    handler produced it: response.json()["detail"]["error"]. This is what
    would have caught the shape mismatch between this handler and the
    hand-raised HTTPExceptions in update_task — the other 422 tests only
    checked status_code, not body shape, so they missed it."""
    response = client.post("/tasks", json={"title": ""})
    assert response.status_code == 422
    body = response.json()
    assert body["detail"]["error"] == "validation_error"
    assert isinstance(body["detail"]["errors"], list)


# ---- list / filter ------------------------------------------------------


def test_list_tasks_returns_all_created_tasks():
    client.post("/tasks", json={"title": "A"})
    client.post("/tasks", json={"title": "B"})
    response = client.get("/tasks")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_list_tasks_filters_by_status():
    client.post("/tasks", json={"title": "Todo task"})
    done = client.post("/tasks", json={"title": "Done task", "status": "done"})

    response = client.get("/tasks", params={"status": "done"})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["id"] == done.json()["id"]


def test_list_tasks_rejects_invalid_status_filter():
    response = client.get("/tasks", params={"status": "not_a_status"})
    assert response.status_code == 422


# ---- update ---------------------------------------------------------------


def test_update_task_title():
    created = client.post("/tasks", json={"title": "Original"})
    task_id = created.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={"title": "Updated"})

    assert response.status_code == 200
    assert response.json()["title"] == "Updated"


def test_update_task_status():
    created = client.post("/tasks", json={"title": "Task"})
    task_id = created.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={"status": "done"})

    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_update_task_leaves_other_field_untouched():
    created = client.post("/tasks", json={"title": "Task"})
    task_id = created.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={"status": "done"})

    assert response.json()["title"] == "Task"


def test_update_nonexistent_task_returns_404_with_clear_message():
    fake_id = "00000000-0000-0000-0000-000000000000"

    response = client.patch(f"/tasks/{fake_id}", json={"status": "done"})

    assert response.status_code == 404
    body = response.json()
    assert body["detail"]["error"] == "task_not_found"
    assert fake_id in body["detail"]["message"]


def test_update_task_with_malformed_id_returns_422():
    response = client.patch("/tasks/not-a-uuid", json={"status": "done"})
    assert response.status_code == 422


def test_update_task_with_no_fields_returns_400():
    created = client.post("/tasks", json={"title": "Task"})
    task_id = created.json()["id"]

    response = client.patch(f"/tasks/{task_id}", json={})

    assert response.status_code == 400


def test_update_task_with_null_title_is_treated_as_no_change():
    """Explicit null for a required field should be a no-op, not a crash
    or a stored null title. Sending status alongside it keeps this a valid
    (non-empty) update."""
    created = client.post("/tasks", json={"title": "Keep me"})
    task_id = created.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}", json={"title": None, "status": "done"}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Keep me"
    assert response.json()["status"] == "done"
