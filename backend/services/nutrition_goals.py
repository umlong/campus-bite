"""
Nutrition goals tracking service.
"""
from datetime import date, timedelta
from sqlmodel import Session, select
from backend.models import UserNutritionGoals, DailyNutrition


class NutritionGoalsService:
    """Track daily nutrition against user goals."""

    def __init__(self, session: Session):
        self.session = session

    def set_nutrition_goals(
        self,
        user_id: int,
        daily_calories: int = 2000,
        daily_protein_g: float = 50.0,
        daily_fat_g: float = 65.0,
        daily_carbs_g: float = 300.0,
    ) -> dict:
        """Set nutrition targets for user."""
        goals = self.session.exec(
            select(UserNutritionGoals).where(UserNutritionGoals.user_id == user_id)
        ).first()

        if goals:
            goals.daily_calories = daily_calories
            goals.daily_protein_g = daily_protein_g
            goals.daily_fat_g = daily_fat_g
            goals.daily_carbs_g = daily_carbs_g
        else:
            goals = UserNutritionGoals(
                user_id=user_id,
                daily_calories=daily_calories,
                daily_protein_g=daily_protein_g,
                daily_fat_g=daily_fat_g,
                daily_carbs_g=daily_carbs_g,
            )
            self.session.add(goals)

        self.session.commit()

        return {
            "status": "saved",
            "daily_calories": daily_calories,
            "daily_protein_g": daily_protein_g,
            "daily_fat_g": daily_fat_g,
            "daily_carbs_g": daily_carbs_g,
        }

    def get_nutrition_goals(self, user_id: int) -> dict:
        """Get user's nutrition targets."""
        goals = self.session.exec(
            select(UserNutritionGoals).where(UserNutritionGoals.user_id == user_id)
        ).first()

        if not goals:
            # Return defaults
            return {
                "daily_calories": 2000,
                "daily_protein_g": 50.0,
                "daily_fat_g": 65.0,
                "daily_carbs_g": 300.0,
            }

        return {
            "daily_calories": goals.daily_calories,
            "daily_protein_g": goals.daily_protein_g,
            "daily_fat_g": goals.daily_fat_g,
            "daily_carbs_g": goals.daily_carbs_g,
        }

    def record_meal_nutrition(
        self,
        user_id: int,
        target_date: date,
        calories: int,
        protein_g: float,
        fat_g: float,
        carbs_g: float,
        meals_count: int = 1,
    ) -> dict:
        """Record nutrition for a meal."""
        nutrition = self.session.exec(
            select(DailyNutrition).where(
                DailyNutrition.user_id == user_id,
                DailyNutrition.date == target_date,
            )
        ).first()

        if nutrition:
            nutrition.calories += calories
            nutrition.protein_g += protein_g
            nutrition.fat_g += fat_g
            nutrition.carbs_g += carbs_g
            nutrition.meals_count += meals_count
        else:
            nutrition = DailyNutrition(
                user_id=user_id,
                date=target_date,
                calories=calories,
                protein_g=protein_g,
                fat_g=fat_g,
                carbs_g=carbs_g,
                meals_count=meals_count,
            )
            self.session.add(nutrition)

        self.session.commit()

        return {"status": "recorded", "nutrition": nutrition.dict()}

    def get_daily_progress(self, user_id: int, target_date: date = None) -> dict:
        """Get today's nutrition progress vs goals."""
        if target_date is None:
            target_date = date.today()

        goals = self.session.exec(
            select(UserNutritionGoals).where(UserNutritionGoals.user_id == user_id)
        ).first()

        nutrition = self.session.exec(
            select(DailyNutrition).where(
                DailyNutrition.user_id == user_id,
                DailyNutrition.date == target_date,
            )
        ).first()

        if not goals:
            goals = UserNutritionGoals(user_id=user_id)

        if not nutrition:
            nutrition = DailyNutrition(user_id=user_id, date=target_date)

        return {
            "date": target_date.isoformat(),
            "calories": {
                "current": nutrition.calories,
                "goal": goals.daily_calories,
                "remaining": max(0, goals.daily_calories - nutrition.calories),
                "percentage": (nutrition.calories / goals.daily_calories * 100) if goals.daily_calories else 0,
            },
            "protein_g": {
                "current": nutrition.protein_g,
                "goal": goals.daily_protein_g,
                "remaining": max(0, goals.daily_protein_g - nutrition.protein_g),
                "percentage": (nutrition.protein_g / goals.daily_protein_g * 100) if goals.daily_protein_g else 0,
            },
            "fat_g": {
                "current": nutrition.fat_g,
                "goal": goals.daily_fat_g,
                "remaining": max(0, goals.daily_fat_g - nutrition.fat_g),
                "percentage": (nutrition.fat_g / goals.daily_fat_g * 100) if goals.daily_fat_g else 0,
            },
            "carbs_g": {
                "current": nutrition.carbs_g,
                "goal": goals.daily_carbs_g,
                "remaining": max(0, goals.daily_carbs_g - nutrition.carbs_g),
                "percentage": (nutrition.carbs_g / goals.daily_carbs_g * 100) if goals.daily_carbs_g else 0,
            },
            "meals_count": nutrition.meals_count,
        }

    def get_weekly_summary(self, user_id: int) -> dict:
        """Get weekly progress summary."""
        today = date.today()
        week_start = today - timedelta(days=today.weekday())

        stmt = select(DailyNutrition).where(
            DailyNutrition.user_id == user_id,
            DailyNutrition.date >= week_start,
            DailyNutrition.date <= today,
        ).order_by(DailyNutrition.date)

        daily_records = self.session.exec(stmt).all()

        goals = self.session.exec(
            select(UserNutritionGoals).where(UserNutritionGoals.user_id == user_id)
        ).first()

        if not goals:
            goals = UserNutritionGoals(user_id=user_id)

        total_calories = sum(d.calories for d in daily_records)
        total_protein = sum(d.protein_g for d in daily_records)
        total_fat = sum(d.fat_g for d in daily_records)
        total_carbs = sum(d.carbs_g for d in daily_records)
        days_count = len(daily_records)

        return {
            "week_start": week_start.isoformat(),
            "week_end": today.isoformat(),
            "days_tracked": days_count,
            "total_calories": total_calories,
            "avg_calories_per_day": total_calories / days_count if days_count else 0,
            "weekly_goal_calories": goals.daily_calories * 7,
            "total_protein_g": total_protein,
            "avg_protein_per_day": total_protein / days_count if days_count else 0,
            "weekly_goal_protein_g": goals.daily_protein_g * 7,
            "daily_breakdown": [
                {
                    "date": d.date.isoformat(),
                    "calories": d.calories,
                    "protein_g": d.protein_g,
                    "fat_g": d.fat_g,
                    "carbs_g": d.carbs_g,
                }
                for d in daily_records
            ],
        }
