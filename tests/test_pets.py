def test_add_pet(auth_client):
    r = auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    assert r.status_code == 201
    assert r.json()["owner_id"] == 1
    assert r.json()["name"] == "jessy"

def test_list_pets_empty(auth_client):
    r = auth_client.get("/pets")
    assert r.status_code == 200
    data= r.json()
    assert len(data) == 0

def test_list_pets_only_own(auth_client):
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/pets", json={"name": "fandogh", "species": "cat", "breed": "persian", "age": 2}, headers={"current-user-name": "sara"})
    auth_client.post("/pets", json={"name": "panbe", "species": "cat", "breed": "english", "age": 4}, headers={"current-user-name": "sara"})
    r = auth_client.get("/pets", headers={"current-user-name": "ali"})
    data = r.json()
    assert len(data) == 1
    r = auth_client.get("/pets", headers={"current-user-name": "sara"})
    data = r.json()
    assert len(data) == 2

def test_get_pet_not_found(auth_client):
    r = auth_client.get("/pets/999")
    assert r.status_code == 404

def test_get_pet_not_owner(auth_client):
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    r = auth_client.get("/pets/1", headers={"current-user-name": "sara"})
    assert r.status_code == 403

def test_update_pet_name(auth_client):
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    r = auth_client.put(f"/pets/1", json={"name": "jojo", "species": "cat", "breed": "persian", "age": 5})
    assert r.status_code == 200
    data= r.json()
    assert data["name"] == "jojo"

def test_delete_pet(auth_client):
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    r = auth_client.delete("/pets/1")
    assert r.status_code == 204
    r = auth_client.get("/pets/1")
    assert r.status_code == 404
    print(r.status_code)

def test_admin_can_delete_any_pet(auth_client):
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    r = auth_client.delete("/pets/1", headers={"current-user-name": "admin"})
    assert r.status_code == 204

def test_patch_pet_no_fields(auth_client):
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    r = auth_client.patch(f"/pets/1", json={})
    assert r.status_code == 400

def test_patch_pet_duplicate_name(auth_client):
    """تغییر نام به نامی که قبلاً برای همان owner استفاده شده باید 409 بدهد."""
    auth_client.post("/pets", json={"name": "jessy", "species": "cat", "breed": "persian", "age": 5})
    auth_client.post("/pets", json={"name": "jojo", "species": "cat", "breed": "persian", "age": 3})
    r = auth_client.patch(f"/pets/2", json={"name": "jessy"})
    assert r.status_code == 409

def test_patch_pet_null_name(auth_client):
    auth_client.post(
        "/pets",
        json={
            "name": "jessy",
            "species": "cat",
            "breed": "persian",
            "age": 5
        }
    )

    r = auth_client.patch("/pets/1", json={"name": None})

    assert r.status_code == 422