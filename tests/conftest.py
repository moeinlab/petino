from fastapi.testclient import TestClient
import pytest
from ..database import get_session
from sqlmodel import SQLModel,Session,create_engine
from sqlmodel.pool import StaticPool
from ..main import app
from ..models import User
from ..dependencies import get_current_active_admin, get_current_user, get_current_active_user, get_current_active_provider
from fastapi import Header, HTTPException, status

@pytest.fixture(name="session")
def session_fixure():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session

@pytest.fixture(name="client")
def client_fixture(session: Session):
    app.dependency_overrides[get_session]= lambda: session
    client= TestClient(app)
    yield client
    app.dependency_overrides.clear() #so important

@pytest.fixture(name="auth_client")
def auth_client_fixture(session: Session):

    ali = User(id= 1, fullname="ali kamali", username="ali", hashed_password="fake", email="ali@gmail.com", phone="09221542354", is_active= True, role= "owner")
    sara = User( id= 2, fullname= "sara hatami", username="sara", hashed_password="fake", email="sara@gmail.com", phone="09221542452", is_active=True, role= "owner")
    admin = User(id= 99, fullname= "moein mosavi", username="test_admin", hashed_password="fake", email="admin@gmail.com", phone="09221247354", is_active= True, role= "admin")
    fake_users = {"ali": ali, "sara": sara, "admin": admin}

    def get_fake_user(current_user_name: str = Header(default="ali")):
        
        fake_user = fake_users.get(current_user_name)
        if fake_user is None:
            raise HTTPException(status_code= status.HTTP_404_NOT_FOUND, detail= "user is not found.")
        return fake_user

    app.dependency_overrides[get_session]= lambda: session
    app.dependency_overrides[get_current_user]= get_fake_user
    app.dependency_overrides[get_current_active_user]= get_fake_user

    client= TestClient(app)
    yield client
    app.dependency_overrides.clear() #so important
