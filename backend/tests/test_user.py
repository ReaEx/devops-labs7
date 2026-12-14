import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from user_backend.__main__ import app
from user_backend.db import session as db_session
from user_backend.models.base import Base
from user_backend.models.user import User  # noqa: F401  — регистрирует таблицу в Base.metadata

# Тесты не ходят в реальный Postgres: приложение открывает БД через Database(),
# поэтому подменяем его на тестовую версию, которая всегда открывает SQLite-файл.
# Именно файл (а не sqlite://): in-memory БД не разделяется между соединениями.
TEST_DB_URL = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "test.db")

USERS_URL = "/api/v1/users"


class TestDatabase(db_session.Database):
    def __init__(self, url: str | None = None):
        super().__init__(url or TEST_DB_URL)


@pytest.fixture(scope="session")
def _test_engine():
    Base.metadata.create_all(db_session.Database(TEST_DB_URL)._engine)


@pytest.fixture(autouse=True)
def _patch_database(_test_engine, monkeypatch):
    router_module = sys.modules["user_backend.routers.user"]
    monkeypatch.setattr(router_module, "Database", TestDatabase)


@pytest.fixture()
def client(_patch_database):
    Base.metadata.drop_all(db_session.Database(TEST_DB_URL)._engine)
    Base.metadata.create_all(db_session.Database(TEST_DB_URL)._engine)
    return TestClient(app)


@pytest.fixture()
def existing_user(client):
    response = client.post(
        USERS_URL + "/",
        json={"name": "Ivan Ivanov", "age": 30, "male": True},
    )
    assert response.status_code == 201
    return {"id": response.json(), "name": "Ivan Ivanov", "age": 30, "male": True}


def test_get_existed_user(client, existing_user):
    response = client.get(f"{USERS_URL}/{existing_user['id']}")
    assert response.status_code == 200
    assert response.json() == existing_user


def test_get_unexisted_user(client):
    response = client.get(f"{USERS_URL}/999999")
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_get_users_list(client, existing_user):
    client.post(USERS_URL + "/", json={"name": "Petr Petrov", "age": 25, "male": True})

    response = client.get(f"{USERS_URL}/{existing_user['id']}")
    assert response.status_code == 200
    assert response.json()["name"] == "Ivan Ivanov"


def test_create_user(client):
    response = client.post(
        USERS_URL + "/",
        json={"name": "New User", "age": 20, "male": False},
    )
    assert response.status_code == 201

    user_id = response.json()
    get_response = client.get(f"{USERS_URL}/{user_id}")
    assert get_response.status_code == 200
    assert get_response.json() == {
        "id": user_id,
        "name": "New User",
        "age": 20,
        "male": False,
    }


def test_create_user_with_invalid_data(client):
    response = client.post(USERS_URL + "/", json={"name": "No Age"})
    assert response.status_code == 422


def test_update_user_name(client, existing_user):
    response = client.put(
        f"{USERS_URL}/{existing_user['id']}",
        json={"name": "Ivan Ivanovich"},
    )
    assert response.status_code == 204

    get_response = client.get(f"{USERS_URL}/{existing_user['id']}")
    assert get_response.json()["name"] == "Ivan Ivanovich"
    assert get_response.json()["age"] == existing_user["age"]


def test_update_unexisted_user(client):
    response = client.put(f"{USERS_URL}/999999", json={"name": "Nobody"})
    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


def test_delete_user(client, existing_user):
    response = client.delete(USERS_URL, params={"user_id": existing_user["id"]})
    assert response.status_code == 204

    get_response = client.get(f"{USERS_URL}/{existing_user['id']}")
    assert get_response.status_code == 404


def test_delete_unexisted_user(client):
    response = client.delete(USERS_URL, params={"user_id": 999999})
    assert response.status_code == 404
