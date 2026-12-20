"""Точка входа FastAPI-приложения «КомфортОтдых».

Приложение предоставляет REST API для управления странами, клиентами,
турами и бронированиями. Документация Swagger доступна по /docs.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db, init_db
from app.models import Booking, Client, Country, Tour
from app.routers import bookings, clients, countries, tours

DESCRIPTION = """
Учебный REST API туристической компании «КомфортОтдых».

Возможности:
* **Страны** — CRUD, поиск по названию/ISO-коду, список туров страны.
* **Клиенты** — CRUD, поиск по ФИО/email, список бронирований клиента.
* **Туры** — CRUD, фильтры по стране и цене, поиск, сортировка.
* **Бронирования** — CRUD, фильтры по клиенту/туру/статусу.
* **Статистика** — агрегаты по базе данных (`/api/stats`).

Стек: FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite.
""".strip()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """При старте приложения создаём таблицы в БД (если их ещё нет)."""
    init_db()
    yield


app = FastAPI(
    title="КомфортОтдых API",
    version="1.0.0",
    description=DESCRIPTION,
    lifespan=lifespan,
)

# CORS: в учебных целях разрешаем запросы с любых источников.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры предметной области.
app.include_router(countries.router)
app.include_router(clients.router)
app.include_router(tours.router)
app.include_router(bookings.router)


@app.get("/", tags=["Служебные"], summary="Информация о приложении")
def read_root() -> dict:
    """Корневой эндпоинт с краткой информацией о сервисе."""
    return {
        "name": app.title,
        "version": app.version,
        "docs": "/docs",
    }


@app.get("/health", tags=["Служебные"], summary="Проверка работоспособности")
def health() -> dict:
    """Простой health-check."""
    return {"status": "ok"}


@app.get("/api/stats", tags=["Служебные"], summary="Статистика по базе данных")
def stats(db: Session = Depends(get_db)) -> dict:
    """Сводные счётчики и средняя цена тура."""
    countries_count = db.execute(select(func.count()).select_from(Country)).scalar_one()
    clients_count = db.execute(select(func.count()).select_from(Client)).scalar_one()
    tours_count = db.execute(select(func.count()).select_from(Tour)).scalar_one()
    bookings_count = db.execute(select(func.count()).select_from(Booking)).scalar_one()
    avg_price = db.execute(select(func.avg(Tour.price))).scalar_one()

    return {
        "countries": int(countries_count or 0),
        "clients": int(clients_count or 0),
        "tours": int(tours_count or 0),
        "bookings": int(bookings_count or 0),
        "avg_tour_price": float(avg_price) if avg_price is not None else 0.0,
    }


if __name__ == "__main__":  # pragma: no cover - ручной запуск
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
