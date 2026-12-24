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

def test_add_service(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    assert r.status_code == 201
    assert r.json()["business_id"] == 1
    assert r.json()["name"] == "cutting hair"

def test_list_services_empty(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/services/mine")
    assert r.status_code == 200
    data= r.json()
    assert len(data) == 0


def test_list_services(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    create_business(auth_client, {"business_name": "sarapet", "business_type": "daycare", "address": "moshaver", "phone": "09366145658"}, headers={"current-user-name": "sara"})
    auth_client.patch("/businesses/2/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    auth_client.post("/services", json={"name": "regular room", "price": 10000, "duration_minutes": 60, "capacity_per_slot": 10}, headers={"current-user-name": "sara"})
    auth_client.post("/services", json={"name": "vip room", "price": 15000, "duration_minutes": 60, "capacity_per_slot": 1}, headers={"current-user-name": "sara"})
    r = auth_client.get("/services")   # ← بدون هدر (عمومی)
    data = r.json()
    assert len(data) == 3   # ← همه (عمومی)

def test_get_service_not_found(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/services/999")
    assert r.status_code == 404

def test_get_service_not_owner(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    r = auth_client.get("/services/1", headers={"current-user-name": "sara"})
    assert r.status_code == 404

def test_update_service_name(auth_client):
    create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    r = auth_client.put(f"/services/1", json={"name": "curling hair", "price": 5000, "duration_minutes": 60})
    assert r.status_code == 200
    data= r.json()
    assert data["name"] == "curling hair"

# def test_delete_service(auth_client):
#     create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
#     auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
#     r = auth_client.delete(f"/services/1")
#     assert r.status_code == 204
#     r = auth_client.get("/services/1")
#     assert r.status_code == 404

# def test_admin_can_delete_any_service(auth_client):
#     create_business(auth_client, {"business_name": "amirpet", "business_type": "grooming", "address": "moshaver", "phone": "09362145658"})
#     auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
#     r = auth_client.delete("/services/1", headers={"current-user-name": "admin"})
#     assert r.status_code == 204

def test_daycare_service_accepts_slot_capacity(auth_client):
    create_business(auth_client, {"business_name": "daycare", "business_type": "daycare", "address": "tehran", "phone": "09120000001"})
    r = auth_client.post(
        "/services",
        json={"name": "vip room", "price": 50000, "duration_minutes": 120, "capacity_per_slot": 4},
    )
    assert r.status_code == 201
    assert r.json()["capacity_per_slot"] == 4


def test_non_daycare_service_rejects_slot_capacity(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    r = auth_client.post(
        "/services",
        json={"name": "checkup", "price": 50000, "duration_minutes": 30, "capacity_per_slot": 2},
    )
    assert r.status_code == 422


def test_cannot_change_duration_with_active_booking(auth_client):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 60})
    auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": datetime(2026, 12, 21, 10, 0, tzinfo=ZoneInfo("Asia/Tehran")).isoformat()},
    )

    r = auth_client.put(
        "/services/1",
        json={"name": "checkup", "price": 50000, "duration_minutes": 90},
    )
    assert r.status_code == 409


def test_set_and_list_boarding_daily_capacity(auth_client):
    create_business(auth_client, {"business_name": "boarding", "business_type": "boarding", "address": "tehran", "phone": "09120000001"})
    auth_client.post("/services", json={"name": "vip room", "price": 100000, "duration_minutes": 1440})

    r = auth_client.put("/services/1/daily-capacities/2026-12-10", json={"capacity": 5})
    assert r.status_code == 200
    assert r.json()["capacity"] == 5

    r = auth_client.get("/services/1/daily-capacities")
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["capacity_date"] == "2026-12-10"


def test_service_creation_requires_working_hours_for_appointment_business(auth_client):
    response = auth_client.post(
        "/businesses",
        json={"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"},
    )
    assert response.status_code == 201
    service = auth_client.post(
        "/services", json={"name": "checkup", "price": 50000, "duration_minutes": 30}
    )
    assert service.status_code == 409


def test_service_can_be_disabled_for_a_specific_date_and_reenabled(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 30})

    disabled = auth_client.put("/services/1/unavailable-dates/2026-12-21")
    assert disabled.status_code == 200
    assert disabled.json()["unavailable_date"] == "2026-12-21"

    duplicate = auth_client.put("/services/1/unavailable-dates/2026-12-21")
    assert duplicate.status_code == 200

    enabled = auth_client.delete("/services/1/unavailable-dates/2026-12-21")
    assert enabled.status_code == 204

    missing = auth_client.delete("/services/1/unavailable-dates/2026-12-21")
    assert missing.status_code == 404


def test_cannot_disable_service_date_with_active_booking(auth_client):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 60})
    booking = auth_client.post(
        "/bookings",
        json={"pet_id": 1, "service_id": 1, "start_at": datetime(2026, 12, 21, 10, 0, tzinfo=ZoneInfo("Asia/Tehran")).isoformat()},
    )
    assert booking.status_code == 201

    response = auth_client.put("/services/1/unavailable-dates/2026-12-21")
    assert response.status_code == 409


def test_unavailable_dates_are_not_supported_for_boarding(auth_client):
    create_business(auth_client, {"business_name": "boarding", "business_type": "boarding", "address": "tehran", "phone": "09120000001"})
    auth_client.post("/services", json={"name": "room", "price": 100000, "duration_minutes": 1440})

    response = auth_client.put("/services/1/unavailable-dates/2026-12-21")
    assert response.status_code == 400


def test_only_business_owner_can_manage_unavailable_dates(auth_client):
    create_business(auth_client, {"business_name": "clinic", "business_type": "vet", "address": "tehran", "phone": "09120000001"})
    auth_client.post("/services", json={"name": "checkup", "price": 50000, "duration_minutes": 30})

    response = auth_client.put(
        "/services/1/unavailable-dates/2026-12-21",
        headers={"current-user-name": "sara"},
    )
    assert response.status_code == 403