import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.repository import InMemoryRepository


class DownRepository(InMemoryRepository):
    def ping(self) -> bool:
        return False


@pytest.fixture
def client() -> TestClient:
    settings = Settings(storage="memory", app_version="test", db_password="x")
    return TestClient(create_app(InMemoryRepository(), settings))


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_ready_ok(client):
    assert client.get("/ready").status_code == 200


def test_ready_fails_when_storage_down():
    c = TestClient(create_app(DownRepository(), Settings(storage="memory")))
    assert c.get("/ready").status_code == 503


def test_info_does_not_leak_password(client):
    body = client.get("/info").json()
    assert body["version"] == "test"
    assert body["db_password_set"] is True
    assert "x" not in str(body.get("db_password", ""))


def test_create_and_list(client):
    r = client.post("/notes", json={"title": "  Купити хліб ", "body": "білий"})
    assert r.status_code == 201
    assert r.json()["title"] == "Купити хліб"
    notes = client.get("/notes").json()
    assert len(notes) == 1 and notes[0]["body"] == "білий"


def test_newest_first(client):
    client.post("/notes", json={"title": "a"})
    client.post("/notes", json={"title": "b"})
    assert [n["title"] for n in client.get("/notes").json()] == ["b", "a"]


def test_get_and_delete(client):
    note_id = client.post("/notes", json={"title": "t"}).json()["id"]
    assert client.get(f"/notes/{note_id}").status_code == 200
    assert client.delete(f"/notes/{note_id}").status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404
    assert client.delete(f"/notes/{note_id}").status_code == 404


def test_validation(client):
    assert client.post("/notes", json={"title": ""}).status_code == 422
    assert client.post("/notes", json={}).status_code == 422
