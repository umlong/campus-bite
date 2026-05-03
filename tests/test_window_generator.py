import pytest
from datetime import datetime, timedelta
from backend.models import Event, UserPreferences
from backend.services.window_generator import generate_meal_windows


def test_generate_windows_simple_gap():
    """Test window generation with a simple gap."""
    # Create events with a gap
    events = [
        Event(
            id=1,
            user_id=1,
            summary="Class 1",
            start=datetime(2026, 3, 27, 8, 0),
            end=datetime(2026, 3, 27, 9, 0),
            location="ANGELL",
            location_lat=42.2791,
            location_lng=-83.7383,
        ),
        Event(
            id=2,
            user_id=1,
            summary="Class 2",
            start=datetime(2026, 3, 27, 11, 0),
            end=datetime(2026, 3, 27, 12, 0),
            location="CHEM",
            location_lat=42.2781,
            location_lng=-83.7393,
        ),
    ]

    prefs = UserPreferences(
        user_id=1,
        has_kitchen=True,
        max_walk_minutes=15,
        home_lat=42.2789,
        home_lng=-83.7382,
    )

    windows = generate_meal_windows(events, prefs)

    assert len(windows) == 1
    assert windows[0]["available_minutes"] > 0
    # Should have feasibility flags
    assert isinstance(windows[0]["can_cook"], bool)
    assert isinstance(windows[0]["can_pack"], bool)
    assert isinstance(windows[0]["can_pickup"], bool)
    assert isinstance(windows[0]["can_dine_in"], bool)


def test_generate_windows_no_gap():
    """Test window generation with back-to-back events."""
    events = [
        Event(
            id=1,
            user_id=1,
            summary="Class 1",
            start=datetime(2026, 3, 27, 8, 0),
            end=datetime(2026, 3, 27, 9, 0),
            location="ANGELL",
            location_lat=42.2791,
            location_lng=-83.7383,
        ),
        Event(
            id=2,
            user_id=1,
            summary="Class 2",
            start=datetime(2026, 3, 27, 9, 10),
            end=datetime(2026, 3, 27, 10, 0),
            location="CHEM",
            location_lat=42.2781,
            location_lng=-83.7393,
        ),
    ]

    prefs = UserPreferences(user_id=1, has_kitchen=True)

    windows = generate_meal_windows(events, prefs)

    # Very short gap should be filtered out
    assert len(windows) == 0 or windows[0]["available_minutes"] < 15


def test_generate_windows_long_gap():
    """Test window generation with long gap (should enable cooking)."""
    events = [
        Event(
            id=1,
            user_id=1,
            summary="Morning Class",
            start=datetime(2026, 3, 27, 8, 0),
            end=datetime(2026, 3, 27, 9, 0),
            location="ANGELL",
            location_lat=42.2791,
            location_lng=-83.7383,
        ),
        Event(
            id=2,
            user_id=1,
            summary="Evening Class",
            start=datetime(2026, 3, 27, 16, 0),
            end=datetime(2026, 3, 27, 17, 0),
            location="CHEM",
            location_lat=42.2781,
            location_lng=-83.7393,
        ),
    ]

    prefs = UserPreferences(user_id=1, has_kitchen=True)

    windows = generate_meal_windows(events, prefs)

    assert len(windows) > 0
    # Long gap should enable cooking
    assert any(w["can_cook"] for w in windows)


def test_generate_windows_no_kitchen():
    """Test window generation without kitchen access."""
    events = [
        Event(
            id=1,
            user_id=1,
            summary="Class 1",
            start=datetime(2026, 3, 27, 8, 0),
            end=datetime(2026, 3, 27, 9, 0),
            location="ANGELL",
            location_lat=42.2791,
            location_lng=-83.7383,
        ),
        Event(
            id=2,
            user_id=1,
            summary="Class 2",
            start=datetime(2026, 3, 27, 11, 0),
            end=datetime(2026, 3, 27, 12, 0),
            location="CHEM",
            location_lat=42.2781,
            location_lng=-83.7393,
        ),
    ]

    prefs = UserPreferences(user_id=1, has_kitchen=False)

    windows = generate_meal_windows(events, prefs)

    if windows:
        # Without kitchen, cooking options should be disabled
        assert not windows[0]["can_cook"]
        assert not windows[0]["can_pack"]


def test_generate_windows_empty_list():
    """Test with no events."""
    prefs = UserPreferences(user_id=1)
    windows = generate_meal_windows([], prefs)
    assert len(windows) == 0
