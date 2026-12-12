import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.otp import otp_service
from app.store import store


@pytest.fixture
def client():
    store.reset()
    otp_service.reset()
    store.seed()
    return TestClient(app)
