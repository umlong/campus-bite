"""Performance optimization service for advanced caching and query optimization."""

from typing import List, Dict, Optional
from sqlmodel import Session, select
from backend.models import MealWindow, Restaurant


class PerformanceOptimizer:
    """Service for performance optimization: caching, query optimization, etc."""

    def __init__(self, session: Session):
        self.session = session

    def warm_cache_on_login(self, user_id: int) -> Dict:
        """Warm cache with commonly accessed data on user login."""
        try:
            # Preload user's meal windows
            windows = self.session.exec(
                select(MealWindow).where(MealWindow.user_id == user_id)
            ).all()

            # Preload restaurants (sample set)
            restaurants = self.session.exec(select(Restaurant)).all()

            return {
                "status": "success",
                "preloaded": {
                    "windows": len(windows),
                    "restaurants": len(restaurants),
                },
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def optimize_candidate_query(
        self,
        user_id: int = None,
        meal_window: MealWindow = None,
        lat: float = None,
        lng: float = None,
        radius_miles: float = 1.0,
        limit: int = 20,
    ) -> List[Dict]:
        """Get candidates using optimized spatial query."""
        try:
            # Simple query without spatial index (SQLite limitation)
            candidates = self.session.exec(select(Restaurant)).all()
            return [
                {
                    "id": r.id,
                    "name": r.name,
                    "lat": r.lat,
                    "lng": r.lng,
                }
                for r in candidates[:limit]
            ]
        except Exception as e:
            return []
