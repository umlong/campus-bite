"""
Dining hall menu scraper and caching service.
"""
import json
from datetime import datetime, date, timedelta
from typing import List, Optional
from sqlmodel import Session, select
from backend.models import DiningHallMenu


class DiningHallScraper:
    """Fetch and cache dining hall menus."""

    def __init__(self, session: Session):
        self.session = session

    def should_refresh(self, last_scraped: datetime) -> bool:
        """Check if >24h since last scrape."""
        return (datetime.utcnow() - last_scraped).days >= 1

    async def fetch_and_cache_menus(
        self, dining_hall: Optional[str] = None
    ) -> List[DiningHallMenu]:
        """
        Fetch dining hall menus and cache in database.
        In production, would call UMich dining API.
        For MVP, uses sample data.
        """
        # For now, return cached menus or create sample data
        today = date.today()

        # Check if we have cached data from today
        stmt = select(DiningHallMenu).where(DiningHallMenu.date == today)
        if dining_hall:
            stmt = stmt.where(DiningHallMenu.dining_hall == dining_hall)

        cached_menus = self.session.exec(stmt).all()

        if cached_menus:
            return cached_menus

        # Create sample menus for today
        sample_dining_halls = ["North Quad", "South Quad", "East Quad", "West Quad"]
        sample_meals = {
            "breakfast": [
                {
                    "name": "Scrambled Eggs",
                    "category": "protein",
                    "allergens": ["eggs"],
                },
                {
                    "name": "Whole Wheat Toast",
                    "category": "grains",
                    "allergens": ["gluten"],
                },
                {"name": "Fresh Fruit", "category": "produce", "allergens": []},
            ],
            "lunch": [
                {
                    "name": "Grilled Chicken",
                    "category": "protein",
                    "allergens": [],
                },
                {"name": "Brown Rice", "category": "grains", "allergens": []},
                {
                    "name": "Steamed Broccoli",
                    "category": "produce",
                    "allergens": [],
                },
                {
                    "name": "Vegetarian Pasta",
                    "category": "vegan",
                    "allergens": ["gluten"],
                },
                {"name": "House Salad", "category": "produce", "allergens": []},
            ],
            "dinner": [
                {"name": "Baked Salmon", "category": "protein", "allergens": ["fish"]},
                {"name": "Roasted Vegetables", "category": "produce", "allergens": []},
                {"name": "Quinoa", "category": "grains", "allergens": []},
                {
                    "name": "Vegetable Stir Fry",
                    "category": "vegan",
                    "allergens": [],
                },
                {"name": "Dessert Bar", "category": "dessert", "allergens": []}
                ,
            ],
        }

        menus = []
        for hall in sample_dining_halls:
            for meal_type, items in sample_meals.items():
                menu = DiningHallMenu(
                    dining_hall=hall,
                    date=today,
                    meal_type=meal_type,
                    items=json.dumps(items),
                    last_scraped=datetime.utcnow(),
                )
                self.session.add(menu)
                menus.append(menu)

        self.session.commit()
        return menus

    def get_menus_for_date(
        self, date_target: date, meal_type: Optional[str] = None
    ) -> List[DiningHallMenu]:
        """Get dining hall menus for specific date and meal type."""
        stmt = select(DiningHallMenu).where(DiningHallMenu.date == date_target)

        if meal_type:
            stmt = stmt.where(DiningHallMenu.meal_type == meal_type)

        return self.session.exec(stmt).all()

    def get_menu_items_for_dietary_restrictions(
        self, menu: DiningHallMenu, diet: str, allergens: str
    ) -> List[dict]:
        """Filter menu items by dietary restrictions."""
        try:
            items = json.loads(menu.items) if menu.items else []
        except (json.JSONDecodeError, TypeError):
            items = []

        user_allergens = set(
            a.strip().lower() for a in allergens.split(",") if a.strip()
        )

        filtered = []
        for item in items:
            item_allergens = set(
                a.strip().lower() for a in item.get("allergens", [])
            )

            # Check allergen conflicts
            if item_allergens & user_allergens:
                continue

            # Check diet match
            if diet == "vegetarian" and item.get("category") == "protein" and item.get("category") != "vegan":
                continue
            if diet == "vegan" and item.get("category") in ["protein", "dairy"]:
                continue

            filtered.append(item)

        return filtered

    def update_menus_if_needed(self) -> bool:
        """Update menus if >24h since last update."""
        stmt = select(DiningHallMenu).limit(1)
        last_menu = self.session.exec(stmt).first()

        if not last_menu or self.should_refresh(last_menu.last_scraped):
            today = date.today()

            # Clear old menus
            stmt = select(DiningHallMenu).where(DiningHallMenu.date < today)
            old_menus = self.session.exec(stmt).all()
            for menu in old_menus:
                self.session.delete(menu)

            # Create/update today's menus - use sample data
            sample_dining_halls = ["North Quad", "South Quad", "East Quad"]
            for dining_hall in sample_dining_halls:
                for meal_type in ["breakfast", "lunch", "dinner"]:
                    existing = self.session.exec(
                        select(DiningHallMenu).where(
                            DiningHallMenu.dining_hall == dining_hall,
                            DiningHallMenu.date == today,
                            DiningHallMenu.meal_type == meal_type
                        )
                    ).first()

                    if not existing:
                        menu = DiningHallMenu(
                            dining_hall=dining_hall,
                            date=today,
                            meal_type=meal_type,
                            items=json.dumps(["Sample Item 1", "Sample Item 2"]),
                            last_scraped=datetime.now()
                        )
                        self.session.add(menu)

            self.session.commit()
            return True

        return False
