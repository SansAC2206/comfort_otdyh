# «КомфортОтдых» — информационная система туристической компании (учебная практика)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063)
![Database](https://img.shields.io/badge/DB-SQLite%20%7C%20PostgreSQL-003B57?logo=sqlite)

Учебный проект по дисциплине «Проектирование и разработка информационных систем»:
**реляционная база данных + REST API** для учёта стран, клиентов, туров и бронирований
туристической компании «КомфортОтдых».

---

## 1. Что это и цель задания

Туристическая компания «КомфортОтдых» продаёт туры по разным направлениям (Турция, Египет,
ОАЭ, Таиланд, Италия, Россия). Раньше заявки, клиенты и цены велись в разрозненных
Excel-файлах: менеджеры теряли брони, не видели загрузку туров и не могли быстро
посчитать выручку. **Цель задания** — спроектировать единую базу данных и REST API,
которое станет ядром будущей информационной системы компании и позволит без переписывания
кода перейти на промышленную СУБД PostgreSQL, когда компания начнёт расширяться.

### Задачи практики

1. Спроектировать схему БД из четырёх сущностей (`countries`, `clients`, `tours`, `bookings`)
   и связей «один ко многим» между ними.
2. Описать ORM-модели средствами SQLAlchemy 2.0 (`Mapped` / `mapped_column`).
3. Описать схемы валидации и сериализации на Pydantic v2.
4. Реализовать CRUD-эндпоинты для всех сущностей, фильтрацию, поиск и сортировку.
5. Добавить агрегатный эндпоинт статистики `/api/stats`.
6. Наполнить базу демонстрационными данными скриптом `seed.py`.
7. Покрыть API smoke-тестом (`pytest`) и подготовить документацию.

### Что умеет система

- CRUD для **стран**, **клиентов**, **туров** и **бронирований** (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`).
- Поиск по названию страны / ISO-коду, по ФИО или e-mail клиента, по названию тура или отелю.
- Фильтрация туров по стране и диапазону цены, сортировка по цене и длительности.
- Фильтрация бронирований по клиенту, туру и статусу (`active` / `cancelled` / `completed`).
- Вложенные выборки: туры страны (`/api/countries/{id}/tours`), брони клиента (`/api/clients/{id}/bookings`).
- Автоматический расчёт стоимости брони (`seats × price`) и проверка лимита мест тура.
- Каскадное удаление связанных записей, контроль уникальности (`409 Conflict`).
- Интерактивная документация Swagger UI: `/docs`, ReDoc: `/redoc`.
- Сводная статистика по базе: `/api/stats`.

---

## 2. Стек технологий

| Технология | Версия | Назначение |
|---|---|---|
| **Python** | 3.11+ (проверено на 3.13) | язык разработки |
| **FastAPI** | 0.100+ | веб-фреймворк, маршрутизация, автодокументация OpenAPI |
| **Uvicorn** | 0.23+ | ASGI-сервер для запуска приложения |
| **SQLAlchemy** | 2.0+ | ORM, декларативные модели, сессии, работа с СУБД |
| **Pydantic** | v2 | валидация входных данных и сериализация ответов |
| **SQLite** | встроенная | БД по умолчанию (файл `comfort_otdyh.db`), удобно для учебной практики |
| **PostgreSQL** | 14+ | промышленная СУБД для расширения (подключается через `DATABASE_URL`) |
| **pytest + httpx** | 7+ / 0.27+ | smoke-тестирование API через `TestClient` |
| **python-dateutil** | 2.9+ | вспомогательные операции с датами |

Зависимости перечислены в `requirements.txt`:

```text
fastapi
uvicorn[standard]
sqlalchemy
pydantic
python-dateutil
pytest
httpx
```

---

## 3. Структура проекта

```text
comfort_otdyh/
├── app/
│   ├── __init__.py            # пакет приложения
│   ├── database.py            # DATABASE_URL, engine, SessionLocal, Base, get_db(), init_db()
│   ├── models.py              # ORM-модели: Country, Client, Tour, Booking (+ связи, гибридные свойства)
│   ├── schemas.py             # Pydantic-схемы: *Base / *Create / *Update / *Out
│   ├── main.py                # фабрика FastAPI-приложения: CORS, роутеры, /, /health, /api/stats
│   └── routers/
│       ├── __init__.py        # пакет роутеров
│       ├── countries.py       # /api/countries — CRUD стран + туры страны
│       ├── clients.py         # /api/clients — CRUD клиентов + бронирования клиента
│       ├── tours.py           # /api/tours — CRUD туров, фильтры, поиск, сортировка
│       └── bookings.py        # /api/bookings — CRUD бронирований, проверка лимита мест
├── tests/
│   └── test_smoke.py          # smoke-тест API на временной SQLite-базе (73 проверки)
├── seed.py                    # идемпотентное наполнение БД демо-данными (--force для перезаливки)
├── requirements.txt           # список зависимостей
├── .gitignore                 # venv/, __pycache__/, *.db, .pytest_cache/
├── README.md                  # этот документ
└── comfort_otdyh.db           # файл БД SQLite (создаётся автоматически, в git не попадает)
```

Пояснения к ключевым файлам:

- **`app/database.py`** — читает `DATABASE_URL` из переменной окружения (по умолчанию
  `sqlite:///./comfort_otdyh.db`), создаёт `engine`, фабрику сессий `SessionLocal`,
  базовый класс `Base`, зависимость `get_db()` и функцию `init_db()` (создание таблиц).
- **`app/models.py`** — четыре ORM-модели и их связи; `Tour.country_name` и
  `Booking.total_price` — гибридные свойства для удобной сериализации.
- **`app/schemas.py`** — схемы разделены по назначению: `*Create` (вход `POST`),
  `*Update` (вход `PUT`/`PATCH`, все поля необязательны), `*Out` (ответ API).
- **`app/routers/*.py`** — по одному `APIRouter` на сущность, каждый со своим префиксом
  и тегом для Swagger.
- **`seed.py`** — работает напрямую с моделями через `SessionLocal`, без HTTP-запросов.

---

## 4. Модель данных

### 4.1 ER-диаграмма

```mermaid
erDiagram
    COUNTRY ||--o{ TOUR : "предлагает (1 : N)"
    CLIENT  ||--o{ BOOKING : "оформляет (1 : N)"
    TOUR    ||--o{ BOOKING : "бронируется в (1 : N)"

    COUNTRY {
        int      id            PK "идентификатор страны"
        string   name          UK "название страны, уникальное"
        string   iso_code      UK "код ISO-3166 alpha-2 (TR, EG, AE, TH, IT, RU)"
        bool     visa_required    "нужна ли виза: true/false"
        string   description      "описание направления"
        datetime created_at       "дата создания записи"
    }

    CLIENT {
        int      id              PK "идентификатор клиента"
        string   full_name          "ФИО клиента"
        string   email           UK "электронная почта, уникальная"
        string   phone              "контактный телефон"
        string   passport_number UK "номер паспорта, уникальный"
        date     birth_date         "дата рождения"
        datetime created_at         "дата создания записи"
    }

    TOUR {
        int      id            PK "идентификатор тура"
        int      country_id    FK "ссылка на countries.id"
        string   title            "название тура"
        string   description      "описание программы"
        decimal  price            "цена в рублях (Numeric 10,2)"
        int      duration_days    "длительность, дней"
        string   hotel            "отель"
        date     start_date       "дата начала тура"
        date     end_date         "дата окончания тура"
        int      max_seats        "максимум мест в туре"
        datetime created_at       "дата создания записи"
    }

    BOOKING {
        int      id           PK "идентификатор бронирования"
        int      client_id    FK "ссылка на clients.id"
        int      tour_id      FK "ссылка на tours.id"
        int      seats           "количество забронированных мест"
        string   status          "статус: active / cancelled / completed"
        datetime booking_date    "дата оформления брони"
    }
```

Связи:

| Связь | Тип | Смысл | Реализация |
|---|---|---|---|
| `Country` → `Tour` | 1 : N | одна страна предлагает много туров | `Tour.country_id → countries.id` |
| `Client` → `Booking` | 1 : N | один клиент оформляет много броней | `Booking.client_id → clients.id` |
| `Tour` → `Booking` | 1 : N | один тур бронируют много раз | `Booking.tour_id → tours.id` |

### 4.2 Описание таблиц

#### Таблица `countries` — страны (направления отдыха)

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `Integer` | PK, индекс | идентификатор страны |
| `name` | `String(100)` | NOT NULL, UNIQUE, индекс | название страны |
| `iso_code` | `String(2)` | NOT NULL, UNIQUE | код ISO (TR, EG, AE…), используется в поиске |
| `visa_required` | `Boolean` | по умолчанию `False` | нужна ли виза |
| `description` | `String(500)` | NULL | текстовое описание направления |
| `created_at` | `DateTime` | по умолчанию `now()` | когда запись добавлена |

#### Таблица `clients` — клиенты компании

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `Integer` | PK, индекс | идентификатор клиента |
| `full_name` | `String(150)` | NOT NULL | ФИО клиента |
| `email` | `String(150)` | NOT NULL, UNIQUE, индекс | электронная почта (логин клиента) |
| `phone` | `String(30)` | NULL | телефон в формате `+7 (XXX) XXX-XX-XX` |
| `passport_number` | `String(20)` | UNIQUE, NULL | номер паспорта |
| `birth_date` | `Date` | NULL | дата рождения |
| `created_at` | `DateTime` | по умолчанию `now()` | когда клиент зарегистрирован |

#### Таблица `tours` — туры (предложения компании)

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `Integer` | PK, индекс | идентификатор тура |
| `title` | `String(200)` | NOT NULL | название тура, напр. «Анталия — всё включено» |
| `country_id` | `Integer` | FK → `countries.id` (ON DELETE CASCADE), индекс | страна тура |
| `description` | `String(1000)` | NULL | описание программы |
| `price` | `Numeric(10, 2)` | NOT NULL, `> 0` на уровне схемы | цена в рублях |
| `duration_days` | `Integer` | NOT NULL, `> 0` | длительность, дней |
| `hotel` | `String(150)` | NULL | отель (название и звёздность) |
| `start_date` | `Date` | NULL | дата начала тура |
| `end_date` | `Date` | NULL | дата окончания тура |
| `max_seats` | `Integer` | NOT NULL, по умолчанию 10 | максимум мест в туре |
| `created_at` | `DateTime` | по умолчанию `now()` | когда тур добавлен |

#### Таблица `bookings` — бронирования (связь клиентов и туров)

| Поле | Тип | Ограничения | Описание |
|---|---|---|---|
| `id` | `Integer` | PK, индекс | идентификатор брони |
| `client_id` | `Integer` | FK → `clients.id` (ON DELETE CASCADE), индекс | кто бронирует |
| `tour_id` | `Integer` | FK → `tours.id` (ON DELETE CASCADE), индекс | какой тур |
| `seats` | `Integer` | NOT NULL, по умолчанию 1, `>= 1` | количество мест |
| `status` | `String(20)` | NOT NULL, по умолчанию `active` | `active` / `cancelled` / `completed` |
| `booking_date` | `DateTime` | по умолчанию `now()` | дата оформления брони |

### 4.3 Правила целостности и бизнес-логика

- **Уникальность.** `countries.name`, `countries.iso_code`, `clients.email`, `clients.passport_number`
  уникальны. Нарушение превращается в `409 Conflict` с понятным сообщением (`IntegrityError` → `rollback`).
- **Каскадное удаление.** В ORM-связях включён `cascade="all, delete-orphan"`: удаление страны
  удаляет её туры и брони этих туров; удаление клиента — его брони. На уровне БД внешние ключи
  объявлены как `ON DELETE CASCADE`.
- **Лимит мест.** При создании/изменении брони API проверяет `seats <= tour.max_seats`,
  иначе `400 Bad Request`. Суммарное количество мест по всем броням тура — задача следующего
  этапа развития (см. раздел 12).
- **Стоимость брони** не хранится в БД, а вычисляется: `Booking.total_price = seats × tour.price`.
- **Статусы брони** — строковое поле со значениями `active` (действующая), `completed` (поездка
  состоялась), `cancelled` (отменена).

---

## 5. Установка и запуск

### 5.1 Клонирование и виртуальное окружение

```bash
git clone <адрес-репозитория> comfort_otdyh
cd comfort_otdyh

# Linux / macOS
python3 -m venv venv
source venv/bin/activate

# Windows (PowerShell)
# py -m venv venv
# .\venv\Scripts\Activate.ps1
```

### 5.2 Установка зависимостей

```bash
pip install -r requirements.txt
```

### 5.3 Наполнение базы демонстрационными данными

```bash
python seed.py            # идемпотентно: если данные уже есть — сообщит и выйдет
python seed.py --force    # очистить таблицы и загрузить данные заново
```

Скрипт сам вызовет `init_db()` и создаст файл `comfort_otdyh.db` в текущей папке.

### 5.4 Запуск API

```bash
uvicorn app.main:app --reload
```

Приложение стартует на `http://127.0.0.1:8000`. Открыть в браузере:

- **Swagger UI** — <http://127.0.0.1:8000/docs> (интерактивные запросы «Попробовать»)
- **ReDoc** — <http://127.0.0.1:8000/redoc>
- **OpenAPI JSON** — <http://127.0.0.1:8000/openapi.json>
- Проверка живости — <http://127.0.0.1:8000/health>

Альтернативный запуск: `python -m app.main` (внутри вызывается `uvicorn.run`),
а также `uvicorn app.main:app --host 0.0.0.0 --port 8080` для доступа с других машин.

> **Важно:** каталоги ресурсов объявлены со слешем в конце (`/api/countries/`, `/api/tours/`,
> `/api/clients/`, `/api/bookings/`). Запрос без слеша FastAPI перенаправляет (`307 Temporary
> Redirect`), поэтому в `curl` лучше сразу указывать слеш, а при необходимости добавить `-L`.

---

## 6. Скрипт `seed.py` — демонстрационные данные

`seed.py` наполняет базу напрямую через ORM (`SessionLocal`), без обращения к HTTP API.

- Вызывает `init_db()` — создаёт таблицы, если их ещё нет.
- **Идемпотентен:** если хотя бы одна таблица не пуста и не указан `--force`, печатает
  сообщение с количеством записей и завершается, ничего не дублируя.
- С флагом `--force` очищает таблицы (в порядке от дочерних к родительским) и загружает данные заново.
- Даты начала туров рассчитываются от текущей даты (`date.today() + N дней`), поэтому демо-данные
  всегда актуальны.
- В конце печатает сводку и ASCII-таблицы по всем четырём сущностям.

Состав данных:

| Сущность | Количество | Содержание |
|---|---|---|
| Страны | 6 | Турция (TR), Египет (EG), ОАЭ (AE), Таиланд (TH), Италия (IT), Россия (RU) |
| Туры | 10 | реалистичные направления и отели, цены 54 000 – 149 000 ₽, 5–11 дней |
| Клиенты | 7 | русские ФИО, e-mail, телефоны, паспорта, даты рождения |
| Бронирования | 13 | 8 активных, 3 завершённых, 2 отменённых, 1–4 места |

Пример вывода:

```text
==============================================================================
              «КомфортОтдых» — демонстрационные данные загружены
==============================================================================
 База данных: sqlite:///./comfort_otdyh.db
 Стран: 6 | Туров: 10 | Клиентов: 7 | Бронирований: 13
 Брони: активных — 8, завершённых — 3, отменённых — 2
 Сумма активных броней: 1 408 800,00 ₽
 Средняя цена тура: 100 840,00 ₽

ТУРЫ
+----+-------------------------+--------+--------------------------------+--------------+-----+-----------------------+------+
| ID | Название                | Страна | Отель                          | Цена         | Дн. | Период                | Мест |
+----+-------------------------+--------+--------------------------------+--------------+-----+-----------------------+------+
| 1  | Анталия — всё включено  | TR     | Rixos Downtown 5*              | 89 500,00 ₽  | 7   | 31.12.2026–06.01.2027 | 12   |
| 2  | Кемер: море и горы      | TR     | Kimeros Park Holiday Village … | 64 900,00 ₽  | 10  | 07.01.2027–16.01.2027 | 10   |
...
```

Повторный запуск без флага:

```text
База данных уже содержит данные — наполнение пропущено.
Записей: countries=6, tours=10, clients=7, bookings=13
Для полной перезагрузки выполните: python seed.py --force
```

---

## 7. Подключение PostgreSQL (масштабирование)

Компания планирует расширяться: вырастет число направлений, клиентов и броней, появится
несколько менеджеров, работающих одновременно. SQLite для этого не предназначен, поэтому
предусмотрен переход на **PostgreSQL без изменения кода приложения**: адрес подключения
берётся из переменной окружения `DATABASE_URL` (см. `app/database.py`).

### 7.1 Подготовка СУБД

```sql
CREATE USER comfort_user WITH PASSWORD 'secret';
CREATE DATABASE comfort_otdyh OWNER comfort_user ENCODING 'UTF8';
```

### 7.2 Установка драйвера

```bash
pip install "psycopg[binary]"      # современный драйвер (рекомендуется)
# или: pip install psycopg2-binary
```

### 7.3 Указание `DATABASE_URL`

```bash
# Linux / macOS
export DATABASE_URL="postgresql+psycopg://comfort_user:secret@localhost:5432/comfort_otdyh"

# Windows PowerShell
# $env:DATABASE_URL = "postgresql+psycopg://comfort_user:secret@localhost:5432/comfort_otdyh"
```

### 7.4 Создание таблиц и загрузка данных

```bash
python seed.py              # init_db() создаст таблицы в PostgreSQL и загрузит демо-данные
uvicorn app.main:app --port 8000
curl http://127.0.0.1:8000/api/stats
```

Примечания:

- Для SQLite в `app/database.py` добавляется `check_same_thread=False`; для PostgreSQL этот
  аргумент не нужен и не применяется — код сам определяет тип СУБД по префиксу URL.
- Строка подключения для `psycopg2-binary` имеет вид
  `postgresql+psycopg2://comfort_user:secret@localhost:5432/comfort_otdyh`.
- Для облачных БД (например, на хостинге) достаточно поменять хост и добавить `?sslmode=require`.
- `init_db()` создаёт таблицы «с нуля»; для эволюции схемы на реальной базе следует перейти
  на миграции Alembic (см. раздел 12).

---

## 8. REST API — полная таблица эндпоинтов

Всего в приложении **29** операций (26 операций с сущностями + 3 служебных), плюс
встроенные страницы документации.

### 8.1 Служебные

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/` | информация о приложении: название, версия, ссылка на `/docs` |
| `GET` | `/health` | проверка работоспособности сервиса, возвращает `{"status": "ok"}` |
| `GET` | `/api/stats` | агрегированная статистика: число стран, клиентов, туров, броней и средняя цена тура |
| `GET` | `/docs` | Swagger UI (интерактивная документация) |
| `GET` | `/redoc` | ReDoc (документация в виде справочника) |
| `GET` | `/openapi.json` | спецификация OpenAPI в формате JSON |

### 8.2 Страны — `/api/countries`

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/api/countries/` | список стран; параметр `search` — поиск по названию или ISO-коду |
| `POST` | `/api/countries/` | создать страну (`201 Created`, при дубле name/iso_code — `409`) |
| `GET` | `/api/countries/{country_id}` | страна по идентификатору (`404`, если не найдена) |
| `PUT` | `/api/countries/{country_id}` | полное обновление страны |
| `PATCH` | `/api/countries/{country_id}` | частичное обновление (любое подмножество полей) |
| `DELETE` | `/api/countries/{country_id}` | удалить страну (`204`, каскадом удаляются её туры и их брони) |
| `GET` | `/api/countries/{country_id}/tours` | все туры указанной страны (`404`, если страны нет) |

### 8.3 Клиенты — `/api/clients`

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/api/clients/` | список клиентов; параметр `search` — поиск по ФИО или e-mail |
| `POST` | `/api/clients/` | создать клиента (`201`, при дубле email/паспорта — `409`) |
| `GET` | `/api/clients/{client_id}` | клиент по идентификатору (`404`) |
| `PUT` | `/api/clients/{client_id}` | полное обновление данных клиента |
| `PATCH` | `/api/clients/{client_id}` | частичное обновление данных клиента |
| `DELETE` | `/api/clients/{client_id}` | удалить клиента (`204`, его брони удаляются каскадом) |
| `GET` | `/api/clients/{client_id}/bookings` | все бронирования клиента с рассчитанной суммой |

### 8.4 Туры — `/api/tours`

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/api/tours/` | список туров с фильтрами: `country_id`, `min_price`, `max_price`, `search`, `sort` |
| `POST` | `/api/tours/` | создать тур (`201`; `404`, если `country_id` не существует) |
| `GET` | `/api/tours/{tour_id}` | тур по идентификатору (с названием страны в поле `country_name`) |
| `PUT` | `/api/tours/{tour_id}` | полное обновление тура |
| `PATCH` | `/api/tours/{tour_id}` | частичное обновление тура |
| `DELETE` | `/api/tours/{tour_id}` | удалить тур (`204`, брони тура удаляются каскадом) |

Параметр `sort` принимает значения `price`, `-price` (по убыванию), `duration_days`,
`-duration_days`; любое другое значение игнорируется (сортировка по `id`).

### 8.5 Бронирования — `/api/bookings`

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/api/bookings/` | список броней с фильтрами `client_id`, `tour_id`, `status` |
| `POST` | `/api/bookings/` | создать бронь (`201`; `404` — нет клиента/тура, `400` — мест больше `max_seats`) |
| `GET` | `/api/bookings/{booking_id}` | бронирование по идентификатору (с полем `total_price`) |
| `PUT` | `/api/bookings/{booking_id}` | полное обновление брони (клиент, тур, места, статус) |
| `PATCH` | `/api/bookings/{booking_id}` | частичное обновление (например, смена статуса на `cancelled`) |
| `DELETE` | `/api/bookings/{booking_id}` | удалить бронь (`204`) |

### 8.6 Коды ответов

| Код | Когда возвращается |
|---|---|
| `200 OK` | успешный `GET`, `PUT`, `PATCH` |
| `201 Created` | успешный `POST` (создание сущности) |
| `204 No Content` | успешный `DELETE` |
| `400 Bad Request` | бизнес-ошибка: запрошено мест больше, чем `max_seats` тура |
| `404 Not Found` | сущность с указанным `id` не найдена |
| `409 Conflict` | нарушение уникальности (`name`, `iso_code`, `email`, `passport_number`) |
| `422 Unprocessable Entity` | ошибка валидации Pydantic (например, `price <= 0`) |
| `307 Temporary Redirect` | запрос к коллекции без завершающего слеша |

---

## 9. Примеры запросов curl

> В Windows используйте `curl.exe` (а не псевдоним `curl` в PowerShell) и экранируйте
> кавычки по правилам PowerShell, либо выполняйте запросы из Git Bash / WSL.

### 9.1 Создать страну

```bash
curl -X POST http://127.0.0.1:8000/api/countries/ \
  -H "Content-Type: application/json" \
  -d '{
        "name": "Испания",
        "iso_code": "ES",
        "visa_required": true,
        "description": "Барселона и Коста-Брава: море, Гауди и средиземноморская кухня. Нужна шенгенская виза."
      }'
```

Ответ (`201 Created`):

```json
{
  "id": 7,
  "name": "Испания",
  "iso_code": "ES",
  "visa_required": true,
  "description": "Барселона и Коста-Брава: море, Гауди и средиземноморская кухня. Нужна шенгенская виза.",
  "created_at": "2026-12-17T10:55:02.123456"
}
```

### 9.2 Список стран и поиск

```bash
curl http://127.0.0.1:8000/api/countries/
curl "http://127.0.0.1:8000/api/countries/?search=TR"
curl "http://127.0.0.1:8000/api/countries/?search=Египет"
```

### 9.3 Создать тур

```bash
curl -X POST http://127.0.0.1:8000/api/tours/ \
  -H "Content-Type: application/json" \
  -d '{
        "title": "Барселона — Гауди и море",
        "country_id": 7,
        "description": "7 ночей в отеле 4* на первой линии, завтраки, обзорная экскурсия.",
        "price": 124500,
        "duration_days": 7,
        "hotel": "Hotel Sagrada Familia 4*",
        "start_date": "2027-05-12",
        "end_date": "2027-05-18",
        "max_seats": 9
      }'
```

Ответ (`201 Created`):

```json
{
  "id": 11,
  "title": "Барселона — Гауди и море",
  "country_id": 7,
  "description": "7 ночей в отеле 4* на первой линии, завтраки, обзорная экскурсия.",
  "price": 124500.0,
  "duration_days": 7,
  "hotel": "Hotel Sagrada Familia 4*",
  "start_date": "2027-05-12",
  "end_date": "2027-05-18",
  "max_seats": 9,
  "created_at": "2026-12-17T10:56:10.654321",
  "country_name": "Испания"
}
```

### 9.4 Список туров с фильтрами

```bash
# все туры по Турции (country_id=1)
curl "http://127.0.0.1:8000/api/tours/?country_id=1"

# Турция, цена до 70 000 ₽, сортировка по возрастанию цены
curl "http://127.0.0.1:8000/api/tours/?country_id=1&max_price=70000&sort=price"

# дорогие туры от 100 000 ₽, сначала самые длительные
curl "http://127.0.0.1:8000/api/tours/?min_price=100000&sort=-duration_days"

# поиск по названию отеля или тура
curl "http://127.0.0.1:8000/api/tours/?search=Rixos"

# туры конкретной страны через вложенный ресурс
curl "http://127.0.0.1:8000/api/countries/1/tours"
```

Фрагмент ответа на `GET /api/tours/?country_id=1`:

```json
[
  {
    "id": 1,
    "title": "Анталия — всё включено",
    "country_id": 1,
    "description": "7 ночей в отеле 5* на первой линии, питание «ультра всё включено», трансфер и страховка.",
    "price": 89500.0,
    "duration_days": 7,
    "hotel": "Rixos Downtown 5*",
    "start_date": "2026-12-31",
    "end_date": "2027-01-06",
    "max_seats": 12,
    "country_name": "Турция"
  },
  {
    "id": 2,
    "title": "Кемер: море и горы",
    "price": 64900.0,
    "duration_days": 10,
    "country_name": "Турция"
  }
]
```

### 9.5 Создать клиента

```bash
curl -X POST http://127.0.0.1:8000/api/clients/ \
  -H "Content-Type: application/json" \
  -d '{
        "full_name": "Фёдорова Елена Игоревна",
        "email": "elena.fedorova@example.ru",
        "phone": "+7 (921) 300-40-50",
        "passport_number": "4521 123456",
        "birth_date": "1994-07-21"
      }'
```

### 9.6 Создать бронирование

```bash
curl -X POST http://127.0.0.1:8000/api/bookings/ \
  -H "Content-Type: application/json" \
  -d '{"client_id": 8, "tour_id": 11, "seats": 2, "status": "active"}'
```

Ответ (`201 Created`) — стоимость рассчитана автоматически:

```json
{
  "id": 14,
  "client_id": 8,
  "tour_id": 11,
  "seats": 2,
  "status": "active",
  "booking_date": "2026-12-17T10:58:44.112233",
  "total_price": 249000.0
}
```

Проверка бизнес-правила — мест больше, чем есть в туре (`max_seats = 9`):

```bash
curl -i -X POST http://127.0.0.1:8000/api/bookings/ \
  -H "Content-Type: application/json" \
  -d '{"client_id": 8, "tour_id": 11, "seats": 50}'
# HTTP/1.1 400 Bad Request
# {"detail":"Запрошено мест: 50, но у тура id=11 доступно максимум 9"}
```

### 9.7 Фильтры бронирований, обновление и удаление

```bash
# все брони
curl http://127.0.0.1:8000/api/bookings/

# брони клиента №1
curl "http://127.0.0.1:8000/api/bookings/?client_id=1"

# только отменённые брони
curl "http://127.0.0.1:8000/api/bookings/?status=cancelled"

# брони конкретного тура
curl "http://127.0.0.1:8000/api/bookings/?tour_id=2"

# брони клиента через вложенный ресурс
curl "http://127.0.0.1:8000/api/clients/1/bookings"

# отменить бронь (частичное обновление)
curl -X PATCH http://127.0.0.1:8000/api/bookings/14 \
  -H "Content-Type: application/json" -d '{"status": "cancelled"}'

# удалить бронь
curl -i -X DELETE http://127.0.0.1:8000/api/bookings/14   # 204 No Content

# ошибка: несуществующая страна
curl -i http://127.0.0.1:8000/api/countries/9999
# HTTP/1.1 404 Not Found
# {"detail":"Страна с id=9999 не найдена"}
```

### 9.8 Статистика

```bash
curl http://127.0.0.1:8000/api/stats
```

Ответ после запуска `python seed.py` (6 стран, 7 клиентов, 10 туров, 13 броней):

```json
{
  "countries": 6,
  "clients": 7,
  "tours": 10,
  "bookings": 13,
  "avg_tour_price": 100840.0
}
```

---

## 10. Запуск тестов

```bash
pytest -v
```

Ожидаемый результат:

```text
tests/test_smoke.py::test_smoke PASSED                                   [100%]
========================= 1 passed in 1.42s =========================
```

`tests/test_smoke.py` — сценарный smoke-тест (73 проверки), который поднимает приложение через
`TestClient` на **отдельной временной** SQLite-базе (путь передаётся через `DATABASE_URL`,
поэтому рабочий файл `comfort_otdyh.db` не затрагивается) и последовательно проверяет:

- служебные эндпоинты `/`, `/health`, `/api/stats`, OpenAPI-спецификацию и CORS-preflight;
- CRUD стран и клиентов, поиск по ISO-коду и кириллице, `404` и `409`;
- создание туров, `country_name` и тип `price` в ответе, `404` при несуществующей стране;
- создание броней, расчёт `total_price = seats × price`, `400` при превышении `max_seats`;
- фильтры броней по клиенту, туру и статусу, вложенные ресурсы `/clients/{id}/bookings`;
- каскадное удаление (страна → туры → брони) и обнуление статистики.

Подробный вывод с перечнем всех эндпоинтов можно увидеть так:

```bash
pytest -v -s
# ... в конце: total endpoints: 29 / ALL CHECKS PASSED: 73
```

---

## 11. Проверка вручную (чек-лист)

```bash
python seed.py                     # 6 стран, 10 туров, 7 клиентов, 13 броней
uvicorn app.main:app --port 8000 &  # запуск сервера
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/stats
curl "http://127.0.0.1:8000/api/tours/?country_id=1"
pytest -v
```

---

## 12. Возможное развитие

Проект сознательно сделан компактным учебным ядром. Ниже — направления, которые логично
реализовать на следующих этапах, когда компания начнёт расширяться.

| Направление | Что делать | Зачем компании |
|---|---|---|
| **Аутентификация и авторизация** | подключить `OAuth2PasswordBearer` + JWT (`python-jose`, `passlib[bcrypt]`), таблица `users`, эндпоинты `/api/auth/register`, `/api/auth/login`; защитить изменяющие запросы зависимостью `get_current_user` | доступ к API только после входа, персональные данные клиентов не видны посторонним |
| **Роли пользователей** | роли `admin` / `manager` / `client`: менеджер управляет турами и бронями, клиент видит только свои брони | разграничение прав между сотрудниками и клиентами |
| **Миграции Alembic** | `alembic init migrations`, автогенерация ревизий, отказ от `init_db()` в пользу `alembic upgrade head` | безопасное изменение схемы БД без потери данных |
| **Веб-интерфейс** | Jinja2 + HTMX или SPA на React/Vue поверх существующего API; страницы «Туры», «Клиенты», «Брони», дашборд | менеджерам удобнее работать в браузере, чем в Swagger |
| **Отчёты и аналитика** | отдельный роутер `/api/reports`: выручка по странам и месяцам, загрузка туров (проданные/свободные места), конверсия, выгрузка в Excel (openpyxl) и PDF | руководство видит реальные показатели бизнеса |
| **Платёжная система** | интеграция ЮKassa/CloudPayments/Stripe: таблица `payments`, поля `payment_status`, `paid_at`, вебхуки об оплате, статус брони `pending_payment` | онлайн-оплата туров и подтверждение броней без ручной работы |
| **Уведомления** | отправка e-mail/SMS при создании и отмене брони (SMTP, Celery/BackgroundTasks) | клиент сразу получает подтверждение и напоминание |
| **Бизнес-правила на уровне БД** | `CHECK (seats > 0)`, `CHECK (status IN (...))`, `CHECK (price > 0)`, `CHECK (end_date >= start_date)`; контроль суммарного числа мест по туру, «овербукинг» | данные остаются корректными даже при записи в обход API |
| **Пагинация и кеширование** | параметры `limit`/`offset` в списковых эндпоинтах, `response_model` со счётчиком `total`, кеш Redis для каталога туров | списки не «разъедутся» при росте базы |
| **Контейнеризация и CI** | `Dockerfile`, `docker-compose.yml` (api + postgres), GitHub Actions: линтер (`ruff`), `pytest`, сборка образа | быстрый и одинаковый запуск на всех машинах, контроль качества |
| **Наблюдаемость** | структурные логи, `/metrics` для Prometheus, обработка исключений единым обработчиком, Sentry | быстрая диагностика ошибок в эксплуатации |
| **Аудит** | таблица `audit_log`: кто и когда менял тур или бронь | прозрачность действий менеджеров |
| **Документация** | экспорт OpenAPI-схемы, описание в `docs/`, диаграммы последовательностей для ключевых сценариев | упрощает передачу проекта и защиту практики |

---

## 13. Возможные проблемы

| Симптом | Причина | Решение |
|---|---|---|
| `no such table: countries` | приложение запущено без БД | выполнить `python seed.py` (он вызовет `init_db()`) или просто перезапустить сервер — таблицы создаются при старте |
| `sqlite3.OperationalError: unable to open database file` | запуск из папки без прав на запись / неверный `DATABASE_URL` | запускать из корня проекта, проверить переменную окружения |
| `[Errno 98] Address already in use` | порт 8000 занят | указать другой порт: `uvicorn app.main:app --port 8080` |
| `307 Temporary Redirect` в ответе | запрос к коллекции без завершающего слеша | указать слеш: `/api/tours/?country_id=1`, либо `curl -L` |
| `409 Conflict` при `POST` | дубликат `name`/`iso_code`/`email`/`passport_number` | изменить значения или обновить существующую запись через `PATCH` |
| `ModuleNotFoundError: No module named 'app'` | запуск не из корня проекта | перейти в папку `comfort_otdyh` или добавить её в `PYTHONPATH` |

---

## Лицензия и назначение

Проект создан в учебных целях в рамках учебной практики и не предназначен для
промышленной эксплуатации без доработок из раздела «Возможное развитие».
