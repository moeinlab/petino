import os

# Select the testing configuration before importing application modules.
os.environ.setdefault("APP_ENV", "testing")
if os.environ["APP_ENV"].strip().lower() != "testing":
    raise RuntimeError("pytest must run with APP_ENV=testing; refusing to load the test suite.")

from fastapi.testclient import TestClient
import pytest
from database import get_session
from sqlmodel import SQLModel,Session,create_engine
from sqlmodel.pool import StaticPool
from main import app
from models import User
from dependencies import get_current_active_admin, get_current_user, get_current_active_user, get_current_active_provider
from fastapi import Header, HTTPException, status
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text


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


@pytest.fixture(scope="session")
def pg_engine():
    from config import settings

    if settings.app_env != "testing":
        raise RuntimeError("PostgreSQL test fixtures can only run with APP_ENV=testing.")

    database_url = settings.test_database_url
    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured.")

    parsed_url = make_url(database_url)
    database_name = parsed_url.database or ""
    if not database_name.lower().endswith("_test"):
        raise RuntimeError(
            "Refusing to use clean_pg_db: the test database name must end with '_test'. "
            f"Received database name: {database_name!r}."
        )

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

    yield engine

    engine.dispose()


@pytest.fixture(scope="session")
def pg_session_factory(pg_engine):
    return sessionmaker(
        bind=pg_engine,
        class_=Session,
        expire_on_commit=False,
    )


@pytest.fixture
def clean_pg_db(pg_engine):
    from config import settings

    if settings.app_env != "testing":
        raise RuntimeError("Refusing to truncate tables outside the testing environment.")

    expected_url = make_url(settings.test_database_url)
    if pg_engine.url != expected_url:
        raise RuntimeError("Refusing to truncate tables: PostgreSQL URL does not match TEST_DATABASE_URL.")

    database_name = pg_engine.url.database or ""
    if not database_name.lower().endswith("_test"):
        raise RuntimeError("Refusing to truncate tables: database name must end with '_test'.")

    tables = SQLModel.metadata.sorted_tables

    with pg_engine.begin() as connection:
        if tables:
            quoted_tables = [
                pg_engine.dialect.identifier_preparer.quote(table.name)
                for table in tables
            ]

            connection.execute(
                text(
                    "TRUNCATE TABLE "
                    + ", ".join(quoted_tables)
                    + " RESTART IDENTITY CASCADE"
                )
            )

    yield
