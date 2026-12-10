"""Конфігурація сервісу зі змінних оточення."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "dev"))
    app_version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "dev"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "info"))
    storage: str = field(default_factory=lambda: os.getenv("STORAGE", "postgres"))
    db_host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    db_port: int = field(default_factory=lambda: int(os.getenv("DB_PORT", "5432")))
    db_name: str = field(default_factory=lambda: os.getenv("DB_NAME", "notes"))
    db_user: str = field(default_factory=lambda: os.getenv("DB_USER", "notes"))
    db_password: str = field(default_factory=lambda: os.getenv("DB_PASSWORD", ""))

    @property
    def dsn(self) -> str:
        return (
            f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
            f"user={self.db_user} password={self.db_password} connect_timeout=3"
        )
