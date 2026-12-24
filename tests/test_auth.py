def test_register_success(client):
    r = client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    assert r.status_code == 201
    assert r.json()["username"] == "ali"
    assert "password" not in r.json()
    assert "hashed_password" not in r.json()

def test_register_duplicate_username(client):
    client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    r = client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    assert r.status_code == 409

def test_login_success(client):
    client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    r = client.post("/token", data={"username": "ali", "password": "ali123"})
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert r.json()["token_type"] == "bearer"

def test_login_wrong_password(client):
    client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    r = client.post("/token", data={"username": "ali", "password": "WRONG"})
    assert r.status_code == 401

def test_me_endpoint(auth_client):
    r = auth_client.get("/users/me")
    assert r.status_code == 200
    data= r.json()
    assert data["username"] == "ali"

def test_me_without_token(client):
    r = client.get("/users/me")
    assert r.status_code == 401

def test_login_nonexistent_user(client):
    r = client.post("/token", data={"username": "ghost", "password": "x"})
    assert r.status_code == 401

def test_change_to_provider(auth_client):
    r = auth_client.patch("/users/me/role", headers={"current-user-name":"sara"})
    assert r.status_code == 200
    data = r.json()
    assert data["role"] == "provider"

def test_change_to_admin(auth_client):
    auth_client.patch("/users/me/role", headers={"current-user-name":"sara"})
    r = auth_client.patch(f"/users/me/role/2", headers = {"current-user-name":"admin"})
    assert r.status_code == 200
    data = r.json()
    assert data["username"] == "sara"
    assert data["role"] == "admin"

def test_admin_deactivate_user(auth_client):
    auth_client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    r=auth_client.patch("/users/deactivate/1", headers={"current-user-name":"admin"})
    assert r.status_code == 200
    assert r.json()["is_active"] == False

def test_admin_deactivate_a_deactivated_user(auth_client):
    auth_client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    auth_client.patch("/users/deactivate/1", headers={"current-user-name":"admin"})
    r=auth_client.patch("/users/deactivate/1", headers={"current-user-name":"admin"})
    assert r.status_code == 409

def test_regular_user_deactivate_user(auth_client):
    auth_client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    r=auth_client.patch("/users/deactivate/1", headers={"current-user-name":"sara"})
    assert r.status_code == 403

def test_admin_deactivate_another_admin(auth_client):
    auth_client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    auth_client.patch("/users/me/role/1", headers = {"current-user-name":"admin"})
    r= auth_client.get("/users/1", headers={"current-user-name":"admin"})
    assert r.json()["role"] == "admin"
    r=auth_client.patch("/users/deactivate/1", headers={"current-user-name":"admin"})
    assert r.status_code == 403

def test_login_not_active_user(auth_client):
    auth_client.post("/users/register/", json={"fullname":"salehi","username": "ali", "password": "ali123", "email":"ali@gmail.com", "phone":"09352514602"})
    r = auth_client.patch("/users/deactivate/1", headers={"current-user-name":"admin"})
    assert r.json()["is_active"] == False   
    r = auth_client.post("/token", data={"username": "ali", "password": "ali123"})
    assert r.status_code == 401