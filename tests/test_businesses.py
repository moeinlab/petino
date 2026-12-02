def test_add_business(auth_client):
    r = auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    assert r.status_code == 201
    assert r.json()["id"] == 1
    assert r.json()["business_name"] == "amirpet"

def test_list_businesses_not_admin(auth_client):
    r = auth_client.get("/businesses")
    assert r.status_code == 403


def test_list_businesses_empty(auth_client):
    r = auth_client.get("/businesses", headers = {"current-user-name":"admin"})
    assert r.status_code == 200
    data= r.json()
    assert len(data) == 0

def test_get_business_not_found(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/businesses/999")
    assert r.status_code == 404

def test_get_business_not_owner(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    auth_client.post("/businesses", json={"business_name": "sarapet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"}, headers={"current-user-name": "sara"})
    r = auth_client.get("/businesses/1", headers={"current-user-name": "sara"})
    assert r.status_code == 403

def test_get_business_with_id(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.get("/businesses/1")
    assert r.status_code == 200
    data = r.json()
    assert data["business_name"] == "amirpet"

def test_update_business_name(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.put("/businesses/1", json={"business_name": "alipet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    assert r.status_code == 200
    data= r.json()
    assert data["business_name"] == "alipet"

def test_delete_business(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r=auth_client.get("/users/me")
    data= r.json()
    assert data["role"] == "provider"
    r = auth_client.delete(f"/businesses/1")
    assert r.status_code == 204
    r=auth_client.get("/users/me")
    data= r.json()
    assert data["role"] == "owner"
    r = auth_client.get("/businesses/1", headers={"current-user-name":"admin"})
    assert r.status_code == 404

def test_admin_can_delete_any_business(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.delete("/businesses/1", headers={"current-user-name": "admin"})
    assert r.status_code == 204

def test_admin_can_change_business_status(auth_client):
    auth_client.post("/businesses", json={"business_name": "amirpet", "business_type": "grooving", "address": "moshaver", "phone": "09362145658"})
    r = auth_client.patch("/businesses/1/status/True", headers={"current-user-name": "admin"})
    assert r.status_code == 200
    data = r.json()
    assert data["is_verified"] == True