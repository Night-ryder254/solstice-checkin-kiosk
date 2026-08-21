import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from src.repository.db import Base
from src.repository import models  # noqa: F401
from src.repository.checkin_repository import CheckInRepository
from src.core.checkin_service import CheckInService
from src.core.dependencies import get_checkin_service
from src.main import app

TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture()
def db_session():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.fixture()
def service(db_session):
    return CheckInService(CheckInRepository(db_session))

@pytest.fixture()
def client(service):
    def override():
        return service
    app.dependency_overrides[get_checkin_service] = override
    yield TestClient(app)
    app.dependency_overrides.clear()