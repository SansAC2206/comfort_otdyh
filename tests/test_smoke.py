"""Smoke-тест API «КомфортОтдых» на временной SQLite-базе (TestClient)."""

import os
import sys
import tempfile

sys.path.insert(0, os.getcwd())

TMP_DIR = tempfile.mkdtemp(prefix="comfort_smoke_")
DB_PATH = os.path.join(TMP_DIR, "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH}"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

PASSED = 0


def check(cond, label, extra=""):
    global PASSED
    assert cond, f"FAILED: {label} {extra}"
    PASSED += 1
    print(f"  ok  {label}")


def run_smoke() -> None:
    """Прогоняет все проверки API на временной SQLite-базе."""
    with TestClient(app) as c:
        print("== root / health ==")
        r = c.get("/")
        check(r.status_code == 200 and r.json()["docs"] == "/docs", "GET / -> info", r.text)
        check(c.get("/health").json() == {"status": "ok"}, "GET /health")

        print("== countries ==")
        r = c.post("/api/countries/", json={
            "name": "Турция", "iso_code": "TR", "visa_required": False, "description": "Море и солнце"
        })
        check(r.status_code == 201, "POST /api/countries/ -> 201", r.text)
        tr = r.json()
        country_id = tr["id"]
        print("      country:", tr)

        r = c.post("/api/countries/", json={"name": "Турция", "iso_code": "TR"})
        check(r.status_code == 409, "POST duplicate country -> 409", r.text)
        print("      409 detail:", r.json())

        r = c.post("/api/countries/", json={"name": "Египет", "iso_code": "EG"})
        check(r.status_code == 201, "POST second country -> 201", r.text)
        eg_id = r.json()["id"]

        r = c.get("/api/countries/")
        check(r.status_code == 200 and len(r.json()) == 2, "GET /api/countries/ list", r.text)
        r = c.get("/api/countries/", params={"search": "TR"})
        check(r.status_code == 200 and [x["iso_code"] for x in r.json()] == ["TR"], "search=T R", r.text)
        r = c.get("/api/countries/", params={"search": "Егип"})
        check(r.status_code == 200 and len(r.json()) == 1, "search=Егип (substring, Cyrillic)", r.text)
        r = c.get("/api/countries/", params={"search": "eg"})
        check(r.status_code == 200 and len(r.json()) == 1, "search=eg (iso, ASCII case-insensitive)", r.text)

        r = c.get(f"/api/countries/{country_id}")
        check(r.status_code == 200 and r.json()["name"] == "Турция", "GET /api/countries/{id}")
        r = c.get("/api/countries/9999")
        check(r.status_code == 404, "GET missing country -> 404", r.text)
        print("      404 detail:", r.json())

        r = c.patch(f"/api/countries/{country_id}", json={"description": "Анталья, всё включено"})
        check(r.status_code == 200 and r.json()["description"] == "Анталья, всё включено", "PATCH country", r.text)
        r = c.put(f"/api/countries/{eg_id}", json={"name": "Египет", "iso_code": "EG", "visa_required": True})
        check(r.status_code == 200 and r.json()["visa_required"] is True, "PUT country", r.text)
        r = c.patch(f"/api/countries/{eg_id}", json={"iso_code": "TR"})
        check(r.status_code == 409, "PATCH duplicate iso_code -> 409", r.text)

        print("== tours ==")
        r = c.post("/api/tours/", json={
            "title": "Анталья All Inclusive", "country_id": country_id, "price": 85000.5,
            "duration_days": 7, "hotel": "Rixos 5*", "max_seats": 5,
        })
        check(r.status_code == 201, "POST /api/tours/ -> 201", r.text)
        tour1 = r.json()
        print("      tour:", tour1)
        check(tour1["country_name"] == "Турция" and isinstance(tour1["price"], float), "TourOut country_name/price")

        r = c.post("/api/tours/", json={
            "title": "Хургада бюджет", "country_id": eg_id, "price": 40000,
            "duration_days": 10, "hotel": "Sunrise 4*", "max_seats": 3,
        })
        check(r.status_code == 201, "POST second tour -> 201", r.text)
        tour2 = r.json()

        r = c.post("/api/tours/", json={"title": "Призрак", "country_id": 9999, "price": 1000, "duration_days": 3})
        check(r.status_code == 404, "POST tour with missing country -> 404", r.text)

        r = c.get("/api/tours/")
        check(r.status_code == 200 and len(r.json()) == 2, "GET /api/tours/ list")
        r = c.get("/api/tours/", params={"country_id": country_id})
        check(len(r.json()) == 1 and r.json()[0]["id"] == tour1["id"], "filter country_id")
        r = c.get("/api/tours/", params={"min_price": 50000})
        check(len(r.json()) == 1 and r.json()[0]["id"] == tour1["id"], "filter min_price")
        r = c.get("/api/tours/", params={"max_price": 50000})
        check(len(r.json()) == 1 and r.json()[0]["id"] == tour2["id"], "filter max_price")
        r = c.get("/api/tours/", params={"search": "риксос"})
        check(len(r.json()) == 0, "search by hotel (no match)")
        r = c.get("/api/tours/", params={"search": "rixos"})
        check(len(r.json()) == 1, "search by hotel (match)")
        r = c.get("/api/tours/", params={"search": "Хургада"})
        check(len(r.json()) == 1, "search by title")
        r = c.get("/api/tours/", params={"sort": "price"})
        check([x["id"] for x in r.json()] == [tour2["id"], tour1["id"]], "sort=price", r.text)
        r = c.get("/api/tours/", params={"sort": "-price"})
        check([x["id"] for x in r.json()] == [tour1["id"], tour2["id"]], "sort=-price")
        r = c.get("/api/tours/", params={"sort": "duration_days"})
        check([x["id"] for x in r.json()] == [tour1["id"], tour2["id"]], "sort=duration_days")
        r = c.get("/api/tours/", params={"sort": "-duration_days"})
        check([x["id"] for x in r.json()] == [tour2["id"], tour1["id"]], "sort=-duration_days")
        r = c.get("/api/tours/", params={"sort": "bogus"})
        check([x["id"] for x in r.json()] == [tour1["id"], tour2["id"]], "sort=bogus -> default by id")

        r = c.patch(f"/api/tours/{tour2['id']}", json={"hotel": "Sunrise 5*"})
        check(r.status_code == 200 and r.json()["hotel"] == "Sunrise 5*", "PATCH tour", r.text)
        r = c.put(f"/api/tours/{tour2['id']}", json={
            "title": "Хургада", "country_id": eg_id, "price": 42000, "duration_days": 10, "max_seats": 3,
        })
        check(r.status_code == 200 and r.json()["price"] == 42000.0, "PUT tour", r.text)
        r = c.patch(f"/api/tours/{tour2['id']}", json={"country_id": 9999})
        check(r.status_code == 404, "PATCH tour with missing country -> 404", r.text)

        r = c.get(f"/api/countries/{country_id}/tours")
        check(r.status_code == 200 and [t["id"] for t in r.json()] == [tour1["id"]], "GET /api/countries/{id}/tours")
        r = c.get("/api/countries/9999/tours")
        check(r.status_code == 404, "GET missing country tours -> 404")

        print("== clients ==")
        r = c.post("/api/clients/", json={
            "full_name": "Иванов Иван Иванович", "email": "ivanov@example.com",
            "phone": "+79990001122", "passport_number": "4500 123456", "birth_date": "1990-05-17",
        })
        check(r.status_code == 201, "POST /api/clients/ -> 201", r.text)
        client1 = r.json()
        print("      client:", client1)
        r = c.post("/api/clients/", json={"full_name": "Дубль", "email": "ivanov@example.com"})
        check(r.status_code == 409, "POST duplicate email -> 409", r.text)
        print("      409 detail:", r.json())

        r = c.post("/api/clients/", json={"full_name": "Петрова Анна", "email": "anna@example.com"})
        check(r.status_code == 201, "POST second client -> 201")
        client2 = r.json()

        r = c.get("/api/clients/", params={"search": "Петрова"})
        check(len(r.json()) == 1 and r.json()[0]["id"] == client2["id"], "client search by full_name")
        r = c.get("/api/clients/", params={"search": "ivanov@"})
        check(len(r.json()) == 1, "client search by email")
        r = c.get("/api/clients/9999")
        check(r.status_code == 404, "GET missing client -> 404")
        r = c.patch(f"/api/clients/{client2['id']}", json={"phone": "+79995554433"})
        check(r.status_code == 200 and r.json()["phone"] == "+79995554433", "PATCH client", r.text)
        r = c.put(f"/api/clients/{client2['id']}", json={
            "full_name": "Петрова Анна Сергеевна", "email": "anna@example.com", "phone": "+79995554433"
        })
        check(r.status_code == 200 and r.json()["full_name"] == "Петрова Анна Сергеевна", "PUT client", r.text)
        r = c.patch(f"/api/clients/{client2['id']}", json={"email": "ivanov@example.com"})
        check(r.status_code == 409, "PATCH duplicate email -> 409", r.text)

        print("== bookings ==")
        r = c.post("/api/bookings/", json={"client_id": client1["id"], "tour_id": tour1["id"], "seats": 2, "status": "active"})
        check(r.status_code == 201, "POST /api/bookings/ -> 201", r.text)
        b1 = r.json()
        print("      booking:", b1)
        check(abs(b1["total_price"] - 2 * tour1["price"]) < 0.01, "BookingOut total_price = seats*price")

        r = c.post("/api/bookings/", json={"client_id": client2["id"], "tour_id": tour2["id"], "seats": 1})
        check(r.status_code == 201, "POST second booking -> 201")
        b2 = r.json()

        r = c.post("/api/bookings/", json={"client_id": 9999, "tour_id": tour1["id"]})
        check(r.status_code == 404, "POST booking missing client -> 404", r.text)
        r = c.post("/api/bookings/", json={"client_id": client1["id"], "tour_id": 9999})
        check(r.status_code == 404, "POST booking missing tour -> 404", r.text)
        r = c.post("/api/bookings/", json={"client_id": client1["id"], "tour_id": tour1["id"], "seats": 99})
        check(r.status_code == 400, "POST seats > max_seats -> 400", r.text)
        print("      400 detail:", r.json())

        r = c.get("/api/bookings/")
        check(r.status_code == 200 and len(r.json()) == 2, "GET /api/bookings/ list")
        r = c.get("/api/bookings/", params={"client_id": client1["id"]})
        check(len(r.json()) == 1, "filter client_id")
        r = c.get("/api/bookings/", params={"tour_id": tour2["id"]})
        check(len(r.json()) == 1, "filter tour_id")
        r = c.get("/api/bookings/", params={"status": "cancelled"})
        check(len(r.json()) == 0, "filter status=cancelled")
        r = c.patch(f"/api/bookings/{b1['id']}", json={"status": "cancelled"})
        check(r.status_code == 200 and r.json()["status"] == "cancelled", "PATCH booking", r.text)
        r = c.get("/api/bookings/", params={"status": "cancelled"})
        check(len(r.json()) == 1, "filter status=cancelled after patch")
        r = c.put(f"/api/bookings/{b1['id']}", json={"client_id": client1["id"], "tour_id": tour1["id"], "seats": 3, "status": "active"})
        check(r.status_code == 200 and r.json()["seats"] == 3, "PUT booking", r.text)
        r = c.patch(f"/api/bookings/{b1['id']}", json={"seats": 50})
        check(r.status_code == 400, "PATCH booking seats > max_seats -> 400", r.text)
        r = c.get(f"/api/clients/{client1['id']}/bookings")
        check(r.status_code == 200 and len(r.json()) == 1 and r.json()[0]["total_price"] is not None, "GET /api/clients/{id}/bookings")
        r = c.get("/api/clients/9999/bookings")
        check(r.status_code == 404, "GET missing client bookings -> 404")
        r = c.get("/api/bookings/9999")
        check(r.status_code == 404, "GET missing booking -> 404")

        print("== stats ==")
        r = c.get("/api/stats")
        check(r.status_code == 200, "GET /api/stats", r.text)
        st = r.json()
        print("      stats:", st)
        check(st["countries"] == 2 and st["clients"] == 2 and st["tours"] == 2 and st["bookings"] == 2, "stats counts")
        check(abs(st["avg_tour_price"] - (85000.5 + 42000) / 2) < 0.01, "stats avg_tour_price")

        print("== deletes / cascade ==")
        r = c.delete(f"/api/bookings/{b2['id']}")
        check(r.status_code == 204, "DELETE booking -> 204", r.text)
        r = c.delete(f"/api/tours/{tour2['id']}")
        check(r.status_code == 204, "DELETE tour -> 204", r.text)
        r = c.delete(f"/api/clients/{client2['id']}")
        check(r.status_code == 204, "DELETE client -> 204", r.text)
        r = c.delete(f"/api/countries/{country_id}")
        check(r.status_code == 204, "DELETE country -> 204", r.text)
        r = c.get(f"/api/bookings/{b1['id']}")
        check(r.status_code == 404, "booking cascaded with country->tour", r.text)
        r = c.get("/api/countries/")
        check(len(r.json()) == 1, "only Египет left")
        r = c.get("/api/stats")
        check(r.json()["tours"] == 0 and r.json()["bookings"] == 0 and r.json()["avg_tour_price"] == 0.0, "stats after cascade", r.text)
        print("      stats after cascade:", r.json())
        r = c.delete("/api/countries/9999")
        check(r.status_code == 404, "DELETE missing country -> 404")

        print("== openapi ==")
        spec = c.get("/openapi.json").json()
        routes = sorted(
            (method.upper(), path)
            for path, ops in spec["paths"].items()
            for method in ops
            if method in {"get", "post", "put", "patch", "delete"}
        )
        for m, p in routes:
            print(f"      {m:6} {p}")
        print(f"      total endpoints: {len(routes)}")
        c.get("/api/stats", headers={"Origin": "http://example.com"})
        cors = c.options("/api/countries/", headers={"Origin": "http://example.com", "Access-Control-Request-Method": "POST"})
        check(cors.headers.get("access-control-allow-origin") == "*", "CORS preflight allows any origin", str(cors.headers))

    print(f"\nALL CHECKS PASSED: {PASSED}")


def test_smoke() -> None:
    run_smoke()


if __name__ == "__main__":
    run_smoke()
