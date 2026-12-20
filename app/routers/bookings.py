"""Роутер CRUD для бронирований туров клиентами."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Booking, Client, Tour
from app.schemas import BookingCreate, BookingOut, BookingUpdate

router = APIRouter(prefix="/api/bookings", tags=["Бронирования"])


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def get_booking_or_404(booking_id: int, db: Session) -> Booking:
    """Возвращает бронирование по id (с загруженным туром) или выбрасывает 404."""
    stmt = select(Booking).where(Booking.id == booking_id).options(joinedload(Booking.tour))
    booking = db.execute(stmt).scalars().first()
    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Бронирование с id={booking_id} не найдено",
        )
    return booking


def _ensure_client_exists(client_id: int, db: Session) -> Client:
    """Проверяет существование клиента, иначе 404."""
    client = db.get(Client, client_id)
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Клиент с id={client_id} не найден",
        )
    return client


def _ensure_tour_exists(tour_id: int, db: Session) -> Tour:
    """Проверяет существование тура, иначе 404."""
    tour = db.get(Tour, tour_id)
    if tour is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Тур с id={tour_id} не найден",
        )
    return tour


def _ensure_seats_available(seats: int, tour: Tour) -> None:
    """Проверяет, что запрошенное количество мест не превышает max_seats тура (иначе 400)."""
    if seats > tour.max_seats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Запрошено мест: {seats}, но у тура id={tour.id} "
                f"доступно максимум {tour.max_seats}"
            ),
        )


def _commit_or_409(db: Session) -> None:
    """Фиксирует транзакцию; при нарушении ограничений откатывает и даёт 409."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Не удалось сохранить бронирование: конфликт данных",
        ) from exc


# ---------------------------------------------------------------------------
# Эндпоинты
# ---------------------------------------------------------------------------
@router.get("/", response_model=list[BookingOut], summary="Список бронирований")
def list_bookings(
    client_id: int | None = Query(default=None, description="Фильтр по клиенту"),
    tour_id: int | None = Query(default=None, description="Фильтр по туру"),
    status_filter: str | None = Query(
        default=None, alias="status", description="Фильтр по статусу (active/cancelled/completed)"
    ),
    db: Session = Depends(get_db),
) -> list[Booking]:
    stmt = select(Booking).options(joinedload(Booking.tour))
    if client_id is not None:
        stmt = stmt.where(Booking.client_id == client_id)
    if tour_id is not None:
        stmt = stmt.where(Booking.tour_id == tour_id)
    if status_filter:
        stmt = stmt.where(Booking.status == status_filter)
    stmt = stmt.order_by(Booking.id)
    return list(db.execute(stmt).scalars().all())


@router.post("/", response_model=BookingOut, status_code=status.HTTP_201_CREATED, summary="Создать бронирование")
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)) -> Booking:
    _ensure_client_exists(payload.client_id, db)
    tour = _ensure_tour_exists(payload.tour_id, db)
    _ensure_seats_available(payload.seats, tour)

    booking = Booking(**payload.model_dump())
    db.add(booking)
    _commit_or_409(db)
    db.refresh(booking)
    # Подгружаем тур, чтобы total_price попал в ответ.
    db.refresh(booking, attribute_names=["tour"])
    return booking


@router.get("/{booking_id}", response_model=BookingOut, summary="Бронирование по id")
def get_booking(booking_id: int, db: Session = Depends(get_db)) -> Booking:
    return get_booking_or_404(booking_id, db)


@router.put("/{booking_id}", response_model=BookingOut, summary="Полное обновление бронирования")
def update_booking(
    booking_id: int, payload: BookingUpdate, db: Session = Depends(get_db)
) -> Booking:
    booking = get_booking_or_404(booking_id, db)
    data = payload.model_dump(exclude_unset=True)

    if data.get("client_id") is not None:
        _ensure_client_exists(data["client_id"], db)
    tour = booking.tour
    if data.get("tour_id") is not None:
        tour = _ensure_tour_exists(data["tour_id"], db)
    seats = data.get("seats", booking.seats)
    _ensure_seats_available(seats, tour)

    for field, value in data.items():
        setattr(booking, field, value)
    _commit_or_409(db)
    db.refresh(booking)
    db.refresh(booking, attribute_names=["tour"])
    return booking


@router.patch("/{booking_id}", response_model=BookingOut, summary="Частичное обновление бронирования")
def patch_booking(booking_id: int, payload: BookingUpdate, db: Session = Depends(get_db)) -> Booking:
    booking = get_booking_or_404(booking_id, db)
    data = payload.model_dump(exclude_unset=True)

    if data.get("client_id") is not None:
        _ensure_client_exists(data["client_id"], db)
    tour = booking.tour
    if data.get("tour_id") is not None:
        tour = _ensure_tour_exists(data["tour_id"], db)
    seats = data.get("seats", booking.seats)
    _ensure_seats_available(seats, tour)

    for field, value in data.items():
        setattr(booking, field, value)
    _commit_or_409(db)
    db.refresh(booking)
    db.refresh(booking, attribute_names=["tour"])
    return booking


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить бронирование")
def delete_booking(booking_id: int, db: Session = Depends(get_db)) -> Response:
    booking = get_booking_or_404(booking_id, db)
    db.delete(booking)
    _commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
