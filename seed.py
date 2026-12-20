#!/usr/bin/env python3
"""Скрипт наполнения базы данных «КомфортОтдых» демонстрационными данными.

Запуск из корня проекта::

    python seed.py           # наполнить пустую базу (идемпотентно)
    python seed.py --force   # очистить таблицы и наполнить заново

Скрипт работает напрямую с ORM-моделями через SessionLocal (без HTTP API),
поэтому его можно запускать до старта сервера.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

# Чтобы `python seed.py` работал и при запуске из другой директории.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sqlalchemy import delete, func, select  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database import DATABASE_URL, SessionLocal, init_db  # noqa: E402
from app.models import Booking, Client, Country, Tour  # noqa: E402

TODAY = date.today()

# ---------------------------------------------------------------------------
# Демонстрационные данные
# ---------------------------------------------------------------------------
COUNTRIES: list[dict] = [
    {
        "name": "Турция",
        "iso_code": "TR",
        "visa_required": False,
        "description": (
            "Самое популярное направление: Анталья, Кемер, Белек и Сиде. "
            "Безвизовый въезд до 60 дней, система «всё включено», перелёт 3–4 часа."
        ),
    },
    {
        "name": "Египет",
        "iso_code": "EG",
        "visa_required": True,
        "description": (
            "Хургада и Шарм-эль-Шейх: Красное море, коралловые рифы, круглогодичный сезон. "
            "Виза оформляется по прилёте в аэропорту."
        ),
    },
    {
        "name": "ОАЭ",
        "iso_code": "AE",
        "visa_required": True,
        "description": (
            "Дубай и Абу-Даби: небоскрёбы, пляжи Джумейры, шопинг и парки развлечений. "
            "Туристическая виза оформляется заранее по приглашению отеля."
        ),
    },
    {
        "name": "Таиланд",
        "iso_code": "TH",
        "visa_required": False,
        "description": (
            "Пхукет, Паттайя, Самуи: тропики, буддийские храмы, тайская кухня и спа. "
            "Безвизовый въезд для граждан РФ до 60 дней."
        ),
    },
    {
        "name": "Италия",
        "iso_code": "IT",
        "visa_required": True,
        "description": (
            "Рим, Венеция, Флоренция и побережье Амальфи: история, искусство и кухня. "
            "Требуется шенгенская виза, срок оформления — до 15 рабочих дней."
        ),
    },
    {
        "name": "Россия",
        "iso_code": "RU",
        "visa_required": False,
        "description": (
            "Сочи, Анапа, Крым и Алтай: внутренний туризм без визы и загранпаспорта. "
            "Море, горы и санаторно-курортное лечение."
        ),
    },
]

# start_offset_days — сдвиг даты начала тура относительно сегодняшнего дня.
TOURS: list[dict] = [
    {
        "title": "Анталия — всё включено",
        "country_iso": "TR",
        "description": "7 ночей в отеле 5* на первой линии, питание «ультра всё включено», трансфер и страховка.",
        "price": Decimal("89500.00"),
        "duration_days": 7,
        "hotel": "Rixos Downtown 5*",
        "start_offset_days": 14,
        "max_seats": 12,
    },
    {
        "title": "Кемер: море и горы",
        "country_iso": "TR",
        "description": "10 ночей у подножия Тавра, песчано-галечный пляж, вылет из Москвы.",
        "price": Decimal("64900.00"),
        "duration_days": 10,
        "hotel": "Kimeros Park Holiday Village 4*",
        "start_offset_days": 21,
        "max_seats": 10,
    },
    {
        "title": "Хургада — Красное море",
        "country_iso": "EG",
        "description": "8 ночей, собственный риф, дайв-центр и питание «всё включено».",
        "price": Decimal("72000.00"),
        "duration_days": 8,
        "hotel": "Sunrise Crystal Bay 5*",
        "start_offset_days": 10,
        "max_seats": 14,
    },
    {
        "title": "Шарм-эль-Шейх премиум",
        "country_iso": "EG",
        "description": "7 ночей в бухте Наама-Бей: снорклинг, SPA-центр, виза включена в стоимость.",
        "price": Decimal("98000.00"),
        "duration_days": 7,
        "hotel": "Reef Oasis Blue Bay 5*",
        "start_offset_days": 28,
        "max_seats": 8,
    },
    {
        "title": "Дубай — город будущего",
        "country_iso": "AE",
        "description": "5 ночей: экскурсия на Бурдж-Халифу, пляж Джумейра, шопинг в Dubai Mall.",
        "price": Decimal("132000.00"),
        "duration_days": 5,
        "hotel": "Roda Amwaj Suites 4*",
        "start_offset_days": 18,
        "max_seats": 6,
    },
    {
        "title": "Пхукет: тропический рай",
        "country_iso": "TH",
        "description": "11 ночей на Патонге: острова Пхи-Пхи, тайский массаж, завтраки включены.",
        "price": Decimal("118000.00"),
        "duration_days": 11,
        "hotel": "Patong Beach Hotel 4*",
        "start_offset_days": 30,
        "max_seats": 10,
    },
    {
        "title": "Паттайя для семьи",
        "country_iso": "TH",
        "description": "9 ночей: аквапарк Ramayana, детский клуб, питание «полупансион».",
        "price": Decimal("96000.00"),
        "duration_days": 9,
        "hotel": "Centara Pattaya 4*",
        "start_offset_days": 35,
        "max_seats": 12,
    },
    {
        "title": "Рим и Ватикан",
        "country_iso": "IT",
        "description": "6 ночей: обзорная экскурсия, Колизей, Ватикан, завтраки в отеле.",
        "price": Decimal("149000.00"),
        "duration_days": 6,
        "hotel": "Hotel Quirinale 4*",
        "start_offset_days": 25,
        "max_seats": 8,
    },
    {
        "title": "Венеция — романтика",
        "country_iso": "IT",
        "description": "5 ночей в историческом центре, гондола в подарок, шенгенская виза под ключ.",
        "price": Decimal("135000.00"),
        "duration_days": 5,
        "hotel": "Hotel Rialto 3*",
        "start_offset_days": 42,
        "max_seats": 6,
    },
    {
        "title": "Сочи — бархатный сезон",
        "country_iso": "RU",
        "description": "7 ночей на первой линии, завтраки «шведский стол», трансфер из аэропорта.",
        "price": Decimal("54000.00"),
        "duration_days": 7,
        "hotel": "Swissotel Sochi Kamelia 5*",
        "start_offset_days": 7,
        "max_seats": 20,
    },
]

CLIENTS: list[dict] = [
    {
        "full_name": "Иванова Анна Сергеевна",
        "email": "anna.ivanova@example.ru",
        "phone": "+7 (916) 123-45-67",
        "passport_number": "4512 345678",
        "birth_date": date(1990, 5, 14),
    },
    {
        "full_name": "Петров Дмитрий Алексеевич",
        "email": "dmitry.petrov@example.ru",
        "phone": "+7 (903) 222-11-33",
        "passport_number": "4518 901234",
        "birth_date": date(1985, 11, 2),
    },
    {
        "full_name": "Смирнова Ольга Викторовна",
        "email": "olga.smirnova@example.ru",
        "phone": "+7 (925) 777-88-99",
        "passport_number": "4509 112233",
        "birth_date": date(1993, 3, 27),
    },
    {
        "full_name": "Кузнецов Игорь Николаевич",
        "email": "igor.kuznetsov@example.ru",
        "phone": "+7 (912) 555-44-22",
        "passport_number": "4520 334455",
        "birth_date": date(1978, 8, 9),
    },
    {
        "full_name": "Соколова Мария Андреевна",
        "email": "maria.sokolova@example.ru",
        "phone": "+7 (926) 111-22-33",
        "passport_number": "4515 667788",
        "birth_date": date(1996, 1, 19),
    },
    {
        "full_name": "Попов Артём Владимирович",
        "email": "artem.popov@example.ru",
        "phone": "+7 (905) 909-10-11",
        "passport_number": "4517 556677",
        "birth_date": date(1988, 6, 30),
    },
    {
        "full_name": "Волкова Екатерина Павловна",
        "email": "ekaterina.volkova@example.ru",
        "phone": "+7 (910) 404-50-60",
        "passport_number": "4511 998877",
        "birth_date": date(1991, 12, 5),
    },
]

# days_ago — сколько дней назад оформлена бронь (booking_date = сейчас - days_ago).
BOOKINGS: list[dict] = [
    {"client_email": "anna.ivanova@example.ru", "tour_title": "Анталия — всё включено", "seats": 2, "status": "active", "days_ago": 5},
    {"client_email": "dmitry.petrov@example.ru", "tour_title": "Хургада — Красное море", "seats": 1, "status": "active", "days_ago": 12},
    {"client_email": "olga.smirnova@example.ru", "tour_title": "Пхукет: тропический рай", "seats": 2, "status": "active", "days_ago": 3},
    {"client_email": "igor.kuznetsov@example.ru", "tour_title": "Дубай — город будущего", "seats": 1, "status": "completed", "days_ago": 60},
    {"client_email": "maria.sokolova@example.ru", "tour_title": "Рим и Ватикан", "seats": 2, "status": "active", "days_ago": 9},
    {"client_email": "artem.popov@example.ru", "tour_title": "Сочи — бархатный сезон", "seats": 4, "status": "completed", "days_ago": 90},
    {"client_email": "ekaterina.volkova@example.ru", "tour_title": "Паттайя для семьи", "seats": 3, "status": "active", "days_ago": 1},
    {"client_email": "anna.ivanova@example.ru", "tour_title": "Венеция — романтика", "seats": 2, "status": "cancelled", "days_ago": 30},
    {"client_email": "dmitry.petrov@example.ru", "tour_title": "Кемер: море и горы", "seats": 2, "status": "active", "days_ago": 7},
    {"client_email": "maria.sokolova@example.ru", "tour_title": "Шарм-эль-Шейх премиум", "seats": 1, "status": "active", "days_ago": 15},
    {"client_email": "igor.kuznetsov@example.ru", "tour_title": "Анталия — всё включено", "seats": 2, "status": "completed", "days_ago": 120},
    {"client_email": "ekaterina.volkova@example.ru", "tour_title": "Сочи — бархатный сезон", "seats": 2, "status": "active", "days_ago": 4},
    {"client_email": "artem.popov@example.ru", "tour_title": "Хургада — Красное море", "seats": 3, "status": "cancelled", "days_ago": 45},
]


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def utcnow() -> datetime:
    """Текущее время в UTC без tzinfo (как в app.models.utcnow)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def table_counts(db: Session) -> dict[str, int]:
    """Количество записей в каждой таблице."""
    return {
        "countries": int(db.execute(select(func.count()).select_from(Country)).scalar_one()),
        "tours": int(db.execute(select(func.count()).select_from(Tour)).scalar_one()),
        "clients": int(db.execute(select(func.count()).select_from(Client)).scalar_one()),
        "bookings": int(db.execute(select(func.count()).select_from(Booking)).scalar_one()),
    }


def print_table(title: str, headers: list[str], rows: list[list[str]]) -> None:
    """Печатает простую ASCII-таблицу с заголовком."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    print()
    print(title)
    print(border)
    print("|" + "|".join(f" {h:<{widths[i]}} " for i, h in enumerate(headers)) + "|")
    print(border)
    for row in rows:
        print("|" + "|".join(f" {c:<{widths[i]}} " for i, c in enumerate(row)) + "|")
    print(border)


def money(value: Decimal | float | int) -> str:
    """Форматирует сумму в рублях: 89 500.00."""
    return f"{Decimal(value):,.2f}".replace(",", " ").replace(".", ",") + " ₽"


def short(text: str, limit: int) -> str:
    """Обрезает строку до limit символов с многоточием."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def wipe_tables(db: Session) -> None:
    """Полностью очищает таблицы (сначала дочерние, затем родительские)."""
    for model in (Booking, Tour, Client, Country):
        db.execute(delete(model))
    db.commit()
    db.expunge_all()


# ---------------------------------------------------------------------------
# Наполнение базы
# ---------------------------------------------------------------------------
def seed(db: Session) -> None:
    """Вставляет демонстрационные данные в пустые таблицы."""
    # 1. Страны
    countries_by_iso: dict[str, Country] = {}
    for data in COUNTRIES:
        country = Country(**data)
        db.add(country)
        countries_by_iso[data["iso_code"]] = country
    db.flush()  # получаем id стран

    # 2. Туры (ссылаются на страны по ISO-коду)
    tours_by_title: dict[str, Tour] = {}
    for data in TOURS:
        payload = dict(data)
        iso = payload.pop("country_iso")
        start = TODAY + timedelta(days=payload.pop("start_offset_days"))
        duration = payload["duration_days"]
        tour = Tour(
            **payload,
            country_id=countries_by_iso[iso].id,
            start_date=start,
            end_date=start + timedelta(days=duration - 1),
        )
        db.add(tour)
        tours_by_title[payload["title"]] = tour
    db.flush()

    # 3. Клиенты
    clients_by_email: dict[str, Client] = {}
    for data in CLIENTS:
        client = Client(**data)
        db.add(client)
        clients_by_email[data["email"]] = client
    db.flush()

    # 4. Бронирования (ссылаются на клиентов и туры)
    now = utcnow()
    for data in BOOKINGS:
        client = clients_by_email[data["client_email"]]
        tour = tours_by_title[data["tour_title"]]
        if data["seats"] > tour.max_seats:  # защита от несогласованных данных
            raise ValueError(
                f"Бронь на тур «{tour.title}»: мест {data['seats']} > max_seats={tour.max_seats}"
            )
        db.add(
            Booking(
                client_id=client.id,
                tour_id=tour.id,
                seats=data["seats"],
                status=data["status"],
                booking_date=now - timedelta(days=data["days_ago"]),
            )
        )

    db.commit()


def print_summary(db: Session) -> None:
    """Печатает итоговую сводку по загруженным данным."""
    countries = list(db.execute(select(Country).order_by(Country.id)).scalars().all())
    tours = list(db.execute(select(Tour).order_by(Tour.id)).scalars().all())
    clients = list(db.execute(select(Client).order_by(Client.id)).scalars().all())
    bookings = list(db.execute(select(Booking).order_by(Booking.id)).scalars().all())

    statuses = {"active": 0, "cancelled": 0, "completed": 0}
    active_sum = Decimal("0")
    for booking in bookings:
        statuses[booking.status] = statuses.get(booking.status, 0) + 1
        if booking.status == "active" and booking.tour is not None:
            active_sum += Decimal(booking.seats) * Decimal(booking.tour.price)

    avg_price = db.execute(select(func.avg(Tour.price))).scalar_one() or 0

    print()
    print("=" * 78)
    print(" «КомфортОтдых» — демонстрационные данные загружены".center(78))
    print("=" * 78)
    print(f" База данных: {DATABASE_URL}")
    print(
        f" Стран: {len(countries)} | Туров: {len(tours)} | "
        f"Клиентов: {len(clients)} | Бронирований: {len(bookings)}"
    )
    print(
        f" Брони: активных — {statuses.get('active', 0)}, "
        f"завершённых — {statuses.get('completed', 0)}, "
        f"отменённых — {statuses.get('cancelled', 0)}"
    )
    print(f" Сумма активных броней: {money(active_sum)}")
    print(f" Средняя цена тура: {money(avg_price)}")

    print_table(
        "СТРАНЫ",
        ["ID", "Название", "ISO", "Виза", "Описание"],
        [
            [
                str(c.id),
                c.name,
                c.iso_code,
                "да" if c.visa_required else "нет",
                short(c.description or "", 56),
            ]
            for c in countries
        ],
    )

    print_table(
        "ТУРЫ",
        ["ID", "Название", "Страна", "Отель", "Цена", "Дн.", "Период", "Мест"],
        [
            [
                str(t.id),
                short(t.title, 30),
                t.country.iso_code if t.country else "-",
                short(t.hotel or "-", 30),
                money(t.price),
                str(t.duration_days),
                f"{t.start_date:%d.%m.%Y}–{t.end_date:%d.%m.%Y}" if t.start_date and t.end_date else "-",
                str(t.max_seats),
            ]
            for t in tours
        ],
    )

    print_table(
        "КЛИЕНТЫ",
        ["ID", "ФИО", "Email", "Телефон", "Паспорт", "Дата рожд."],
        [
            [
                str(cl.id),
                cl.full_name,
                cl.email,
                cl.phone or "-",
                cl.passport_number or "-",
                f"{cl.birth_date:%d.%m.%Y}" if cl.birth_date else "-",
            ]
            for cl in clients
        ],
    )

    print_table(
        "БРОНИРОВАНИЯ",
        ["ID", "Клиент", "Тур", "Мест", "Статус", "Дата брони", "Сумма"],
        [
            [
                str(b.id),
                short(b.client.full_name if b.client else "-", 26),
                short(b.tour.title if b.tour else "-", 28),
                str(b.seats),
                b.status,
                f"{b.booking_date:%d.%m.%Y}",
                money(b.total_price or 0),
            ]
            for b in bookings
        ],
    )
    print()


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Наполнение базы данных «КомфортОтдых» демонстрационными данными"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="очистить таблицы и загрузить данные заново",
    )
    args = parser.parse_args(argv)

    init_db()  # создаём таблицы, если их ещё нет

    with SessionLocal() as db:
        counts = table_counts(db)
        if any(counts.values()) and not args.force:
            print("База данных уже содержит данные — наполнение пропущено.")
            print(
                "Записей: " + ", ".join(f"{k}={v}" for k, v in counts.items())
            )
            print("Для полной перезагрузки выполните: python seed.py --force")
            return 0

        if args.force and any(counts.values()):
            wipe_tables(db)
            print("Таблицы очищены (--force), загружаем данные заново…")

        try:
            seed(db)
        except (IntegrityError, ValueError) as exc:
            db.rollback()
            print(f"Ошибка при наполнении базы данных: {exc}", file=sys.stderr)
            return 1

        print_summary(db)

    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except BrokenPipeError:
        # Вывод обрезан (например, `python seed.py | head`) — завершаемся без трейсбека.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        exit_code = 0
    raise SystemExit(exit_code)
