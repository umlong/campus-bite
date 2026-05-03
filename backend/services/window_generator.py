from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from backend.models import Event, UserPreferences
from .geocoder import haversine_distance, walking_time_minutes

EAT_TIME_MINUTES = 20
BUFFER_MINUTES = 5  # extra buffer after travel


def generate_meal_windows(
    events: List[Event], preferences: UserPreferences
) -> List[Dict[str, Any]]:
    """
    Generate meal windows from calendar events.

    Algorithm:
    1. Sort events chronologically
    2. For each pair of consecutive events, calculate the gap
    3. Account for travel time between event locations
    4. Determine feasibility based on window duration:
       - >= 45 min + kitchen: Can cook
       - >= 15 min + kitchen: Can pack
       - >= 20 min: Can pick up prepared food
       - >= 30 min: Can dine in
    5. Ignore windows < 15 minutes (too short for any meal)

    Args:
        events: List of calendar events (must be from same user)
        preferences: User preferences (location, kitchen access)

    Returns:
        List of meal windows with start/end times, feasibility flags, and locations
    """
    if not events:
        return []

    windows = []

    # Sort events by start time
    sorted_events = sorted(events, key=lambda e: e.start)

    # Get week start (Monday of current week)
    first_event = sorted_events[0]
    week_start = first_event.start - timedelta(days=first_event.start.weekday())
    week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)

    # Home coordinates
    home_lat = preferences.home_lat or 42.2789
    home_lng = preferences.home_lng or -83.7382  # Default to UMich

    # Generate windows between events
    for i in range(len(sorted_events) - 1):
        current_event = sorted_events[i]
        next_event = sorted_events[i + 1]

        # Calculate travel time from end of current to next start
        origin_lat = current_event.location_lat or home_lat
        origin_lng = current_event.location_lng or home_lng
        dest_lat = next_event.location_lat or home_lat
        dest_lng = next_event.location_lng or home_lng

        travel_time = 0
        if origin_lat and origin_lng and dest_lat and dest_lng:
            distance = haversine_distance(origin_lat, origin_lng, dest_lat, dest_lng)
            travel_time = walking_time_minutes(distance)

        # Window starts after current event ends
        window_start = current_event.end

        # Window must allow travel to next event + buffer
        travel_deadline = next_event.start - timedelta(
            minutes=travel_time + BUFFER_MINUTES
        )

        if window_start >= travel_deadline:
            continue  # No time for a meal

        window_end = travel_deadline

        available_minutes = int((window_end - window_start).total_seconds() / 60)

        if available_minutes < 15:  # Minimum 15 min for any meal
            continue

        # Determine feasibility
        can_cook = available_minutes >= 45 and preferences.has_kitchen
        can_pack = available_minutes >= 15 and preferences.has_kitchen
        can_pickup = available_minutes >= 20
        can_dine_in = available_minutes >= 30

        windows.append(
            {
                "week_start": week_start,
                "start": window_start,
                "end": window_end,
                "origin_lat": origin_lat,
                "origin_lng": origin_lng,
                "destination_lat": dest_lat,
                "destination_lng": dest_lng,
                "available_minutes": available_minutes,
                "can_cook": can_cook,
                "can_pack": can_pack,
                "can_pickup": can_pickup,
                "can_dine_in": can_dine_in,
            }
        )

    return windows
