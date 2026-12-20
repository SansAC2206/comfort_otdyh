"""Роутер CRUD для туров с фильтрацией, поиском и сортировкой."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Country, Tour
from app.schemas import TourCreate, TourOut, TourUpdate

router = APIRouter(prefix="/api/tours", tags=["Туры"])

# Разрешённые варианты сортировки: "price", "-price", "duration_days", "-duration_days".
SORT_OPTIONS = {
    "price": Tour.price.asc(),
    "-price": Tour.price.desc(),
    "duration_days": Tour.duration_days.asc(),
    "-duration_days": Tour.duration_days.desc(),
}


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def get_tour_or_404(tour_id: int, db: Session) -> Tour:
    """Возвращает тур по id (со загруженной страной) или выбрасывает 404."""
    stmt = select(Tour).where(Tour.id == tour_id).options(joinedload(Tour.country))
    tour = db.execute(stmt).scalars().first()
    if tour is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Тур с id={tour_id} не найден",
        )
    return tour


def _ensure_country_exists(country_id: int, db: Session) -> Country:
    """Проверяет существование страны тура, иначе 404."""
    country = db.get(Country, country_id)
    if country is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Страна с id={country_id} не найдена",
        )
    return country


def _commit_or_409(db: Session) -> None:
    """Фиксирует транзакцию; при нарушении ограничений откатывает и даёт 409."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Не удалось сохранить тур: конфликт данных",
        ) from exc


# ---------------------------------------------------------------------------
# Эндпоинты
# ---------------------------------------------------------------------------
@router.get("/", response_model=list[TourOut], summary="Список туров с фильтрами")
def list_tours(
    country_id: int | None = Query(default=None, description="Фильтр по стране"),
    min_price: float | None = Query(default=None, ge=0, description="Минимальная цена"),
    max_price: float | None = Query(default=None, ge=0, description="Максимальная цена"),
    search: str | None = Query(default=None, description="Поиск по названию или отелю"),
    sort: str | None = Query(
        default=None,
        description='Сортировка: "price", "-price", "duration_days", "-duration_days"',
    ),
    db: Session = Depends(get_db),
) -> list[Tour]:
    stmt = select(Tour).options(joinedload(Tour.country))

    if country_id is not None:
        stmt = stmt.where(Tour.country_id == country_id)
    if min_price is not None:
        stmt = stmt.where(Tour.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Tour.price <= max_price)
    # ilike -> LIKE с lower(); в SQLite регистронезависимость работает только для ASCII,
    # в PostgreSQL/MySQL поиск регистронезависим для любых алфавитов.
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Tour.title.ilike(pattern), Tour.hotel.ilike(pattern)))

    order = SORT_OPTIONS.get(sort or "", Tour.id.asc())
    stmt = stmt.order_by(order, Tour.id)
    return list(db.execute(stmt).scalars().all())


@router.post("/", response_model=TourOut, status_code=status.HTTP_201_CREATED, summary="Создать тур")
def create_tour(payload: TourCreate, db: Session = Depends(get_db)) -> Tour:
    _ensure_country_exists(payload.country_id, db)
    tour = Tour(**payload.model_dump())
    db.add(tour)
    _commit_or_409(db)
    db.refresh(tour)
    # Подгружаем страну, чтобы country_name попал в ответ.
    db.refresh(tour, attribute_names=["country"])
    return tour


@router.get("/{tour_id}", response_model=TourOut, summary="Тур по id")
def get_tour(tour_id: int, db: Session = Depends(get_db)) -> Tour:
    return get_tour_or_404(tour_id, db)


@router.put("/{tour_id}", response_model=TourOut, summary="Полное обновление тура")
def update_tour(tour_id: int, payload: TourUpdate, db: Session = Depends(get_db)) -> Tour:
    tour = get_tour_or_404(tour_id, db)
    data = payload.model_dump(exclude_unset=True)
    if data.get("country_id") is not None:
        _ensure_country_exists(data["country_id"], db)
    for field, value in data.items():
        setattr(tour, field, value)
    _commit_or_409(db)
    db.refresh(tour)
    db.refresh(tour, attribute_names=["country"])
    return tour


@router.patch("/{tour_id}", response_model=TourOut, summary="Частичное обновление тура")
def patch_tour(tour_id: int, payload: TourUpdate, db: Session = Depends(get_db)) -> Tour:
    tour = get_tour_or_404(tour_id, db)
    data = payload.model_dump(exclude_unset=True)
    if data.get("country_id") is not None:
        _ensure_country_exists(data["country_id"], db)
    for field, value in data.items():
        setattr(tour, field, value)
    _commit_or_409(db)
    db.refresh(tour)
    db.refresh(tour, attribute_names=["country"])
    return tour


@router.delete("/{tour_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить тур")
def delete_tour(tour_id: int, db: Session = Depends(get_db)) -> Response:
    tour = get_tour_or_404(tour_id, db)
    # Каскад на бронирования настроен в ORM-связи Tour.bookings (all, delete-orphan).
    db.delete(tour)
    _commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
