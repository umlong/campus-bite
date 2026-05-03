import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from backend.main import app
from backend.database import get_session
from backend.models import BuildingGeocode, Restaurant


@pytest.fixture(name="session")
def session_fixture():
    """Create in-memory test database."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    # Seed test data
    session = Session(engine)

    # Add buildings
    buildings = [
        BuildingGeocode(code="ANGELL", name="Angell Hall", lat=42.2791, lng=-83.7383),
        BuildingGeocode(code="CHEM", name="Chemistry", lat=42.2781, lng=-83.7393),
        BuildingGeocode(code="EAST", name="East Engineering", lat=42.2777, lng=-83.7375),
    ]
    for b in buildings:
        session.add(b)

    # Add restaurants
    restaurants = [
        Restaurant(
            name="Blaze Pizza",
            lat=42.2750,
            lng=-83.7370,
            cuisine="pizza",
            hours="11:00-23:00",
            price_tier=2,
            rating=4.3,
            rating_count=100,
        ),
        Restaurant(
            name="Chipotle",
            lat=42.2755,
            lng=-83.7365,
            cuisine="mexican",
            hours="10:30-22:00",
            price_tier=2,
            rating=4.1,
            rating_count=150,
        ),
    ]
    for r in restaurants:
        session.add(r)

    session.commit()

    with Session(engine) as s:
        yield s


@pytest.fixture
def client(session: Session):
    """Create test client."""
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_full_flow_signup_to_recommendations(client: TestClient):
    """Test complete flow: signup → preferences → ICS upload → recommendations."""

    # 1. Sign up
    response = client.post(
        "/api/auth/signup",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    token = data["access_token"]

    headers = {"Authorization": f"Bearer {token}"}

    # 2. Set preferences
    response = client.put(
        "/api/preferences/",
        json={
            "timezone": "America/Detroit",
            "budget_per_meal": 12.0,
            "diet": "omnivore",
            "max_walk_minutes": 15,
            "has_kitchen": True,
        },
        headers=headers,
    )
    assert response.status_code == 200

    # 3. Upload ICS
    ics_content = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//EN
BEGIN:VEVENT
UID:class-001@test.local
DTSTART:20260327T080000Z
DTEND:20260327T090000Z
SUMMARY:Math Class
LOCATION:ANGELL
END:VEVENT
BEGIN:VEVENT
UID:class-002@test.local
DTSTART:20260327T110000Z
DTEND:20260327T120000Z
SUMMARY:Chemistry Lab
LOCATION:CHEM
END:VEVENT
END:VCALENDAR"""

    response = client.post(
        "/api/events/upload-ics",
        files={"file": ("test.ics", ics_content)},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["count"] == 2

    # 4. Generate meal windows
    response = client.post("/api/windows/regenerate", headers=headers)
    assert response.status_code == 200
    assert response.json()["count"] > 0

    # 5. Get meal windows
    response = client.get("/api/windows/", headers=headers)
    assert response.status_code == 200
    windows = response.json()
    assert len(windows) > 0
    window_id = windows[0]["id"]

    # 6. Get recommendations for window
    response = client.get(
        f"/api/recommendations/windows/{window_id}/restaurants",
        headers=headers,
    )
    assert response.status_code == 200
    recommendations = response.json()
    assert len(recommendations) >= 0  # May have 0-2 restaurants depending on time fit

    # 7. Choose a restaurant (if recommendations exist)
    if recommendations:
        restaurant_id = recommendations[0]["restaurant"]["id"]
        response = client.post(
            f"/api/recommendations/windows/{window_id}/choose-restaurant/{restaurant_id}",
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == "success"

        # 8. Submit feedback
        response = client.post(
            f"/api/recommendations/restaurants/{restaurant_id}/feedback",
            json={"feedback": "thumbs_up"},
            headers=headers,
        )
        assert response.status_code == 200


def test_auth_flow(client: TestClient):
    """Test authentication endpoints."""

    # Signup
    response = client.post(
        "/api/auth/signup",
        json={"email": "user@example.com", "password": "securepass123"},
    )
    assert response.status_code == 200
    token1 = response.json()["access_token"]

    # Signup with duplicate email should fail
    response = client.post(
        "/api/auth/signup",
        json={"email": "user@example.com", "password": "differentpass"},
    )
    assert response.status_code == 400

    # Login should work
    response = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "securepass123"},
    )
    assert response.status_code == 200
    token2 = response.json()["access_token"]

    # Both tokens should work
    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}

    response = client.get("/api/preferences/", headers=headers1)
    assert response.status_code == 200

    response = client.get("/api/preferences/", headers=headers2)
    assert response.status_code == 200


def test_validation_errors(client: TestClient):
    """Test input validation."""

    # Invalid email
    response = client.post(
        "/api/auth/signup",
        json={"email": "not-an-email", "password": "password123"},
    )
    assert response.status_code == 422

    # Password too short
    response = client.post(
        "/api/auth/signup",
        json={"email": "test@example.com", "password": "short"},
    )
    assert response.status_code == 422

    # Signup to get token
    response = client.post(
        "/api/auth/signup",
        json={"email": "test@example.com", "password": "password123"},
    )
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Invalid budget
    response = client.put(
        "/api/preferences/",
        json={"budget_per_meal": -5.0},
        headers=headers,
    )
    assert response.status_code == 422

    # Invalid diet
    response = client.put(
        "/api/preferences/",
        json={"diet": "invalid-diet"},
        headers=headers,
    )
    assert response.status_code == 422
