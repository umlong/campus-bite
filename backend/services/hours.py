from datetime import datetime, time
from typing import Optional, Tuple


def parse_time(time_str: str) -> Optional[time]:
    """Parse time string like '09:30' or '9:30' to datetime.time."""
    try:
        # Handle both 24-hour format (09:30) and 12-hour (9:30)
        parts = time_str.strip().split(":")
        if len(parts) != 2:
            return None
        hour = int(parts[0])
        minute = int(parts[1])
        if 0 <= hour < 24 and 0 <= minute < 60:
            return time(hour, minute)
        return None
    except (ValueError, AttributeError):
        return None


def parse_hours(hours_str: str) -> Optional[Tuple[time, time]]:
    """
    Parse restaurant hours like '9:00-22:00' or '24hrs' to (open_time, close_time).
    Returns None if parsing fails.
    """
    if not hours_str:
        return None

    hours_str = hours_str.strip().lower()

    # Handle 24-hour restaurants
    if "24" in hours_str or "open" in hours_str:
        return (time(0, 0), time(23, 59))

    # Handle closed
    if "closed" in hours_str:
        return None

    # Parse range like "9:00-22:00"
    try:
        parts = hours_str.split("-")
        if len(parts) != 2:
            return None

        open_time = parse_time(parts[0])
        close_time = parse_time(parts[1])

        if open_time and close_time:
            return (open_time, close_time)
    except Exception:
        pass

    return None


def is_open_during_window(
    hours_str: str, window_start: datetime, window_end: datetime
) -> bool:
    """
    Check if restaurant is open during the meal window.
    Returns True if there's overlap between hours and window.
    """
    hours = parse_hours(hours_str)
    if not hours:
        return False  # Can't parse hours, assume closed

    open_time, close_time = hours

    # Convert window datetimes to just time for comparison
    window_start_time = window_start.time()
    window_end_time = window_end.time()

    # Check for overlap
    # Restaurant is open during window if:
    # - window starts before restaurant closes AND
    # - window ends after restaurant opens
    if open_time <= window_end_time and window_start_time <= close_time:
        return True

    return False


def get_travel_time_to_restaurant(
    window_start: datetime, window_end: datetime, walking_minutes: int
) -> Optional[datetime]:
    """
    Given a meal window and travel time, calculate when user can arrive at restaurant.
    Returns arrival time, or None if no time to travel.
    """
    available_minutes = int((window_end - window_start).total_seconds() / 60)

    if available_minutes <= walking_minutes:
        return None  # No time to travel

    # User leaves immediately and travels for walking_minutes
    from datetime import timedelta

    arrival_time = window_start + timedelta(minutes=walking_minutes)
    return arrival_time
