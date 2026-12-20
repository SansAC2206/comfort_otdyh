"""Роутер CRUD для стран (направлений отдыха)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Country, Tour
from app.schemas import CountryCreate, CountryOut, CountryUpdate, TourOut

router = APIRouter(prefix="/api/countries", tags=["Страны"])


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def get_country_or_404(country_id: int, db: Session) -> Country:
    """Возвращает страну по id или выбрасывает 404."""
    country = db.get(Country, country_id)
    if country is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Страна с id={country_id} не найдена",
        )
    return country


def _commit_or_409(db: Session, detail: str) -> None:
    """Фиксирует транзакцию; при нарушении уникальности откатывает и даёт 409."""
    try:
        db.commit()
    except IntegrityError as exc:  # дубль name / iso_code
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail) from exc


# ---------------------------------------------------------------------------
# Эндпоинты
# ---------------------------------------------------------------------------
@router.get("/", response_model=list[CountryOut], summary="Список стран")
def list_countries(
    search: str | None = Query(default=None, description="Поиск по названию или ISO-коду"),
    db: Session = Depends(get_db),
) -> list[Country]:
    stmt = select(Country)
    # ilike -> LIKE с lower(); в SQLite регистронезависимость работает только для ASCII,
    # в PostgreSQL/MySQL поиск регистронезависим для любых алфавитов.
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Country.name.ilike(pattern), Country.iso_code.ilike(pattern)))
    stmt = stmt.order_by(Country.id)
    return list(db.execute(stmt).scalars().all())


@router.post("/", response_model=CountryOut, status_code=status.HTTP_201_CREATED, summary="Создать страну")
def create_country(payload: CountryCreate, db: Session = Depends(get_db)) -> Country:
    country = Country(**payload.model_dump())
    db.add(country)
    _commit_or_409(db, "Страна с таким названием или ISO-кодом уже существует")
    db.refresh(country)
    return country


@router.get("/{country_id}", response_model=CountryOut, summary="Страна по id")
def get_country(country_id: int, db: Session = Depends(get_db)) -> Country:
    return get_country_or_404(country_id, db)


@router.put("/{country_id}", response_model=CountryOut, summary="Полное обновление страны")
def update_country(
    country_id: int, payload: CountryUpdate, db: Session = Depends(get_db)
) -> Country:
    country = get_country_or_404(country_id, db)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(country, field, value)
    _commit_or_409(db, "Страна с таким названием или ISO-кодом уже существует")
    db.refresh(country)
    return country


@router.patch("/{country_id}", response_model=CountryOut, summary="Частичное обновление страны")
def patch_country(
    country_id: int, payload: CountryUpdate, db: Session = Depends(get_db)
) -> Country:
    country = get_country_or_404(country_id, db)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(country, field, value)
    _commit_or_409(db, "Страна с таким названием или ISO-кодом уже существует")
    db.refresh(country)
    return country


@router.delete("/{country_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить страну")
def delete_country(country_id: int, db: Session = Depends(get_db)) -> Response:
    country = get_country_or_404(country_id, db)
    try:
        # Каскад на туры настроен в ORM-связи Country.tours (all, delete-orphan).
        db.delete(country)
        db.commit()
    except IntegrityError as exc:  # pragma: no cover - защита от неожиданных ограничений
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Не удалось удалить страну: есть связанные записи",
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{country_id}/tours", response_model=list[TourOut], summary="Туры страны")
def list_country_tours(country_id: int, db: Session = Depends(get_db)) -> list[Tour]:
    get_country_or_404(country_id, db)
    stmt = (
        select(Tour)
        .where(Tour.country_id == country_id)
        .options(joinedload(Tour.country))
        .order_by(Tour.id)
    )
    return list(db.execute(stmt).scalars().all())
