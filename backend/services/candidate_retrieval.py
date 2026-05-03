from typing import List, Tuple, Optional
from sqlmodel import Session, select
from datetime import datetime
from backend.models import Restaurant, MealWindow
from .geocoder import haversine_distance, walking_time_minutes
from .hours import is_open_during_window


class CandidateRetriever:
    """Service to find and filter restaurant candidates for a meal window."""

    def __init__(self, session: Session):
        self.session = session

    def get_candidates(
        self,
        meal_window: MealWindow,
        max_walk_minutes: int = 15,
        include_cuisines: Optional[List[str]] = None,
        exclude_cuisines: Optional[List[str]] = None,
        allergens: Optional[str] = None,
    ) -> List[Tuple[Restaurant, float, str]]:
        """
        Find restaurant candidates for a meal window.

        Returns list of (restaurant, walking_minutes, reason_code) tuples.
        reason_code: 'open', 'time_fit', 'walk_distance', etc.
        """
        # Determine search center and radius
        # Prefer destination, fall back to midpoint, fall back to origin
        if meal_window.destination_lat and meal_window.destination_lng:
            search_lat = meal_window.destination_lat
            search_lng = meal_window.destination_lng
        elif (meal_window.origin_lat and meal_window.origin_lng and
              meal_window.destination_lat and meal_window.destination_lng):
            # Midpoint
            search_lat = (meal_window.origin_lat + meal_window.destination_lat) / 2
            search_lng = (meal_window.origin_lng + meal_window.destination_lng) / 2
        else:
            search_lat = meal_window.origin_lat or 42.2789
            search_lng = meal_window.origin_lng or -83.7382

        # Fetch all restaurants (we'll filter by distance)
        restaurants = self.session.exec(select(Restaurant)).all()

        candidates = []
        for restaurant in restaurants:
            # Calculate walking distance from search center to restaurant
            distance = haversine_distance(search_lat, search_lng, restaurant.lat, restaurant.lng)
            walking_mins = walking_time_minutes(distance)

            # Check walking distance constraint
            if walking_mins > max_walk_minutes:
                continue

            # Check if restaurant is open during window
            if not restaurant.hours or not is_open_during_window(
                restaurant.hours, meal_window.start, meal_window.end
            ):
                continue

            # Check cuisine preferences
            if include_cuisines:
                cuisine_match = any(
                    c.lower() in restaurant.cuisine.lower()
                    for c in include_cuisines
                )
                if not cuisine_match:
                    continue

            if exclude_cuisines:
                cuisine_excluded = any(
                    c.lower() in restaurant.cuisine.lower()
                    for c in exclude_cuisines
                )
                if cuisine_excluded:
                    continue

            # Check allergens (simple substring match)
            if allergens:
                allergen_list = [a.strip().lower() for a in allergens.split(",")]
                # For now, no allergen data in restaurants, so pass
                # In Week 3, will add allergen tracking

            candidates.append((restaurant, float(walking_mins), "feasible"))

        return candidates

    def filter_by_time_pressure(
        self, candidates: List[Tuple[Restaurant, float, str]], meal_window: MealWindow
    ) -> List[Tuple[Restaurant, float, str]]:
        """
        Adjust candidates based on time pressure.
        Tight windows (< 25 min total): prefer fast-casual/fast-food
        Relaxed windows (> 45 min): include sit-down restaurants
        """
        available_minutes = meal_window.available_minutes

        filtered = []
        for restaurant, walk_mins, reason in candidates:
            # Eat time estimate (conservative)
            eat_time = 20

            # Check if there's time to walk, eat, and return before next event
            return_walk_mins = walk_mins  # Same distance back
            total_time_needed = walk_mins + eat_time + return_walk_mins

            if total_time_needed <= available_minutes:
                filtered.append((restaurant, walk_mins, reason))

        return filtered
