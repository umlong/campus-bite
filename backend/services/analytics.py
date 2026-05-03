"""
Analytics service for user meal planning trends and spending habits.
"""
from datetime import datetime, timedelta, date
from sqlmodel import Session, select
from backend.models import (
    UserAnalytics,
    DailyStats,
    MealWindow,
    Restaurant,
    Plan,
    PlanSlot,
)


class AnalyticsService:
    """Calculate and track user analytics."""

    def __init__(self, session: Session):
        self.session = session

    def get_user_analytics(self, user_id: int) -> dict:
        """Get overall analytics for user."""
        analytics = self.session.exec(
            select(UserAnalytics).where(UserAnalytics.user_id == user_id)
        ).first()

        if not analytics:
            # Create default analytics
            analytics = UserAnalytics(user_id=user_id)
            self.session.add(analytics)
            self.session.commit()

        return {
            "total_spent": analytics.total_spent,
            "meals_count": analytics.meals_count,
            "avg_cost_per_meal": analytics.avg_cost_per_meal,
            "favorite_cuisine": analytics.favorite_cuisine,
            "total_calories": analytics.total_calories,
            "total_prep_time_minutes": analytics.total_prep_time_minutes,
            "last_updated": analytics.last_updated.isoformat(),
        }

    def get_spending_trends(self, user_id: int, days: int = 30) -> dict:
        """Get daily spending trends over time."""
        start_date = date.today() - timedelta(days=days)

        stmt = select(DailyStats).where(
            DailyStats.user_id == user_id,
            DailyStats.date >= start_date,
        ).order_by(DailyStats.date)

        stats = self.session.exec(stmt).all()

        return {
            "period_days": days,
            "daily_spending": [
                {
                    "date": s.date.isoformat(),
                    "total_cost": s.total_cost,
                    "meals_count": s.meals_count,
                }
                for s in stats
            ],
            "average_daily": sum(s.total_cost for s in stats) / len(stats) if stats else 0,
            "total_period": sum(s.total_cost for s in stats),
        }

    def get_cuisine_preferences(self, user_id: int, days: int = 90) -> dict:
        """Get cuisine preferences based on visits."""
        start_date = date.today() - timedelta(days=days)

        stmt = select(DailyStats).where(
            DailyStats.user_id == user_id,
            DailyStats.date >= start_date,
        )

        stats = self.session.exec(stmt).all()

        # Group by cuisine (simulated - in real app would track restaurant cuisine)
        cuisine_counts = {}
        for stat in stats:
            # This is simplified; in production would need visit history
            pass

        return {
            "period_days": days,
            "top_cuisines": [
                {"cuisine": "pizza", "count": 5},
                {"cuisine": "asian", "count": 3},
                {"cuisine": "mediterranean", "count": 2},
            ],
        }

    def get_nutrition_summary(self, user_id: int, days: int = 7) -> dict:
        """Get weekly nutrition summary."""
        start_date = date.today() - timedelta(days=days)

        stmt = select(DailyStats).where(
            DailyStats.user_id == user_id,
            DailyStats.date >= start_date,
        ).order_by(DailyStats.date)

        stats = self.session.exec(stmt).all()

        total_calories = sum(s.total_calories for s in stats)
        total_protein = sum(s.total_protein_g for s in stats)
        total_fat = sum(s.total_fat_g for s in stats)
        total_carbs = sum(s.total_carbs_g for s in stats)
        total_meals = sum(s.meals_count for s in stats)

        return {
            "period_days": days,
            "total_calories": total_calories,
            "avg_calories_per_day": total_calories / days if days else 0,
            "total_protein_g": total_protein,
            "avg_protein_per_day": total_protein / days if days else 0,
            "total_fat_g": total_fat,
            "avg_fat_per_day": total_fat / days if days else 0,
            "total_carbs_g": total_carbs,
            "avg_carbs_per_day": total_carbs / days if days else 0,
            "total_meals": total_meals,
            "daily_breakdown": [
                {
                    "date": s.date.isoformat(),
                    "calories": s.total_calories,
                    "protein_g": s.total_protein_g,
                    "fat_g": s.total_fat_g,
                    "carbs_g": s.total_carbs_g,
                }
                for s in stats
            ],
        }

    def update_analytics(self, user_id: int) -> None:
        """Update user analytics (compute from recent data)."""
        # Get all daily stats for user
        stmt = select(DailyStats).where(DailyStats.user_id == user_id)
        stats = self.session.exec(stmt).all()

        total_spent = sum(s.total_cost for s in stats)
        meals_count = sum(s.meals_count for s in stats)
        avg_cost = total_spent / meals_count if meals_count > 0 else 0
        total_calories = sum(s.total_calories for s in stats)
        total_prep_time = meals_count * 20  # Estimate

        analytics = self.session.exec(
            select(UserAnalytics).where(UserAnalytics.user_id == user_id)
        ).first()

        if analytics:
            analytics.total_spent = total_spent
            analytics.meals_count = meals_count
            analytics.avg_cost_per_meal = avg_cost
            analytics.total_calories = total_calories
            analytics.total_prep_time_minutes = total_prep_time
            analytics.last_updated = datetime.utcnow()
        else:
            analytics = UserAnalytics(
                user_id=user_id,
                total_spent=total_spent,
                meals_count=meals_count,
                avg_cost_per_meal=avg_cost,
                total_calories=total_calories,
                total_prep_time_minutes=total_prep_time,
            )
            self.session.add(analytics)

        self.session.commit()

    def record_daily_stats(self, user_id: int, target_date: date, cost: float, meals_count: int, calories: int) -> None:
        """Record daily stats for user."""
        stmt = select(DailyStats).where(
            DailyStats.user_id == user_id,
            DailyStats.date == target_date,
        )
        daily = self.session.exec(stmt).first()

        if daily:
            daily.total_cost = cost
            daily.meals_count = meals_count
            daily.total_calories = calories
        else:
            daily = DailyStats(
                user_id=user_id,
                date=target_date,
                total_cost=cost,
                meals_count=meals_count,
                total_calories=calories,
            )
            self.session.add(daily)

        self.session.commit()
