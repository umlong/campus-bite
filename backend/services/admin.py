"""
Admin analytics and metrics service.
"""
from datetime import datetime, timedelta, date
from sqlmodel import Session, select, func
from backend.models import (
    User,
    UserAnalytics,
    DailyStats,
    Restaurant,
    Review,
    Recipe,
    Visit,
)


class AdminService:
    """Admin dashboard metrics and analytics."""

    def __init__(self, session: Session):
        self.session = session

    def get_user_metrics(self) -> dict:
        """Get overall user metrics."""
        # Total users
        total_users = len(self.session.exec(select(User)).all())

        # Active users (past 7 days)
        week_ago = date.today() - timedelta(days=7)
        active_stmt = select(DailyStats).where(DailyStats.date >= week_ago)
        active_users_set = set(s.user_id for s in self.session.exec(active_stmt).all())
        active_users_7d = len(active_users_set)

        # Active users (past 30 days)
        month_ago = date.today() - timedelta(days=30)
        active_stmt = select(DailyStats).where(DailyStats.date >= month_ago)
        active_users_set = set(s.user_id for s in self.session.exec(active_stmt).all())
        active_users_30d = len(active_users_set)

        return {
            "total_users": total_users,
            "active_users_7d": active_users_7d,
            "active_users_30d": active_users_30d,
            "activation_rate_7d": round((active_users_7d / total_users * 100) if total_users else 0, 2),
            "activation_rate_30d": round((active_users_30d / total_users * 100) if total_users else 0, 2),
        }

    def get_popular_restaurants(self, limit: int = 10) -> list:
        """Get most visited/recommended restaurants."""
        # Get restaurants with visit counts
        stmt = select(Restaurant, func.count(Visit.id)).group_by(Restaurant.id)
        results = self.session.exec(stmt).all()

        # Get reviews for rating
        restaurants_data = []
        for rest, visit_count in results:
            review_stmt = select(func.avg(Review.rating)).where(Review.restaurant_id == rest.id)
            avg_rating = self.session.exec(review_stmt).first()

            restaurants_data.append({
                "id": rest.id,
                "name": rest.name,
                "cuisine": rest.cuisine,
                "visits": visit_count or 0,
                "avg_rating": round(avg_rating, 1) if avg_rating else None,
                "price_tier": rest.price_tier,
            })

        # Sort by visit count
        restaurants_data.sort(key=lambda x: x["visits"], reverse=True)

        return restaurants_data[:limit]

    def get_popular_recipes(self, limit: int = 10) -> list:
        """Get most popular recipes."""
        recipes = self.session.exec(select(Recipe)).all()

        recipe_data = []
        for recipe in recipes:
            recipe_data.append({
                "id": recipe.id,
                "name": recipe.name,
                "diet": recipe.diet,
                "prep_minutes": recipe.prep_minutes,
                "cost_per_serving": recipe.cost_per_serving,
                "cuisine_type": recipe.name.split()[0] if recipe.name.split() else "Other",
            })

        return recipe_data[:limit]

    def get_spending_stats(self) -> dict:
        """Get aggregate spending statistics."""
        stats = self.session.exec(select(DailyStats)).all()

        if not stats:
            return {
                "total_spent": 0,
                "avg_spend": 0,
                "total_meals": 0,
                "avg_cost_per_meal": 0,
            }

        total_spent = sum(s.total_cost for s in stats)
        total_meals = sum(s.meals_count for s in stats)
        avg_cost_per_meal = total_spent / total_meals if total_meals else 0

        return {
            "total_spent": round(total_spent, 2),
            "avg_spend_per_user": round(total_spent / len(set(s.user_id for s in stats)) if stats else 0, 2),
            "total_meals": total_meals,
            "avg_cost_per_meal": round(avg_cost_per_meal, 2),
        }

    def get_diet_trends(self) -> dict:
        """Get popular dietary preferences."""
        from backend.models import UserPreferences

        prefs = self.session.exec(select(UserPreferences)).all()

        diet_counts = {}
        for pref in prefs:
            diet = pref.diet or "omnivore"
            diet_counts[diet] = diet_counts.get(diet, 0) + 1

        total = len(prefs)

        return {
            "trends": [
                {
                    "diet": diet,
                    "count": count,
                    "percentage": round((count / total * 100) if total else 0, 1),
                }
                for diet, count in sorted(diet_counts.items(), key=lambda x: x[1], reverse=True)
            ],
            "total_users": total,
        }

    def get_allergen_stats(self) -> dict:
        """Get common allergens among users."""
        from backend.models import UserPreferences

        prefs = self.session.exec(select(UserPreferences)).all()

        allergen_counts = {}
        for pref in prefs:
            if pref.allergens:
                allergens = [a.strip() for a in pref.allergens.split(",")]
                for allergen in allergens:
                    allergen_counts[allergen] = allergen_counts.get(allergen, 0) + 1

        total_users = len(prefs)

        return {
            "allergens": [
                {
                    "allergen": allergen,
                    "count": count,
                    "percentage_of_users": round((count / total_users * 100), 1),
                }
                for allergen, count in sorted(allergen_counts.items(), key=lambda x: x[1], reverse=True)
            ],
            "users_with_allergens": len([p for p in prefs if p.allergens]),
            "total_users": total_users,
        }

    def get_engagement_metrics(self) -> dict:
        """Get engagement metrics."""
        analytics = self.session.exec(select(UserAnalytics)).all()

        if not analytics:
            return {
                "avg_meals_per_user": 0,
                "avg_spend_per_user": 0,
                "users_with_plans": 0,
            }

        total_meals = sum(a.meals_count for a in analytics)
        total_spent = sum(a.total_spent for a in analytics)
        active_users = len([a for a in analytics if a.meals_count > 0])

        return {
            "avg_meals_per_user": round(total_meals / len(analytics) if analytics else 0, 1),
            "avg_spend_per_user": round(total_spent / len(analytics) if analytics else 0, 2),
            "users_with_plans": active_users,
            "engagement_rate": round((active_users / len(analytics) * 100) if analytics else 0, 1),
        }

    def get_full_dashboard(self) -> dict:
        """Get all dashboard metrics."""
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "user_metrics": self.get_user_metrics(),
            "spending_stats": self.get_spending_stats(),
            "diet_trends": self.get_diet_trends(),
            "allergen_stats": self.get_allergen_stats(),
            "engagement": self.get_engagement_metrics(),
            "top_restaurants": self.get_popular_restaurants(5),
            "top_recipes": self.get_popular_recipes(5),
        }
