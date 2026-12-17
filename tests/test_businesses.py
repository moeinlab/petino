def test_add_business(auth_client):
    r = auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    assert r.status_code == 201
    assert r.json()["id"] == 1
    assert r.json()["business_name"] == "amirpet"

def test_list_businesses_not_admin(auth_client):
    r = auth_client.get("/businesses")
    assert r.status_code == 200


def test_list_businesses_empty(auth_client):
    r = auth_client.get("/businesses", headers = {"current-user-name":"admin"})
    assert r.status_code == 200
    data= r.json()
    assert len(data) == 0

def test_get_business_not_found(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/businesses/999")
    assert r.status_code == 404

def test_get_business_not_owner(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/businesses", json={"business_name": "sarapet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"}, headers={"current-user-name": "sara"})
    r = auth_client.get("/businesses/1", headers={"current-user-name": "sara"})
    assert r.status_code == 200

def test_get_business_with_id(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/businesses/1")
    assert r.status_code == 200
    data = r.json()
    assert data["business_name"] == "amirpet"

def test_update_business_name(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.put("/businesses/1", json={"business_name": "alipet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    assert r.status_code == 200
    data= r.json()
    assert data["business_name"] == "alipet"

# def test_delete_business(auth_client):
#     auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
#     r=auth_client.get("/users/me")
#     data= r.json()
#     assert data["role"] == "provider"
#     r = auth_client.delete(f"/businesses/1")
#     assert r.status_code == 204
#     r=auth_client.get("/users/me")
#     data= r.json()
#     assert data["role"] == "owner"
#     r = auth_client.get("/businesses/1", headers={"current-user-name":"admin"})
#     assert r.status_code == 404

# def test_admin_can_delete_any_business(auth_client):
#     auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
#     r = auth_client.delete("/businesses/1", headers={"current-user-name": "admin"})
#     assert r.status_code == 204
#     print(r.status_code)

def test_admin_can_change_business_status(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    assert r.status_code == 200
    data = r.json()
    assert data["is_verified"] == True

def test_set_business_working_hours(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"})
    r = auth_client.put(
        "/businesses/1/working-hours",
        json=[
            {"weekday": 0, "open_time": "08:00:00", "close_time": "18:00:00"},
            {"weekday": 1, "open_time": "09:00:00", "close_time": "17:00:00"},
        ],
    )
    assert r.status_code == 200
    assert len(r.json()) == 2
    assert r.json()[0]["weekday"] == 0


def test_working_hours_reject_duplicate_weekday(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"})
    r = auth_client.put(
        "/businesses/1/working-hours",
        json=[
            {"weekday": 0, "open_time": "08:00:00", "close_time": "12:00:00"},
            {"weekday": 0, "open_time": "13:00:00", "close_time": "18:00:00"},
        ],
    )
    assert r.status_code == 422


def test_working_hours_reject_invalid_range(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooming", "address": "tehran", "phone": "09120000001"})
    r = auth_client.put(
        "/businesses/1/working-hours",
        json=[{"weekday": 0, "open_time": "18:00:00", "close_time": "08:00:00"}],
    )
    assert r.status_code == 422


def test_cannot_close_weekday_with_active_appointment(auth_client):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    auth_client.post("/businesses", json={"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.put(
        "/businesses/1/working-hours",
        json=[{"weekday": weekday, "open_time": "08:00:00", "close_time": "18:00:00"} for weekday in range(7)],
    )
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 60})
    auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": datetime(2026, 12, 21, 10, 0, tzinfo=ZoneInfo("Asia/Tehran")).isoformat()},
    )

    r = auth_client.put(
        "/businesses/1/working-hours",
        json=[{"weekday": 1, "open_time": "08:00:00", "close_time": "18:00:00"}],
    )
    assert r.status_code == 409
