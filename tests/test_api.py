"""
Basic API tests for the wedding photography platform
Run with: pytest tests/
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.models import User
import uuid

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test and drop after"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_request_otp():
    """Test OTP request"""
    response = client.post(
        "/auth/login",
        json={"phone": "+1-555-123-4567"}
    )
    assert response.status_code == 200
    assert "message" in response.json()


def test_verify_otp():
    """Test OTP verification"""
    # First request OTP
    phone = "+1-555-123-4567"
    client.post("/auth/login", json={"phone": phone})

    # Get the OTP from database
    db = TestingSessionLocal()
    user = db.query(User).filter(User.phone == phone).first()
    otp_code = user.otp_code
    db.close()

    # Verify OTP
    response = client.post(
        "/auth/verify",
        json={"phone": phone, "code": otp_code}
    )
    assert response.status_code == 200
    assert "token" in response.json()
    assert "expires_in" in response.json()


def test_create_event():
    """Test event creation"""
    # Get auth token
    phone = "+1-555-123-4567"
    client.post("/auth/login", json={"phone": phone})

    db = TestingSessionLocal()
    user = db.query(User).filter(User.phone == phone).first()
    otp_code = user.otp_code
    db.close()

    auth_response = client.post("/auth/verify", json={"phone": phone, "code": otp_code})
    token = auth_response.json()["token"]

    # Create event
    response = client.post(
        "/events",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Test Wedding",
            "description": "A test event",
            "start_time": "2024-12-25T14:00:00",
            "end_time": "2024-12-25T23:00:00"
        }
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Test Wedding"


def test_list_events():
    """Test listing events"""
    # Get auth token
    phone = "+1-555-123-4567"
    client.post("/auth/login", json={"phone": phone})

    db = TestingSessionLocal()
    user = db.query(User).filter(User.phone == phone).first()
    otp_code = user.otp_code
    db.close()

    auth_response = client.post("/auth/verify", json={"phone": phone, "code": otp_code})
    token = auth_response.json()["token"]

    # List events
    response = client.get(
        "/events",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_unauthorized_access():
    """Test that endpoints require authentication"""
    response = client.get("/events")
    assert response.status_code == 403  # Forbidden without auth


def test_add_guest_to_event():
    """Test adding a guest to an event"""
    # Setup auth
    phone = "+1-555-123-4567"
    client.post("/auth/login", json={"phone": phone})

    db = TestingSessionLocal()
    user = db.query(User).filter(User.phone == phone).first()
    otp_code = user.otp_code
    db.close()

    auth_response = client.post("/auth/verify", json={"phone": phone, "code": otp_code})
    token = auth_response.json()["token"]

    # Create event
    event_response = client.post(
        "/events",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Test Wedding",
            "start_time": "2024-12-25T14:00:00",
            "end_time": "2024-12-25T23:00:00"
        }
    )
    event_id = event_response.json()["id"]

    # Add guest
    response = client.post(
        f"/events/{event_id}/guests",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "John Doe",
            "email": "john@example.com",
            "phone": "+1-555-999-8888",
            "rsvp_status": "yes"
        }
    )
    assert response.status_code == 201
    assert response.json()["name"] == "John Doe"


def test_create_album():
    """Test creating an album"""
    # Setup auth
    phone = "+1-555-123-4567"
    client.post("/auth/login", json={"phone": phone})

    db = TestingSessionLocal()
    user = db.query(User).filter(User.phone == phone).first()
    otp_code = user.otp_code
    db.close()

    auth_response = client.post("/auth/verify", json={"phone": phone, "code": otp_code})
    token = auth_response.json()["token"]

    # Create event
    event_response = client.post(
        "/events",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Test Wedding",
            "start_time": "2024-12-25T14:00:00",
            "end_time": "2024-12-25T23:00:00"
        }
    )
    event_id = event_response.json()["id"]

    # Create album
    response = client.post(
        f"/events/{event_id}/albums",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Ceremony",
            "description": "Ceremony photos"
        }
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Ceremony"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
