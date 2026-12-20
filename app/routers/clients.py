"""Роутер CRUD для клиентов туристической компании."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Booking, Client
from app.schemas import BookingOut, ClientCreate, ClientOut, ClientUpdate

router = APIRouter(prefix="/api/clients", tags=["Клиенты"])


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def get_client_or_404(client_id: int, db: Session) -> Client:
    """Возвращает клиента по id или выбрасывает 404."""
    client = db.get(Client, client_id)
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Клиент с id={client_id} не найден",
        )
    return client


def _commit_or_409(db: Session, detail: str) -> None:
    """Фиксирует транзакцию; при нарушении уникальности откатывает и даёт 409."""
    try:
        db.commit()
    except IntegrityError as exc:  # дубль email / passport_number
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail) from exc


# ---------------------------------------------------------------------------
# Эндпоинты
# ---------------------------------------------------------------------------
@router.get("/", response_model=list[ClientOut], summary="Список клиентов")
def list_clients(
    search: str | None = Query(default=None, description="Поиск по ФИО или email"),
    db: Session = Depends(get_db),
) -> list[Client]:
    stmt = select(Client)
    # ilike -> LIKE с lower(); в SQLite регистронезависимость работает только для ASCII,
    # в PostgreSQL/MySQL поиск регистронезависим для любых алфавитов.
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Client.full_name.ilike(pattern), Client.email.ilike(pattern)))
    stmt = stmt.order_by(Client.id)
    return list(db.execute(stmt).scalars().all())


@router.post("/", response_model=ClientOut, status_code=status.HTTP_201_CREATED, summary="Создать клиента")
def create_client(payload: ClientCreate, db: Session = Depends(get_db)) -> Client:
    client = Client(**payload.model_dump())
    db.add(client)
    _commit_or_409(db, "Клиент с таким email или номером паспорта уже существует")
    db.refresh(client)
    return client


@router.get("/{client_id}", response_model=ClientOut, summary="Клиент по id")
def get_client(client_id: int, db: Session = Depends(get_db)) -> Client:
    return get_client_or_404(client_id, db)


@router.put("/{client_id}", response_model=ClientOut, summary="Полное обновление клиента")
def update_client(client_id: int, payload: ClientUpdate, db: Session = Depends(get_db)) -> Client:
    client = get_client_or_404(client_id, db)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(client, field, value)
    _commit_or_409(db, "Клиент с таким email или номером паспорта уже существует")
    db.refresh(client)
    return client


@router.patch("/{client_id}", response_model=ClientOut, summary="Частичное обновление клиента")
def patch_client(client_id: int, payload: ClientUpdate, db: Session = Depends(get_db)) -> Client:
    client = get_client_or_404(client_id, db)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(client, field, value)
    _commit_or_409(db, "Клиент с таким email или номером паспорта уже существует")
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Удалить клиента")
def delete_client(client_id: int, db: Session = Depends(get_db)) -> Response:
    client = get_client_or_404(client_id, db)
    # Каскад на бронирования настроен в ORM-связи Client.bookings (all, delete-orphan).
    db.delete(client)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{client_id}/bookings", response_model=list[BookingOut], summary="Бронирования клиента")
def list_client_bookings(client_id: int, db: Session = Depends(get_db)) -> list[Booking]:
    get_client_or_404(client_id, db)
    stmt = (
        select(Booking)
        .where(Booking.client_id == client_id)
        .options(joinedload(Booking.tour))
        .order_by(Booking.id)
    )
    return list(db.execute(stmt).scalars().all())
