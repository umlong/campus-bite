"""
Export service for meal plans, shopping lists, calendar integration.
"""
from datetime import datetime, timedelta, date
from sqlmodel import Session, select
from backend.models import MealWindow, Restaurant, Recipe, RecipeIngredient, Ingredient
import json


class ExportService:
    """Export meal plans and data in various formats."""

    def __init__(self, session: Session):
        self.session = session

    def generate_meal_plan_summary(self, user_id: int, week_start: date) -> dict:
        """Generate meal plan summary for the week."""
        week_end = week_start + timedelta(days=7)

        stmt = select(MealWindow).where(
            MealWindow.user_id == user_id,
            MealWindow.start >= datetime.combine(week_start, datetime.min.time()),
            MealWindow.start < datetime.combine(week_end, datetime.min.time()),
        ).order_by(MealWindow.start)

        windows = self.session.exec(stmt).all()

        plan = []
        total_cost = 0

        for window in windows:
            # Simplified - in real app would have selected restaurant/recipe
            plan.append({
                "date": window.start.date().isoformat(),
                "time": window.start.time().isoformat(),
                "duration_minutes": window.available_minutes,
                "restaurant": "To be selected",
                "cost": 0,
            })

        return {
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "meal_count": len(windows),
            "total_cost": total_cost,
            "plan": plan,
        }

    def generate_ical_content(self, user_id: int, week_start: date) -> str:
        """Generate iCalendar format for meal windows."""
        week_end = week_start + timedelta(days=7)

        stmt = select(MealWindow).where(
            MealWindow.user_id == user_id,
            MealWindow.start >= datetime.combine(week_start, datetime.min.time()),
            MealWindow.start < datetime.combine(week_end, datetime.min.time()),
        ).order_by(MealWindow.start)

        windows = self.session.exec(stmt).all()

        # Build iCalendar
        ical_lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Campus Bites//Meal Planner//EN",
            "CALSCALE:GREGORIAN",
        ]

        for i, window in enumerate(windows):
            start_str = window.start.strftime("%Y%m%dT%H%M%S")
            end_str = window.end.strftime("%Y%m%dT%H%M%S")

            ical_lines.extend([
                "BEGIN:VEVENT",
                f"UID:meal-{user_id}-{i}@campusbites.local",
                f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}",
                f"DTSTART:{start_str}",
                f"DTEND:{end_str}",
                f"SUMMARY:Meal Window",
                f"DESCRIPTION:Meal available - {window.available_minutes} minutes",
                "END:VEVENT",
            ])

        ical_lines.append("END:VCALENDAR")

        return "\n".join(ical_lines)

    def generate_shopping_list_text(self, recipe_ids: list, servings_map: dict) -> str:
        """Generate human-readable shopping list."""
        lines = [
            "=== CAMPUS BITES SHOPPING LIST ===",
            f"Date: {date.today().isoformat()}",
            "",
        ]

        ingredients_by_category = {}

        for recipe_id in recipe_ids:
            recipe = self.session.get(Recipe, recipe_id)
            if not recipe:
                continue

            servings = servings_map.get(recipe_id, 1)

            # Get ingredients
            stmt = select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
            recipe_ingredients = self.session.exec(stmt).all()

            for ri in recipe_ingredients:
                ingredient = self.session.get(Ingredient, ri.ingredient_id)
                if ingredient:
                    category = ingredient.category or "Other"
                    if category not in ingredients_by_category:
                        ingredients_by_category[category] = []

                    total_qty = ri.quantity_g * servings
                    ingredients_by_category[category].append({
                        "name": ingredient.name,
                        "quantity_g": total_qty,
                    })

        # Format by category
        for category in sorted(ingredients_by_category.keys()):
            lines.append(f"\n[{category.upper()}]")
            for item in ingredients_by_category[category]:
                lines.append(f"  ☐ {item['name']} - {item['quantity_g']}g")

        lines.extend([
            "",
            "=== END OF LIST ===",
            "",
        ])

        return "\n".join(lines)

    def generate_weekly_email_summary(self, user_id: int, week_start: date) -> str:
        """Generate email-friendly summary."""
        plan = self.generate_meal_plan_summary(user_id, week_start)

        email_text = f"""
        <h1>Your Campus Bites Weekly Plan</h1>

        <p>Week of {week_start.isoformat()}</p>

        <h2>Summary</h2>
        <ul>
            <li>Total Meals: {plan['meal_count']}</li>
            <li>Estimated Cost: ${plan['total_cost']:.2f}</li>
        </ul>

        <h2>Your Meal Plan</h2>
        <table border="1" cellpadding="10">
            <tr>
                <th>Date</th>
                <th>Time</th>
                <th>Duration</th>
                <th>Restaurant</th>
                <th>Cost</th>
            </tr>
        """

        for meal in plan['plan']:
            email_text += f"""
            <tr>
                <td>{meal['date']}</td>
                <td>{meal['time']}</td>
                <td>{meal['duration_minutes']} min</td>
                <td>{meal['restaurant']}</td>
                <td>${meal['cost']:.2f}</td>
            </tr>
            """

        email_text += """
        </table>

        <p>Log in to Campus Bites to finalize your meal selections!</p>
        """

        return email_text

    def get_export_formats(self) -> dict:
        """Get available export formats."""
        return {
            "formats": [
                {
                    "name": "PDF",
                    "description": "Printable meal plan with recipes",
                    "file_extension": ".pdf",
                },
                {
                    "name": "iCalendar",
                    "description": "Import into any calendar app",
                    "file_extension": ".ics",
                },
                {
                    "name": "Text",
                    "description": "Plain text shopping list",
                    "file_extension": ".txt",
                },
                {
                    "name": "JSON",
                    "description": "Structured data export",
                    "file_extension": ".json",
                },
            ]
        }
