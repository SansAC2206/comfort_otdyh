"""Настройка подключения к базе данных и сессий SQLAlchemy 2.0."""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# URL базы данных берётся из переменной окружения DATABASE_URL,
# по умолчанию используется локальный файл SQLite.
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./comfort_otdyh.db")

# Для SQLite нужен check_same_thread=False, чтобы сессия могла
# использоваться в разных потоках (FastAPI выполняет sync-зависимости в пуле потоков).
connect_args: dict = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    """Базовый декларативный класс для всех ORM-моделей."""


def get_db() -> Generator[Session, None, None]:
    """Зависимость FastAPI: выдаёт сессию БД и гарантированно закрывает её."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Создаёт все таблицы в базе данных (если они ещё не созданы)."""
    # Импорт моделей нужен, чтобы они были зарегистрированы в metadata.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
