"""HTTP API сервісу нотаток."""

from __future__ import annotations

import logging
import socket

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.config import Settings
from app.repository import (
    InMemoryRepository,
    Note,
    NoteRepository,
    PostgresRepository,
)


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(default="", max_length=10_000)


def build_repository(settings: Settings) -> NoteRepository:
    if settings.storage == "memory":
        return InMemoryRepository()
    return PostgresRepository(settings.dsn)


def create_app(repo: NoteRepository | None = None, settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    repo = repo or build_repository(settings)
    logging.basicConfig(level=settings.log_level.upper())

    app = FastAPI(title="Notes API", version=settings.app_version)

    @app.get("/health")
    def health() -> dict:
        """Liveness: процес живий."""
        return {"status": "broken"}

    @app.get("/ready")
    def ready(response: Response) -> dict:
        """Readiness: є з'єднання зі сховищем."""
        if repo.ping():
            return {"status": "ready"}
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "storage unavailable"}

    @app.get("/info")
    def info() -> dict:
        return {
            "service": "notes-api",
            "version": settings.app_version,
            "env": settings.app_env,
            "hostname": socket.gethostname(),
            "db_host": settings.db_host,
            "db_user": settings.db_user,
            "db_password_set": bool(settings.db_password),
        }

    @app.get("/notes", response_model=list[Note])
    def list_notes() -> list[Note]:
        return repo.list()

    @app.post("/notes", response_model=Note, status_code=status.HTTP_201_CREATED)
    def create_note(payload: NoteIn) -> Note:
        return repo.create(payload.title.strip(), payload.body)

    @app.get("/notes/{note_id}", response_model=Note)
    def get_note(note_id: int) -> Note:
        note = repo.get(note_id)
        if note is None:
            raise HTTPException(status_code=404, detail="note not found")
        return note

    @app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_note(note_id: int) -> Response:
        if not repo.delete(note_id):
            raise HTTPException(status_code=404, detail="note not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


app = create_app()
