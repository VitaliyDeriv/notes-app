"""Сховища нотаток: PostgreSQL для роботи та in-memory для тестів."""

from __future__ import annotations

import threading
from datetime import UTC, datetime
from typing import Protocol

from pydantic import BaseModel


class Note(BaseModel):
    id: int
    title: str
    body: str
    created_at: datetime


class NoteRepository(Protocol):
    def ping(self) -> bool: ...
    def list(self) -> list[Note]: ...
    def get(self, note_id: int) -> Note | None: ...
    def create(self, title: str, body: str) -> Note: ...
    def delete(self, note_id: int) -> bool: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self._notes: dict[int, Note] = {}
        self._next_id = 1
        self._lock = threading.Lock()

    def ping(self) -> bool:
        return True

    def list(self) -> list[Note]:
        return sorted(self._notes.values(), key=lambda n: n.id, reverse=True)

    def get(self, note_id: int) -> Note | None:
        return self._notes.get(note_id)

    def create(self, title: str, body: str) -> Note:
        with self._lock:
            note = Note(
                id=self._next_id,
                title=title,
                body=body,
                created_at=datetime.now(UTC),
            )
            self._notes[note.id] = note
            self._next_id += 1
            return note

    def delete(self, note_id: int) -> bool:
        with self._lock:
            return self._notes.pop(note_id, None) is not None


class PostgresRepository:
    _SCHEMA = """
        CREATE TABLE IF NOT EXISTS notes (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            body TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._schema_ready = False

    def _connect(self):
        import psycopg  # імпорт тут, щоб тести не залежали від драйвера

        conn = psycopg.connect(self._dsn, autocommit=True)
        if not self._schema_ready:
            conn.execute(self._SCHEMA)
            self._schema_ready = True
        return conn

    @staticmethod
    def _row(row) -> Note:
        return Note(id=row[0], title=row[1], body=row[2], created_at=row[3])

    def ping(self) -> bool:
        try:
            with self._connect() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception:
            return False

    def list(self) -> list[Note]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, title, body, created_at FROM notes ORDER BY id DESC"
            ).fetchall()
        return [self._row(r) for r in rows]

    def get(self, note_id: int) -> Note | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, title, body, created_at FROM notes WHERE id = %s",
                (note_id,),
            ).fetchone()
        return self._row(row) if row else None

    def create(self, title: str, body: str) -> Note:
        with self._connect() as conn:
            row = conn.execute(
                "INSERT INTO notes (title, body) VALUES (%s, %s) "
                "RETURNING id, title, body, created_at",
                (title, body),
            ).fetchone()
        return self._row(row)

    def delete(self, note_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM notes WHERE id = %s", (note_id,))
        return cur.rowcount > 0
