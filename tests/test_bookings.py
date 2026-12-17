from datetime import datetime
from zoneinfo import ZoneInfo

def iso(dt: datetime) -> str:
    return dt.isoformat()


def test_add_booking(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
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
    assert len(data) == 0

def test_list_bookings_only_own(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/pets", json={"name": "panbe", "species": "cat", "breed": "persian", "age": 4}, headers={"current-user-name": "sara"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 2, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 29, 15, 30, tzinfo=ZoneInfo("Asia/Tehran")))}, headers={"current-user-name": "sara"})

    r = auth_client.get("/bookings", headers={"current-user-name": "ali"})
    data = r.json()
    assert len(data) == 3
    print(data)

    r = auth_client.get("/bookings", headers={"current-user-name": "sara"})
    data = r.json()
    assert len(data) == 1
    print(data)

def test_list_bookings_provider_scope(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"}, headers={"current-user-name": "ali"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "haircut", "price": 100000, "duration_minutes": 60}, headers={"current-user-name": "ali"})

    auth_client.post("/businesses", json={"business_name": "sarapet", "business_type": "grooming", "address": "tehran", "phone": "09120000002"}, headers={"current-user-name": "sara"})
    auth_client.patch("/businesses/2/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "nails", "price": 50000, "duration_minutes": 30}, headers={"current-user-name": "sara"})

    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5}, headers={"current-user-name": "sara"})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))}, headers={"current-user-name": "sara"})

    r = auth_client.get("/bookings", headers={"current-user-name": "ali"})
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = auth_client.get("/bookings", headers={"current-user-name": "sara"})
    assert len(r.json()) == 0


def test_list_bookings_admin_scope(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"}, headers={"current-user-name": "ali"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "haircut", "price": 100000, "duration_minutes": 60}, headers={"current-user-name": "ali"})

    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5}, headers={"current-user-name": "sara"})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))}, headers={"current-user-name": "sara"})

    r = auth_client.get("/bookings", headers={"current-user-name": "admin"})
    assert r.status_code == 200
    assert len(r.json()) == 1
    
def test_get_booking_not_found(auth_client):
    r = auth_client.get("/bookings/999")
    assert r.status_code == 404

def test_get_booking_not_owner(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.get("/bookings/1", headers={"current-user-name": "sara"})
    assert r.status_code == 403

def test_delete_booking(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.delete(f"/bookings/1")
    assert r.status_code == 204
    r = auth_client.get("/bookings/1")
    assert r.status_code == 404

def test_admin_can_delete_any_booking(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.delete("/bookings/1", headers={"current-user-name": "admin"})
    assert r.status_code == 204

def test_change_booking_status(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.patch("/bookings/1/status/confirmed", headers={"current-user-name": "admin"})
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "confirmed"

def test_list_bookings_order_desc(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    #adding 3 bookings
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 12, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 28, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 12, 1, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})

    r = auth_client.get("/bookings?limit=10&offset=0", headers={"current-user-name": "ali"})
    data = r.json()
    assert data[0]["id"] == 3 and data[1]["id"] == 2 and data[2]["id"] == 1

def test_list_bookings_max_3_result(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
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
    assert len(data) == 3

def test_list_bookings_next_page(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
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
    assert data[0]["id"] == 3 and data[1]["id"] == 2 and data[2]["id"] == 1

def test_list_bookings_limit_less_than_0(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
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
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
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
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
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
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})

    auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    r = auth_client.post("/bookings", json={"pet_id": 1, "service_id": 1, "scheduled_at": iso(datetime(2026, 11, 26, 14, 30, tzinfo=ZoneInfo("Asia/Tehran")))})
    # assert r.status_code == 201
    # assert r.json()["pet_id"] == 1
    print(r.json(), r.status_code)

def test_new_appointment_fields_calculate_end_at(auth_client):
    auth_client.post("/businesses", json={"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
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
    auth_client.post("/businesses", json={"business_name": "boarding", "business_type": "boarding", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "vip room", "price": 100000, "duration_minutes": 1440})

    r = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "check_in_date": "2026-12-10", "check_out_date": "2026-12-12"},
    )
    assert r.status_code == 201
    assert r.json()["check_in_date"] == "2026-12-10"
    assert r.json()["check_out_date"] == "2026-12-12"
    assert r.json()["start_at"] is None
    assert r.json()["end_at"] is None
