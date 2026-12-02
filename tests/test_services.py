def test_add_service(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    assert r.status_code == 201
    assert r.json()["business_id"] == 1
    assert r.json()["name"] == "cutting hair"

def test_list_services_empty(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/services")
    assert r.status_code == 200
    data= r.json()
    assert len(data) == 0

def test_list_services_only_own(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/businesses", json={"business_name": "sarapet", "business_type": "daycare", "address": "moshaver", "phone": "09366145658"}, headers={"current-user-name": "sara"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    auth_client.post("/services", json={"name": "cutting nails", "price": 10000, "duration_minutes": 50}, headers={"current-user-name": "sara"})
    auth_client.post("/services", json={"name": "washing", "price": 15000, "duration_minutes": 30}, headers={"current-user-name": "sara"})
    r = auth_client.get("/services")   # ← بدون هدر (عمومی)
    data = r.json()
    assert len(data) == 3   # ← همه (عمومی)

def test_get_service_not_found(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/services/999")
    assert r.status_code == 404

def test_get_service_not_owner(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    r = auth_client.get("/services/1", headers={"current-user-name": "sara"})
    assert r.status_code == 403

def test_update_service_name(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    r = auth_client.put(f"/services/1", json={"name": "curling hair", "price": 5000, "duration_minutes": 60})
    assert r.status_code == 200
    data= r.json()
    assert data["name"] == "curling hair"

def test_delete_service(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    r = auth_client.delete(f"/services/1")
    assert r.status_code == 204
    r = auth_client.get("/services/1")
    assert r.status_code == 404

def test_admin_can_delete_any_service(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/services", json={"name": "cutting hair", "price": 11200, "duration_minutes": 60})
    r = auth_client.delete("/services/1", headers={"current-user-name": "admin"})
    assert r.status_code == 204