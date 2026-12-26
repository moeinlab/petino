from datetime import datetime
from zoneinfo import ZoneInfo
import pytest

def iso(dt: datetime) -> str:
    return dt.isoformat()


def create_business(client, payload, headers=None):
    response = client.post("/businesses", json=payload, headers=headers)
    if response.status_code == 201 and payload["business_type"] != "boarding":
        business_id = response.json()["id"]
        client.put(
            f"/businesses/{business_id}/working-hours",
            json=[
                {"weekday": weekday, "open_time": "08:00:00", "close_time": "18:00:00"}
                for weekday in range(7)
            ],
            headers=headers,
        )
    return response


def test_add_booking(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    r = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    assert r.status_code == 201
    assert r.json()["pet_id"] == 1

def test_list_bookings_empty(auth_client):
    r = auth_client.get("/bookings")
    assert r.status_code == 200
    data= r.json()
    assert data["total"] == 0
    assert data["items"] == []

def test_list_bookings_only_own(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/pets", json={"name": "panbe", "species": "cat", "breed": "persian", "age": 4}, headers={"current-user-name": "sara"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 2, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 29, 15, 30, tzinfo=ZoneInfo("Asia/Tehran")))}, headers={"current-user-name": "sara"})

    r = auth_client.get("/bookings", headers={"current-user-name": "ali"})
    data = r.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    print(data)

    r = auth_client.get("/bookings", headers={"current-user-name": "sara"})
    data = r.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    print(data)

def test_list_bookings_provider_scope(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"}, headers={"current-user-name": "ali"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "haircut", "price": 100000, "duration_minutes": 60}, headers={"current-user-name": "ali"})

    create_business(auth_client, {"business_name": "sarapet", "business_type": "grooming", "address": "tehran", "phone": "09120000002"}, headers={"current-user-name": "sara"})
    auth_client.patch("/businesses/2/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "nails", "price": 50000, "duration_minutes": 30}, headers={"current-user-name": "sara"})

    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5}, headers={"current-user-name": "sara"})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))}, headers={"current-user-name": "sara"})

    r = auth_client.get("/bookings", headers={"current-user-name": "ali"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert len(r.json()["items"]) == 1

    r = auth_client.get("/bookings", headers={"current-user-name": "sara"})
    assert r.json()["total"] == 0
    assert len(r.json()["items"]) == 0


def test_list_bookings_admin_scope(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"}, headers={"current-user-name": "ali"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "haircut", "price": 100000, "duration_minutes": 60}, headers={"current-user-name": "ali"})

    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5}, headers={"current-user-name": "sara"})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))}, headers={"current-user-name": "sara"})

    r = auth_client.get("/bookings", headers={"current-user-name": "admin"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert len(r.json()["items"]) == 1
    
def test_get_booking_not_found(auth_client):
    r = auth_client.get("/bookings/999")
    assert r.status_code == 404

def test_get_booking_not_owner(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.get("/bookings/1", headers={"current-user-name": "sara"})
    assert r.status_code == 403

# def test_delete_booking(auth_client):
#     create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
#     auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
#     auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
#     auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

#     auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
#     r = auth_client.delete(f"/bookings/1")
#     assert r.status_code == 204
#     r = auth_client.get("/bookings/1")
#     assert r.status_code == 404

# def test_admin_can_delete_any_booking(auth_client):
#     create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
#     auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
#     auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
#     auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

#     auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
#     r = auth_client.delete("/bookings/1", headers={"current-user-name": "admin"})
#     assert r.status_code == 204

def test_change_booking_status(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.patch("/bookings/1/status/confirmed", headers={"current-user-name": "admin"})
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "confirmed"

def test_list_bookings_order_desc(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 3 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=10&offset=0", headers={"current-user-name": "ali"})
    data = r.json()
    assert data["items"][0]["id"] == 3 and data["items"][1]["id"] == 2 and data["items"][2]["id"] == 1

def test_list_bookings_max_3_result(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 5 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 2, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 3, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=3&offset=0", headers={"current-user-name": "ali"})
    data = r.json()
    assert len(data["items"]) == 3
    assert data["total"] == 5

def test_list_bookings_next_page(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 6 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 2, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 3, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 4, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=3&offset=3", headers={"current-user-name": "ali"})
    data = r.json()
    assert data["items"][0]["id"] == 3 and data["items"][1]["id"] == 2 and data["items"][2]["id"] == 1
    assert data["total"] == 6

def test_list_bookings_status_filter_and_total(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.patch("/bookings/3/status/confirmed", headers={"current-user-name": "admin"})

    response = auth_client.get("/bookings?status=confirmed&limit=1&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "confirmed"

    response = auth_client.get("/bookings?status=pending&limit=1&offset=0")
    data = response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 1
    assert data["items"][0]["status"] == "pending"


def test_list_bookings_invalid_status(auth_client):
    response = auth_client.get("/bookings?status=finished")
    assert response.status_code == 422


def test_list_bookings_limit_less_than_0(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 3 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=-1&offset=0", headers={"current-user-name": "ali"})
    assert r.status_code == 422

def test_list_bookings_offset_less_than_0(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 3 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=10&offset=-1", headers={"current-user-name": "ali"})
    assert r.status_code == 422

def test_list_bookings_limit_more_than_100(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 3 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=101&offset=0", headers={"current-user-name": "ali"})
    assert r.status_code == 422

    # ------------------------------------------------------------------------------------------------

def test_bookings_same_time(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    assert r.status_code == 409

def test_new_appointment_fields_calculate_end_at(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 45})

    r = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T10:00:00+03:30"},
    )
    assert r.status_code == 201
    assert r.json()["start_at"].startswith("2026-12-21T10:00:00")
    assert r.json()["end_at"].startswith("2026-12-21T10:45:00")


def test_boarding_booking_uses_inclusive_date_fields(auth_client):
    create_business(auth_client, {"business_name": "boarding", "business_type": "boarding", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "vip room", "price": 100000, "duration_minutes": 1440})

    for day in ("2026-12-10", "2026-12-11", "2026-12-12"):
        capacity_response = auth_client.put(
            f"/services/1/daily-capacities/{day}", json={"capacity": 1}
        )
        assert capacity_response.status_code == 200

    r = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "check_in_date": "2026-12-10", "check_out_date": "2026-12-12"},
    )
    assert r.status_code == 201
    assert r.json()["check_in_date"] == "2026-12-10"
    assert r.json()["check_out_date"] == "2026-12-12"
    assert r.json()["start_at"] is None
    assert r.json()["end_at"] is None


def test_appointment_rejects_closed_day_and_outside_hours(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.put("/businesses/1/working-hours", json=[{"weekday": 0, "open_time": "09:00:00", "close_time": "17:00:00"}])
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 60})

    closed_day = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-22T10:00:00+03:30"})
    outside_hours = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T17:00:00+03:30"})
    assert closed_day.status_code == 409
    assert outside_hours.status_code == 409


def test_daycare_slots_are_dynamic_and_capacity_limited(auth_client):
    create_business(auth_client, {"business_name": "daycare", "business_type": "daycare", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "day stay", "price": 50000, "duration_minutes": 120, "capacity_per_slot": 1})

    first = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T08:00:00+03:30"})
    full_slot = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T08:00:00+03:30"})
    misaligned = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T09:00:00+03:30"})
    next_slot = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T10:00:00+03:30"})
    assert first.status_code == 201
    assert full_slot.status_code == 409
    assert misaligned.status_code == 409
    assert next_slot.status_code == 201


def test_boarding_capacity_is_enforced_for_every_inclusive_date(auth_client):
    create_business(auth_client, {"business_name": "boarding", "business_type": "boarding", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "room", "price": 100000, "duration_minutes": 1440})
    for day in ("2026-12-10", "2026-12-11", "2026-12-12"):
        auth_client.put(f"/services/1/daily-capacities/{day}", json={"capacity": 1})

    first = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "check_in_date": "2026-12-10", "check_out_date": "2026-12-12"})
    second = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "check_in_date": "2026-12-12", "check_out_date": "2026-12-12"})
    assert first.status_code == 201
    assert second.status_code == 409


def test_cancelled_booking_releases_appointment_time(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 60})
    payload = {"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T10:00:00+03:30"}
    first = auth_client.post("/bookings", json=payload)
    assert first.status_code == 201
    cancelled = auth_client.patch("/bookings/1/status/cancelled", headers={"current-user-name": "admin"})
    assert cancelled.status_code == 200
    second = auth_client.post("/bookings", json=payload)
    assert second.status_code == 201


def test_boarding_booking_cancelling_releases_capacity(auth_client):
    create_business(auth_client, {"business_name": "boarding", "business_type": "boarding", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "vip room", "price": 100000, "duration_minutes": 1440})

    for day in ("2026-12-10", "2026-12-11", "2026-12-12"):
        capacity_response = auth_client.put(
            f"/services/1/daily-capacities/{day}", json={"capacity": 1}
        )
        assert capacity_response.status_code == 200

    r = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "check_in_date": "2026-12-10", "check_out_date": "2026-12-12"},
    )
    cancelled = auth_client.patch("/bookings/1/status/cancelled", headers={"current-user-name":"admin"})
    assert cancelled.status_code == 200
    r = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "check_in_date": "2026-12-10", "check_out_date": "2026-12-12"},
    )
    assert r.status_code == 201

def test_booking_is_rejected_when_service_is_unavailable_on_that_date(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 60})

    disabled = auth_client.put("/services/1/unavailable-dates/2026-12-21")
    assert disabled.status_code == 200

    booking = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T10:00:00+03:30"},
    )
    assert booking.status_code == 409
    assert booking.json()["detail"] == "This service is unavailable on the selected date"


def test_daycare_service_can_be_disabled_for_one_date_only(auth_client):
    create_business(auth_client, {"business_name": "daycare", "business_type": "daycare", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "day stay", "price": 50000, "duration_minutes": 120, "capacity_per_slot": 2})

    disabled = auth_client.put("/services/1/unavailable-dates/2026-12-21")
    assert disabled.status_code == 200

    blocked = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-21T08:00:00+03:30"},
    )
    allowed_other_day = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": "2026-12-22T08:00:00+03:30"},
    )
    assert blocked.status_code == 409
    assert allowed_other_day.status_code == 201



@pytest.mark.parametrize(
    "initial_status,new_status,expected_status_code",
    [
        # Pending
        ("pending", "confirmed", 200),
        ("pending", "cancelled", 200),
        ("pending", "pending", 200),
        ("pending", "done", 409),

        # Confirmed
        ("confirmed", "done", 200),
        ("confirmed", "cancelled", 200),
        ("confirmed", "confirmed", 200),
        ("confirmed", "pending", 409),

        # Cancelled is final
        ("cancelled", "cancelled", 200),
        ("cancelled", "pending", 409),
        ("cancelled", "confirmed", 409),
        ("cancelled", "done", 409),

        # Done is final
        ("done", "done", 200),
        ("done", "pending", 409),
        ("done", "confirmed", 409),
        ("done", "cancelled", 409),
    ],
)
def test_booking_status_transitions(
    auth_client,
    initial_status,
    new_status,
    expected_status_code,
):
    business = create_business(
        auth_client,
        {
            "business_name": "clinic",
            "business_type": "vet",
            "address": "tehran",
            "phone": "09120000001",
        },
    )
    business_id = business.json()["id"]

    auth_client.patch(
        f"/businesses/{business_id}/status/True",
        headers={"current-user-name": "admin"},
    )

    pet = auth_client.post(
        "/pets",
        json={
            "name": "jessy",
            "species": "cat",
            "breed": "persian",
            "age": 5,
        },
    )

    service = auth_client.post(
        "/services",
        json={
            "name": "checkup",
            "price": 50000,
            "duration_minutes": 60,
        },
    )

    booking = auth_client.post(
        "/bookings",
        json={
            "pet_id": pet.json()["id"],
            "service_id": service.json()["id"],
            "start_at": "2026-12-28T10:00:00+03:30",
        },
    )

    booking_id = booking.json()["id"]

    # Prepare the requested initial status using valid transitions.
    if initial_status == "confirmed":
        response = auth_client.patch(
            f"/bookings/{booking_id}/status/confirmed",
            headers={"current-user-name": "admin"},
        )
        assert response.status_code == 200

    elif initial_status == "cancelled":
        response = auth_client.patch(
            f"/bookings/{booking_id}/status/cancelled",
            headers={"current-user-name": "admin"},
        )
        assert response.status_code == 200

    elif initial_status == "done":
        response = auth_client.patch(
            f"/bookings/{booking_id}/status/confirmed",
            headers={"current-user-name": "admin"},
        )
        assert response.status_code == 200

        response = auth_client.patch(
            f"/bookings/{booking_id}/status/done",
            headers={"current-user-name": "admin"},
        )
        assert response.status_code == 200

    response = auth_client.patch(
        f"/bookings/{booking_id}/status/{new_status}",
        headers={"current-user-name": "admin"},
    )

    assert response.status_code == expected_status_code

    if expected_status_code == 200:
        assert response.json()["status"] == initial_status if new_status == initial_status else new_status
    else:
        assert response.json()["detail"] == (
            f"Invalid booking status transition: {initial_status} -> {new_status}"
        )

