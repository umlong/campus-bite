from sqlmodel import Session, select
from typing import Tuple, Optional
from backend.models import BuildingGeocode
import math


def resolve_building_location(
    location_str: str, session: Session
) -> Tuple[Optional[float], Optional[float]]:
    """Resolve building name/code to lat/lng."""
    # Default to UMich campus center
    default_lat, default_lng = 42.2789, -83.7382

    if not location_str:
        return default_lat, default_lng

    # Try exact match on code or name
    building = session.exec(
        select(BuildingGeocode).where(
            (BuildingGeocode.code == location_str.upper())
            | (BuildingGeocode.name == location_str)
        )
    ).first()

    if building:
        return building.lat, building.lng

    # Try substring match
    building = session.exec(
        select(BuildingGeocode).where(
            BuildingGeocode.name.contains(location_str)
        )
    ).first()

    if building:
        return building.lat, building.lng

    return default_lat, default_lng


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate distance in miles between two points."""
    R = 3959  # Earth's radius in miles
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def walking_time_minutes(distance_miles: float, mph: float = 3.0) -> int:
    """Estimate walking time in minutes (default 3 mph)."""
    return max(1, int((distance_miles / mph) * 60))
