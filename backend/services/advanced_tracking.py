"""
Advanced tracking services - budget forecasting, dietary goals, meal history, accessibility.
"""
from datetime import datetime, timedelta, date
from sqlmodel import Session, select
from backend.models import (
    BudgetForecast,
    MonthlyDietaryGoals,
    MealHistory,
    SavedWeek,
    RestaurantAccessibility,
)


class BudgetForecastingService:
    """Predict and forecast user spending."""

    def __init__(self, session: Session):
        self.session = session

    def forecast_monthly_spending(self, user_id: int, month: str = None) -> dict:
        """Forecast monthly spending (YYYY-MM)."""
        if month is None:
            today = date.today()
            month = f"{today.year}-{today.month:02d}"

        # Get historical spending for prediction
        stmt = select(BudgetForecast).where(
            BudgetForecast.user_id == user_id,
            BudgetForecast.year_month < month,
        ).order_by(BudgetForecast.year_month.desc()).limit(6)

        history = self.session.exec(stmt).all()

        # Simple linear regression
        if len(history) >= 2:
            recent_avg = sum(h.actual_spend for h in history[:3]) / min(3, len(history)) if history else 0
            trend_spends = [h.actual_spend for h in history]
            trend = "stable"
            if len(trend_spends) >= 2:
                if trend_spends[0] > trend_spends[-1] * 1.1:
                    trend = "decreasing"
                elif trend_spends[0] < trend_spends[-1] * 0.9:
                    trend = "increasing"

            predicted = recent_avg * 1.05 if trend == "increasing" else recent_avg * 0.95 if trend == "decreasing" else recent_avg
        else:
            predicted = 400.0  # Default estimate
            trend = "stable"

        forecast = self.session.exec(
            select(BudgetForecast).where(
                BudgetForecast.user_id == user_id,
                BudgetForecast.year_month == month,
            )
        ).first()

        if forecast:
            forecast.predicted_spend = predicted
            forecast.trend = trend
            forecast.confidence = 0.8 if len(history) >= 3 else 0.5
        else:
            forecast = BudgetForecast(
                user_id=user_id,
                year_month=month,
                predicted_spend=predicted,
                trend=trend,
                confidence=0.8 if len(history) >= 3 else 0.5,
            )
            self.session.add(forecast)

        self.session.commit()

        return {
            "month": month,
            "predicted_spend": round(predicted, 2),
            "trend": trend,
            "confidence": forecast.confidence,
        }

    def set_budget_goal(self, user_id: int, month: str, goal: float) -> dict:
        """Set budget goal for month."""
        forecast = self.session.exec(
            select(BudgetForecast).where(
                BudgetForecast.user_id == user_id,
                BudgetForecast.year_month == month,
            )
        ).first()

        if forecast:
            forecast.budget_goal = goal
        else:
            forecast = BudgetForecast(
                user_id=user_id,
                year_month=month,
                budget_goal=goal,
                predicted_spend=goal,
            )
            self.session.add(forecast)

        self.session.commit()

        return {"status": "saved", "goal": goal}


class DietaryGoalsService:
    """Track monthly dietary goals."""

    def __init__(self, session: Session):
        self.session = session

    def set_monthly_goals(
        self,
        user_id: int,
        month: str = None,
        target_meals: int = 60,
        target_calories: int = 120000,
        target_protein_g: float = 3000,
    ) -> dict:
        """Set monthly nutrition targets."""
        if month is None:
            today = date.today()
            month = f"{today.year}-{today.month:02d}"

        goals = self.session.exec(
            select(MonthlyDietaryGoals).where(
                MonthlyDietaryGoals.user_id == user_id,
                MonthlyDietaryGoals.year_month == month,
            )
        ).first()

        if goals:
            goals.target_meals = target_meals
            goals.target_total_calories = target_calories
            goals.target_total_protein_g = target_protein_g
        else:
            goals = MonthlyDietaryGoals(
                user_id=user_id,
                year_month=month,
                target_meals=target_meals,
                target_total_calories=target_calories,
                target_total_protein_g=target_protein_g,
            )
            self.session.add(goals)

        self.session.commit()

        return {"status": "saved", "month": month}

    def get_monthly_progress(self, user_id: int, month: str = None) -> dict:
        """Get progress toward monthly goals."""
        if month is None:
            today = date.today()
            month = f"{today.year}-{today.month:02d}"

        goals = self.session.exec(
            select(MonthlyDietaryGoals).where(
                MonthlyDietaryGoals.user_id == user_id,
                MonthlyDietaryGoals.year_month == month,
            )
        ).first()

        if not goals:
            return {"status": "no_goals"}

        progress = (goals.actual_meals / goals.target_meals * 100) if goals.target_meals else 0
        goals.progress_percentage = progress
        self.session.commit()

        return {
            "month": month,
            "meals": {
                "target": goals.target_meals,
                "actual": goals.actual_meals,
                "percentage": round(progress, 1),
            },
            "calories": {
                "target": goals.target_total_calories,
                "actual": goals.actual_calories,
                "percentage": round((goals.actual_calories / goals.target_total_calories * 100) if goals.target_total_calories else 0, 1),
            },
            "protein_g": {
                "target": goals.target_total_protein_g,
                "actual": goals.actual_protein_g,
                "percentage": round((goals.actual_protein_g / goals.target_total_protein_g * 100) if goals.target_total_protein_g else 0, 1),
            },
        }


class MealHistoryService:
    """Track meal history and save favorite weeks."""

    def __init__(self, session: Session):
        self.session = session

    def record_meal(
        self,
        user_id: int,
        restaurant_id: int = None,
        recipe_id: int = None,
        cost: float = 0,
        rating: int = None,
        notes: str = "",
    ) -> dict:
        """Record meal in history."""
        meal = MealHistory(
            user_id=user_id,
            restaurant_id=restaurant_id,
            recipe_id=recipe_id,
            date=date.today(),
            cost=cost,
            rating=rating,
            notes=notes,
        )
        self.session.add(meal)
        self.session.commit()

        return {"status": "recorded", "meal_id": meal.id}

    def get_meal_history(self, user_id: int, days: int = 30) -> list:
        """Get recent meal history."""
        start_date = date.today() - timedelta(days=days)

        stmt = select(MealHistory).where(
            MealHistory.user_id == user_id,
            MealHistory.date >= start_date,
        ).order_by(MealHistory.date.desc())

        meals = self.session.exec(stmt).all()

        return [
            {
                "id": m.id,
                "restaurant_id": m.restaurant_id,
                "recipe_id": m.recipe_id,
                "date": m.date.isoformat(),
                "cost": m.cost,
                "rating": m.rating,
                "notes": m.notes,
            }
            for m in meals
        ]

    def save_week(self, user_id: int, name: str, week_start: date, plan_json: str) -> dict:
        """Save meal week for quick reuse."""
        week = SavedWeek(
            user_id=user_id,
            name=name,
            week_start=week_start,
            plan_json=plan_json,
        )
        self.session.add(week)
        self.session.commit()

        return {
            "status": "saved",
            "week_id": week.id,
            "name": name,
        }

    def get_saved_weeks(self, user_id: int) -> list:
        """Get saved weeks."""
        stmt = select(SavedWeek).where(SavedWeek.user_id == user_id)

        weeks = self.session.exec(stmt).all()

        return [
            {
                "id": w.id,
                "name": w.name,
                "week_start": w.week_start.isoformat(),
                "replayed_count": w.replayed_count,
                "created_at": w.created_at.isoformat(),
            }
            for w in weeks
        ]

    def replay_week(self, week_id: int) -> dict:
        """Replay saved week."""
        week = self.session.get(SavedWeek, week_id)

        if not week:
            return {"status": "not_found"}

        week.replayed_count += 1
        self.session.commit()

        return {
            "status": "replayed",
            "plan": week.plan_json,
            "replayed_count": week.replayed_count,
        }


class AccessibilityService:
    """Restaurant accessibility information."""

    def __init__(self, session: Session):
        self.session = session

    def get_accessibility_info(self, restaurant_id: int) -> dict:
        """Get accessibility details for restaurant."""
        access = self.session.exec(
            select(RestaurantAccessibility).where(
                RestaurantAccessibility.restaurant_id == restaurant_id
            )
        ).first()

        if not access:
            return {"status": "no_accessibility_data"}

        return {
            "restaurant_id": restaurant_id,
            "allergens": {
                "common_allergens": access.common_allergens,
                "allergen_warning": access.allergen_warning,
            },
            "accessibility": {
                "wheelchair_accessible": access.wheelchair_accessible,
                "parking": access.parking,
                "public_transport": access.public_transport,
                "outdoor_seating": access.outdoor_seating,
                "indoor_seating": access.indoor_seating,
            },
            "dietary_options": {
                "vegan_count": access.vegan_options_count,
                "vegetarian_count": access.vegetarian_options_count,
                "gluten_free_count": access.gluten_free_options_count,
            },
            "hours": access.hours_json,
        }

    def update_accessibility(self, restaurant_id: int, data: dict) -> dict:
        """Update accessibility info."""
        access = self.session.exec(
            select(RestaurantAccessibility).where(
                RestaurantAccessibility.restaurant_id == restaurant_id
            )
        ).first()

        if access:
            access.wheelchair_accessible = data.get("wheelchair_accessible", access.wheelchair_accessible)
            access.parking = data.get("parking", access.parking)
            access.vegan_options_count = data.get("vegan_options_count", access.vegan_options_count)
            access.vegetarian_options_count = data.get("vegetarian_options_count", access.vegetarian_options_count)
            access.common_allergens = data.get("common_allergens", access.common_allergens)
        else:
            access = RestaurantAccessibility(restaurant_id=restaurant_id, **data)
            self.session.add(access)

        self.session.commit()

        return {"status": "updated", "restaurant_id": restaurant_id}
