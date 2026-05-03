import pytest
from datetime import datetime, time
from backend.services.hours import (
    parse_time,
    parse_hours,
    is_open_during_window,
)


def test_parse_time_valid():
    """Test parsing valid time strings."""
    assert parse_time("09:30") == time(9, 30)
    assert parse_time("23:59") == time(23, 59)
    assert parse_time("00:00") == time(0, 0)


def test_parse_time_invalid():
    """Test parsing invalid time strings."""
    assert parse_time("25:00") is None
    assert parse_time("12:60") is None
    assert parse_time("invalid") is None
    assert parse_time("") is None


def test_parse_hours_range():
    """Test parsing hours range."""
    hours = parse_hours("09:00-22:00")
    assert hours == (time(9, 0), time(22, 0))

    hours = parse_hours("10:30-21:30")
    assert hours == (time(10, 30), time(21, 30))


def test_parse_hours_24hr():
    """Test parsing 24-hour format."""
    hours = parse_hours("24hrs")
    assert hours == (time(0, 0), time(23, 59))

    hours = parse_hours("Open 24 hours")
    assert hours == (time(0, 0), time(23, 59))


def test_parse_hours_closed():
    """Test parsing closed status."""
    assert parse_hours("Closed") is None
    assert parse_hours("closed") is None


def test_is_open_during_window_overlap():
    """Test checking if restaurant is open during window (with overlap)."""
    # Restaurant open 10:00-22:00
    # Window 11:00-12:00 (completely within hours)
    window_start = datetime(2026, 3, 27, 11, 0)
    window_end = datetime(2026, 3, 27, 12, 0)
    assert is_open_during_window("10:00-22:00", window_start, window_end)


def test_is_open_during_window_no_overlap():
    """Test checking if restaurant is open during window (no overlap)."""
    # Restaurant open 10:00-14:00
    # Window 15:00-16:00 (after hours)
    window_start = datetime(2026, 3, 27, 15, 0)
    window_end = datetime(2026, 3, 27, 16, 0)
    assert not is_open_during_window("10:00-14:00", window_start, window_end)


def test_is_open_during_window_partial_overlap():
    """Test checking if restaurant is open during window (partial overlap)."""
    # Restaurant open 10:00-12:00
    # Window 11:30-13:00 (overlaps until 12:00)
    window_start = datetime(2026, 3, 27, 11, 30)
    window_end = datetime(2026, 3, 27, 13, 0)
    assert is_open_during_window("10:00-12:00", window_start, window_end)


def test_is_open_during_window_24hr():
    """Test checking if restaurant is open 24 hours during window."""
    window_start = datetime(2026, 3, 27, 3, 0)
    window_end = datetime(2026, 3, 27, 4, 0)
    assert is_open_during_window("24hrs", window_start, window_end)


def test_is_open_during_window_edge_case():
    """Test edge case where window starts after restaurant closes."""
    # Restaurant open 10:00-14:00
    # Window 14:01-15:00 (starts after restaurant closes)
    window_start = datetime(2026, 3, 27, 14, 1)
    window_end = datetime(2026, 3, 27, 15, 0)
    # Should not be open (window starts after closing time)
    assert not is_open_during_window("10:00-14:00", window_start, window_end)
