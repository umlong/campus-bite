import csv
import json
from sqlmodel import Session, select
from backend.database import engine, create_db_and_tables
from backend.models import BuildingGeocode, Restaurant


def seed_buildings():
    """Load campus buildings from CSV."""
    with Session(engine) as session:
        # Clear existing buildings
        buildings = session.exec(select(BuildingGeocode)).all()
        for b in buildings:
            session.delete(b)

        # Load from CSV
        with open("data/campus_buildings.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                building = BuildingGeocode(
                    code=row["code"],
                    name=row["name"],
                    lat=float(row["lat"]),
                    lng=float(row["lng"]),
                )
                session.add(building)

        session.commit()
        print("Loaded buildings")


def seed_restaurants():
    """Load restaurants from JSON."""
    with Session(engine) as session:
        # Clear existing restaurants
        restaurants = session.exec(select(Restaurant)).all()
        for r in restaurants:
            session.delete(r)

        # Load from JSON
        with open("data/restaurants.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            for item in data:
                menu_items = json.dumps(item.get("menu_items", []))
                restaurant = Restaurant(
                    name=item["name"],
                    lat=item["lat"],
                    lng=item["lng"],
                    cuisine=item.get("cuisine", ""),
                    categories=item.get("categories", ""),
                    hours=item.get("hours"),
                    price_tier=item.get("price_tier", 2),
                    rating=item.get("rating"),
                    rating_count=item.get("rating_count"),
                    source=item.get("source", "campus"),
                    allergens=item.get("allergens", ""),
                    vegetarian=item.get("vegetarian", False),
                    vegan=item.get("vegan", False),
                    nutrition_source=item.get("nutrition_source", ""),
                    menu_items=menu_items,
                )
                session.add(restaurant)

        session.commit()
        print("Loaded restaurants")


if __name__ == "__main__":
    create_db_and_tables()
    seed_buildings()
    seed_restaurants()
