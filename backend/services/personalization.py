"""
Personalization engine - learns user preferences and customizes recommendations.
"""
from datetime import datetime, timedelta, date
from sqlmodel import Session, select
from backend.models import (
    UserPreference,
    RecommendationFeedback,
    MealHistory,
    Restaurant,
    Visit,
)


class PersonalizationService:
    """Learn from user behavior and personalize recommendations."""

    def __init__(self, session: Session):
        self.session = session

    def get_recommendation_weights(self, user_id: int) -> dict:
        """Get user's custom recommendation weights."""
        prefs = self.session.exec(
            select(UserPreference).where(UserPreference.user_id == user_id)
        ).first()

        if not prefs:
            # Return defaults
            return self._get_default_weights()

        return {
            "weight_time": prefs.weight_time,
            "weight_travel": prefs.weight_travel,
            "weight_price": prefs.weight_price,
            "weight_novelty": prefs.weight_novelty,
            "weight_quality": prefs.weight_quality,
            "weight_nutrition": prefs.weight_nutrition,
        }

    def set_recommendation_weights(self, user_id: int, weights: dict) -> dict:
        """Customize recommendation weights."""
        # Validate weights sum to 1.0
        total = sum(weights.values())
        if not 0.99 <= total <= 1.01:
            return {"status": "error", "message": f"Weights must sum to 1.0, got {total}"}

        prefs = self.session.exec(
            select(UserPreference).where(UserPreference.user_id == user_id)
        ).first()

        if prefs:
            prefs.weight_time = weights.get("weight_time", prefs.weight_time)
            prefs.weight_travel = weights.get("weight_travel", prefs.weight_travel)
            prefs.weight_price = weights.get("weight_price", prefs.weight_price)
            prefs.weight_novelty = weights.get("weight_novelty", prefs.weight_novelty)
            prefs.weight_quality = weights.get("weight_quality", prefs.weight_quality)
            prefs.weight_nutrition = weights.get("weight_nutrition", prefs.weight_nutrition)
        else:
            prefs = UserPreference(user_id=user_id, **weights)
            self.session.add(prefs)

        self.session.commit()

        return {"status": "saved", "weights": weights}

    def get_user_preferences(self, user_id: int) -> dict:
        """Get personalization preferences."""
        prefs = self.session.exec(
            select(UserPreference).where(UserPreference.user_id == user_id)
        ).first()

        if not prefs:
            return self._get_default_preferences()

        return {
            "prefer_new_places": prefs.prefer_new_places,
            "prefer_highly_rated": prefs.prefer_highly_rated,
            "cuisine_bias": prefs.cuisine_bias,
        }

    def update_preferences(self, user_id: int, preferences: dict) -> dict:
        """Update personalization preferences."""
        prefs = self.session.exec(
            select(UserPreference).where(UserPreference.user_id == user_id)
        ).first()

        if prefs:
            prefs.prefer_new_places = preferences.get("prefer_new_places", prefs.prefer_new_places)
            prefs.prefer_highly_rated = preferences.get("prefer_highly_rated", prefs.prefer_highly_rated)
            prefs.cuisine_bias = preferences.get("cuisine_bias", prefs.cuisine_bias)
        else:
            prefs = UserPreference(user_id=user_id, **preferences)
            self.session.add(prefs)

        self.session.commit()

        return {"status": "saved", "preferences": preferences}

    def record_feedback(self, user_id: int, recommendation_id: str, liked: bool, reason: str = "") -> None:
        """Record user feedback on recommendation."""
        feedback = RecommendationFeedback(
            user_id=user_id,
            recommendation_id=recommendation_id,
            liked=liked,
            reason=reason,
        )
        self.session.add(feedback)
        self.session.commit()

    def get_cuisine_preferences(self, user_id: int, days: int = 30) -> dict:
        """Get cuisine preferences from meal history."""
        start_date = date.today() - timedelta(days=days)

        stmt = select(MealHistory).where(
            MealHistory.user_id == user_id,
            MealHistory.date >= start_date,
        )

        history = self.session.exec(stmt).all()

        cuisine_counts = {}
        for meal in history:
            if meal.restaurant_id:
                restaurant = self.session.get(Restaurant, meal.restaurant_id)
                if restaurant and restaurant.cuisine:
                    cuisine = restaurant.cuisine
                    cuisine_counts[cuisine] = cuisine_counts.get(cuisine, 0) + 1

        # Sort by frequency
        sorted_cuisines = sorted(cuisine_counts.items(), key=lambda x: x[1], reverse=True)

        return {
            "period_days": days,
            "top_cuisines": [
                {"cuisine": c, "count": count, "percentage": round((count / len(history) * 100) if history else 0, 1)}
                for c, count in sorted_cuisines
            ],
        }

    def calculate_user_profile(self, user_id: int) -> dict:
        """Calculate user profile from history."""
        history = self.session.exec(
            select(MealHistory).where(MealHistory.user_id == user_id)
        ).all()

        if not history:
            return {"status": "insufficient_data"}

        # Calculate preferences
        avg_cost = sum(m.cost for m in history) / len(history) if history else 0
        rated_meals = [m for m in history if m.rating]
        avg_rating_given = sum(m.rating for m in rated_meals) / len(rated_meals) if rated_meals else 0

        # Cuisine preferences
        cuisine_counts = {}
        for meal in history:
            if meal.restaurant_id:
                restaurant = self.session.get(Restaurant, meal.restaurant_id)
                if restaurant and restaurant.cuisine:
                    cuisine_counts[restaurant.cuisine] = cuisine_counts.get(restaurant.cuisine, 0) + 1

        top_cuisine = max(cuisine_counts, key=cuisine_counts.get) if cuisine_counts else None

        return {
            "meals_history": len(history),
            "avg_cost_per_meal": round(avg_cost, 2),
            "avg_user_rating": round(avg_rating_given, 1),
            "top_cuisine": top_cuisine,
            "cuisine_diversity": len(cuisine_counts),
        }

    def _get_default_weights(self) -> dict:
        """Default recommendation weights."""
        return {
            "weight_time": 0.20,
            "weight_travel": 0.15,
            "weight_price": 0.18,
            "weight_novelty": 0.17,
            "weight_quality": 0.15,
            "weight_nutrition": 0.15,
        }

    def _get_default_preferences(self) -> dict:
        """Default preferences."""
        return {
            "prefer_new_places": True,
            "prefer_highly_rated": True,
            "cuisine_bias": None,
        }
