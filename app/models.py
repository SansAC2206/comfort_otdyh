"""ORM-модели предметной области: страны, клиенты, туры и бронирования."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    """Текущее время в UTC без tzinfo (единый формат для всех DateTime-полей)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Country(Base):
    """Страна (направление отдыха)."""

    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)  # название страны
    iso_code: Mapped[str] = mapped_column(String(2), unique=True, nullable=False)  # код ISO, напр. TR
    visa_required: Mapped[bool] = mapped_column(default=False)  # нужна ли виза
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)  # описание
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), default=utcnow)

    # Связь один-ко-многим: одна страна -> много туров.
    tours: Mapped[list["Tour"]] = relationship(
        "Tour",
        back_populates="country",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - служебный вывод
        return f"<Country id={self.id} name={self.name!r} iso={self.iso_code!r}>"


class Client(Base):
    """Клиент туристической компании."""

    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)  # ФИО клиента
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)  # телефон
    passport_number: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)  # номер паспорта
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # дата рождения
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), default=utcnow)

    # Связь один-ко-многим: один клиент -> много бронирований.
    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="client",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Client id={self.id} full_name={self.full_name!r} email={self.email!r}>"


class Tour(Base):
    """Тур (предложение компании по стране)."""

    __tablename__ = "tours"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)  # название тура
    country_id: Mapped[int] = mapped_column(
        ForeignKey("countries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)  # описание тура
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)  # цена в рублях
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)  # длительность, дней
    hotel: Mapped[str | None] = mapped_column(String(150), nullable=True)  # отель
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # дата начала
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)  # дата окончания
    max_seats: Mapped[int] = mapped_column(Integer, default=10, nullable=False)  # максимум мест
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), default=utcnow)

    # Связь многие-к-одному: тур -> страна.
    country: Mapped["Country"] = relationship("Country", back_populates="tours")
    # Связь один-ко-многим: тур -> бронирования.
    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="tour",
        cascade="all, delete-orphan",
    )

    @hybrid_property
    def country_name(self) -> str | None:
        """Название страны тура (удобно для схемы TourOut)."""
        return self.country.name if self.country is not None else None

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Tour id={self.id} title={self.title!r} price={self.price}>"


class Booking(Base):
    """Бронирование тура клиентом (связь клиентов и туров)."""

    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tour_id: Mapped[int] = mapped_column(
        ForeignKey("tours.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seats: Mapped[int] = mapped_column(Integer, default=1, nullable=False)  # кол-во мест
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # active/cancelled/completed
    booking_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), default=utcnow)

    # Связи многие-к-одному: бронирование -> клиент и тур.
    client: Mapped["Client"] = relationship("Client", back_populates="bookings")
    tour: Mapped["Tour"] = relationship("Tour", back_populates="bookings")

    @hybrid_property
    def total_price(self) -> Decimal | None:
        """Полная стоимость брони: количество мест * цена тура."""
        if self.tour is None or self.tour.price is None:
            return None
        return Decimal(self.seats) * Decimal(self.tour.price)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Booking id={self.id} client_id={self.client_id} tour_id={self.tour_id} status={self.status!r}>"
