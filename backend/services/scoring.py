from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from sqlmodel import Session, select
from backend.models import Restaurant, MealWindow, Visit, UserPreferences
from .geocoder import haversine_distance, walking_time_minutes


class ScoringEngine:
    """Multi-factor scoring for restaurant recommendations."""

    def __init__(self, session: Session):
        self.session = session

    def score_candidates(
        self,
        candidates: List[Tuple[Restaurant, float, str]],  # (restaurant, walk_mins, reason)
        meal_window: MealWindow,
        budget_per_meal: float = 15.0,
        weights: Optional[Dict[str, float]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Score candidates and return ranked list with breakdown.

        weights: dict of {factor: weight}
        - time_fit: how well window duration matches restaurant type
        - travel_penalty: walking distance penalty
        - price_fit: alignment with budget
        - novelty_bonus: preference for variety (penalize recent visits)
        - quality_bonus: rating and rating count
        """
        # Default weights (sum to 1.0)
        if weights is None:
            weights = {
                "time_fit": 0.20,
                "travel_penalty": 0.15,
                "price_fit": 0.18,
                "novelty_bonus": 0.17,
                "quality_bonus": 0.15,
                "nutrition_fit": 0.15,  # NEW: nutrition alignment
            }

        scored = []
        for restaurant, walk_mins, reason in candidates:
            breakdown = {}

            # Score: Time Fit (0-1)
            # Tight window (<20 min) favors fast food/casual
            # Relaxed window (>45 min) favors all types
            available_minutes = meal_window.available_minutes
            time_score = self._score_time_fit(available_minutes, restaurant)
            breakdown["time_fit"] = time_score

            # Score: Travel Penalty (0-1, lower is better)
            # Penalize long walks; prefer <5 min walks
            travel_score = self._score_travel(walk_mins, available_minutes)
            breakdown["travel_penalty"] = travel_score

            # Score: Price Fit (0-1)
            # Higher tier = more expensive; prefer matches budget
            price_score = self._score_price(restaurant.price_tier, budget_per_meal)
            breakdown["price_fit"] = price_score

            # Score: Novelty (0-1, higher = rarer to visit)
            novelty_score = self._score_novelty(restaurant.id)
            breakdown["novelty_bonus"] = novelty_score

            # Score: Quality (0-1)
            quality_score = self._score_quality(restaurant.rating, restaurant.rating_count)
            breakdown["quality_bonus"] = quality_score

            # Score: Nutrition (0-1) - NEW
            # Get user diet info from meal_window
            user_preferences = self.session.exec(
                select(UserPreferences).where(UserPreferences.user_id == meal_window.user_id)
            ).first()
            diet = user_preferences.diet if user_preferences else "omnivore"
            allergens = user_preferences.allergens if user_preferences else ""
            nutrition_score = self._score_nutrition(restaurant, diet, allergens)
            breakdown["nutrition_fit"] = nutrition_score

            # Weighted total
            total_score = (
                weights["time_fit"] * time_score
                + weights["travel_penalty"] * travel_score
                + weights["price_fit"] * price_score
                + weights["novelty_bonus"] * novelty_score
                + weights["quality_bonus"] * quality_score
                + weights.get("nutrition_fit", 0.15) * nutrition_score
            )

            # Reason summary
            reason_text = self._generate_reason(breakdown, restaurant, walk_mins)

            scored.append({
                "restaurant": restaurant,
                "score": total_score,
                "breakdown": breakdown,
                "reason": reason_text,
                "walk_minutes": walk_mins,
            })

        # Sort by score descending
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored

    def _score_time_fit(self, available_minutes: int, restaurant: Restaurant) -> float:
        """Score how well restaurant type fits window duration."""
        # Quick heuristic based on restaurant type (cuisine)
        # Fast food / casual: good for short windows
        # Sit-down: better for longer windows

        fast_cuisines = ["pizza", "mexican", "fast", "sandwich", "burger"]
        casual_cuisines = ["salad", "bowl", "noodle", "asian"]
        sit_down_cuisines = ["ramen", "tavern", "deli"]

        restaurant_cuisine = restaurant.cuisine.lower()

        if available_minutes < 25:
            # Tight window: prefer fast
            if any(c in restaurant_cuisine for c in fast_cuisines):
                return 1.0
            elif any(c in restaurant_cuisine for c in casual_cuisines):
                return 0.7
            else:
                return 0.4
        elif available_minutes < 45:
            # Medium window: prefer casual
            if any(c in restaurant_cuisine for c in casual_cuisines):
                return 1.0
            elif any(c in restaurant_cuisine for c in fast_cuisines):
                return 0.8
            else:
                return 0.6
        else:
            # Relaxed window: all types work
            return 0.9

    def _score_travel(self, walk_minutes: float, available_minutes: int) -> float:
        """Score travel distance (lower walk time is better)."""
        # Ideal: < 5 minutes
        # Acceptable: < 10 minutes
        # Acceptable: < 15 minutes
        # Bad: > 15 minutes

        if walk_minutes < 5:
            return 1.0
        elif walk_minutes < 10:
            return 0.85
        elif walk_minutes < 15:
            return 0.7
        else:
            # Penalize if walk takes > 50% of available time
            walk_ratio = walk_minutes / (available_minutes / 2)
            return max(0.2, 1.0 - walk_ratio)

    def _score_price(self, price_tier: int, budget_per_meal: float) -> float:
        """Score price alignment with budget."""
        # Estimate cost from tier
        # Tier 1: ~$5-8
        # Tier 2: ~$10-15
        # Tier 3: ~$15-20
        # Tier 4: ~$20+

        tier_avg = {1: 6.5, 2: 12.5, 3: 17.5, 4: 25.0}
        estimated_cost = tier_avg.get(price_tier, 12.5)

        # Prefer within 20% of budget
        if abs(estimated_cost - budget_per_meal) / budget_per_meal < 0.2:
            return 1.0
        # Accept within 50% of budget
        elif abs(estimated_cost - budget_per_meal) / budget_per_meal < 0.5:
            return 0.8
        # Over budget
        elif estimated_cost > budget_per_meal:
            return max(0.3, 1.0 - (estimated_cost - budget_per_meal) / budget_per_meal)
        else:
            return 0.9  # Under budget is ok

    def _score_novelty(self, restaurant_id: int) -> float:
        """Score novelty: penalize recently visited places."""
        # Query recent visits (last 7 days)
        from datetime import timedelta

        recent_cutoff = datetime.utcnow() - timedelta(days=7)
        recent_visits = self.session.exec(
            select(Visit).where(
                Visit.restaurant_id == restaurant_id,
                Visit.visited_at > recent_cutoff,
            )
        ).all()

        visit_count = len(recent_visits)

        # No visits in 7 days: full novelty
        if visit_count == 0:
            return 1.0
        # 1 visit: slight penalty
        elif visit_count == 1:
            return 0.8
        # 2+ visits: more penalty
        else:
            return max(0.4, 1.0 - visit_count * 0.15)

    def _score_quality(self, rating: Optional[float], rating_count: Optional[int]) -> float:
        """Score quality based on rating and review count."""
        if not rating:
            return 0.5  # Unknown quality = middle score

        # Scale rating to 0-1 (assuming 3-5 star scale)
        normalized_rating = (rating - 3.0) / 2.0
        normalized_rating = max(0.0, min(1.0, normalized_rating))

        # Boost confidence with more reviews
        confidence_bonus = 0.0
        if rating_count:
            if rating_count > 200:
                confidence_bonus = 0.1
            elif rating_count > 100:
                confidence_bonus = 0.05

        return min(1.0, normalized_rating + confidence_bonus)

    def _score_nutrition(self, restaurant: Restaurant, user_diet: str, user_allergens: str) -> float:
        """
        Score nutrition alignment (0-1).
        - Match user diet (vegetarian/vegan)
        - No allergen conflicts
        """
        score = 0.8  # baseline

        # Check diet match
        if user_diet == "vegetarian" and not restaurant.vegetarian:
            score -= 0.2
        if user_diet == "vegan" and not restaurant.vegan:
            score -= 0.25

        # Check allergens
        if restaurant.allergens and user_allergens:
            restaurant_allergens = set(
                a.strip().lower() for a in restaurant.allergens.split(",")
            )
            user_allergen_set = set(
                a.strip().lower() for a in user_allergens.split(",") if a.strip()
            )
            conflicts = restaurant_allergens & user_allergen_set
            score -= len(conflicts) * 0.15

        # Clamp 0-1
        return max(0.0, min(1.0, score))

    def _generate_reason(self, breakdown: Dict, restaurant: Restaurant, walk_mins: float) -> str:
        """Generate human-readable reason for recommendation."""
        reasons = []

        # Top factors
        factors = [
            ("time_fit", "Great for your schedule"),
            ("quality_bonus", "Highly rated"),
            ("price_fit", "Fits your budget"),
            ("travel_penalty", "Nearby"),
            ("novelty_bonus", "Something new"),
            ("nutrition_fit", "Matches your diet"),
        ]

        # Find top 2-3 factors
        sorted_factors = sorted(breakdown.items(), key=lambda x: x[1], reverse=True)[:2]
        for factor, score in sorted_factors:
            for factor_name, reason_text in factors:
                if factor_name == factor:
                    reasons.append(reason_text)

        reasons.append(f"{walk_mins:.0f} min walk away")

        return " • ".join(reasons)
