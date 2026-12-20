"""Pydantic v2-схемы (валидация входных данных и сериализация ответов API)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Страны
# ---------------------------------------------------------------------------
class CountryBase(BaseModel):
    """Общие поля страны."""

    name: str = Field(max_length=100, description="Название страны")
    iso_code: str = Field(max_length=2, description="Код ISO, напр. TR")
    visa_required: bool = False
    description: str | None = Field(default=None, max_length=500)


class CountryCreate(CountryBase):
    """Данные для создания страны."""


class CountryUpdate(BaseModel):
    """Частичное обновление страны — все поля необязательны."""

    name: str | None = Field(default=None, max_length=100)
    iso_code: str | None = Field(default=None, max_length=2)
    visa_required: bool | None = None
    description: str | None = Field(default=None, max_length=500)


class CountryOut(CountryBase):
    """Ответ API по стране."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ---------------------------------------------------------------------------
# Клиенты
# ---------------------------------------------------------------------------
class ClientBase(BaseModel):
    """Общие поля клиента."""

    full_name: str = Field(max_length=150, description="ФИО клиента")
    email: str = Field(max_length=150, description="Электронная почта")
    phone: str | None = Field(default=None, max_length=30)
    passport_number: str | None = Field(default=None, max_length=20)
    birth_date: date | None = None


class ClientCreate(ClientBase):
    """Данные для создания клиента."""


class ClientUpdate(BaseModel):
    """Частичное обновление клиента — все поля необязательны."""

    full_name: str | None = Field(default=None, max_length=150)
    email: str | None = Field(default=None, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    passport_number: str | None = Field(default=None, max_length=20)
    birth_date: date | None = None


class ClientOut(ClientBase):
    """Ответ API по клиенту."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ---------------------------------------------------------------------------
# Туры
# ---------------------------------------------------------------------------
class TourBase(BaseModel):
    """Общие поля тура."""

    title: str = Field(max_length=200, description="Название тура")
    description: str | None = Field(default=None, max_length=1000)
    price: float = Field(gt=0, description="Цена в рублях")
    duration_days: int = Field(gt=0, description="Длительность, дней")
    hotel: str | None = Field(default=None, max_length=150)
    start_date: date | None = None
    end_date: date | None = None
    max_seats: int = Field(default=10, ge=1, description="Максимум мест")


class TourCreate(TourBase):
    """Данные для создания тура (требуется страна)."""

    country_id: int = Field(gt=0, description="Идентификатор страны")


class TourUpdate(BaseModel):
    """Частичное обновление тура — все поля необязательны."""

    title: str | None = Field(default=None, max_length=200)
    country_id: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=1000)
    price: float | None = Field(default=None, gt=0)
    duration_days: int | None = Field(default=None, gt=0)
    hotel: str | None = Field(default=None, max_length=150)
    start_date: date | None = None
    end_date: date | None = None
    max_seats: int | None = Field(default=None, ge=1)


class TourOut(BaseModel):
    """Ответ API по туру (цена отдаётся как float)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    country_id: int
    description: str | None = None
    price: float
    duration_days: int
    hotel: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    max_seats: int
    created_at: datetime
    country_name: str | None = None


# ---------------------------------------------------------------------------
# Бронирования
# ---------------------------------------------------------------------------
class BookingBase(BaseModel):
    """Общие поля бронирования."""

    seats: int = Field(default=1, ge=1, description="Количество мест")
    status: str = Field(default="active", max_length=20, description="active/cancelled/completed")


class BookingCreate(BookingBase):
    """Данные для создания бронирования."""

    client_id: int = Field(gt=0)
    tour_id: int = Field(gt=0)


class BookingUpdate(BaseModel):
    """Частичное обновление бронирования — все поля необязательны."""

    client_id: int | None = Field(default=None, gt=0)
    tour_id: int | None = Field(default=None, gt=0)
    seats: int | None = Field(default=None, ge=1)
    status: str | None = Field(default=None, max_length=20)


class BookingOut(BaseModel):
    """Ответ API по бронированию."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    client_id: int
    tour_id: int
    seats: int
    status: str
    booking_date: datetime
    total_price: float | None = None
