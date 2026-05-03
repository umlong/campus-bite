#!/usr/bin/env python
"""Initialize database with fresh schema and data."""
import sys
sys.path.insert(0, '.')

from backend.database import engine, create_db_and_tables
from sqlmodel import Session, select
from backend.models import (
    BuildingGeocode, Restaurant, Ingredient, Recipe, RecipeIngredient,
    IngredientPrice, User, UserPreferences
)
from sqlmodel import select
import csv

def init_database():
    """Create tables and seed with data."""
    print("Creating tables...")
    create_db_and_tables()

    with Session(engine) as session:
        # Clear existing data
        for model in [Recipe, RecipeIngredient, Ingredient, IngredientPrice,
                      BuildingGeocode, Restaurant, UserPreferences, User]:
            session.query(model).delete()
        session.commit()
        print("Cleared existing data")

        # Load buildings
        print("Loading buildings...")
        try:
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
        except Exception as e:
            print(f"Error loading buildings: {e}")

        # Load restaurants
        print("Loading restaurants...")
        try:
            with open("data/restaurants.json", "r", encoding="utf-8") as f:
                import json
                data = json.load(f)
                restaurants = data if isinstance(data, list) else data.get("restaurants", [])
                for rest in restaurants:
                    restaurant = Restaurant(
                        name=rest["name"],
                        cuisine=rest["cuisine"],
                        lat=float(rest["lat"]),
                        lng=float(rest["lng"]),
                        price_tier=int(rest.get("price_tier", 2)),
                        rating=float(rest.get("rating", 4.0)),
                        rating_count=int(rest.get("rating_count", 50)),
                        hours=rest.get("hours", "11am-9pm"),
                    )
                    session.add(restaurant)
            session.commit()
            print("Loaded restaurants")
        except Exception as e:
            print(f"Error loading restaurants: {e}")

        # Load ingredients
        print("Loading ingredients...")
        try:
            with open("data/sample_ingredients.json", "r", encoding="utf-8") as f:
                import json
                data = json.load(f)
                ingredients = data if isinstance(data, list) else data.get("ingredients", [])
                for ing in ingredients:
                    ingredient = Ingredient(
                        name=ing.get("name"),
                        calories=float(ing.get("calories", 0)),
                        protein_g=float(ing.get("protein_g", 0)),
                        fat_g=float(ing.get("fat_g", 0)),
                        carbs_g=float(ing.get("carbs_g", 0)),
                        category=ing.get("category", "other"),
                        allergens=ing.get("allergens", ""),
                    )
                    session.add(ingredient)
            session.commit()
            print("Loaded ingredients")
        except Exception as e:
            print(f"Error loading ingredients: {e}")

        # Load ingredient prices
        print("Loading ingredient prices...")
        try:
            with open("data/sample_ingredient_prices.json", "r", encoding="utf-8") as f:
                import json
                data = json.load(f)
                prices = data if isinstance(data, list) else data.get("prices", [])

                # Build ingredient name to ID map
                ing_map = {}
                all_ingredients = session.exec(select(Ingredient)).all()
                for ing in all_ingredients:
                    ing_map[ing.name.lower()] = ing.id

                for price in prices:
                    # Try both "ingredient" and "ingredient_name" keys
                    ing_name = (price.get("ingredient") or price.get("ingredient_name", "")).lower()
                    ing_id = ing_map.get(ing_name)
                    if ing_id:
                        price_obj = IngredientPrice(
                            ingredient_id=ing_id,
                            store=price.get("store", "Kroger"),
                            price_per_unit=float(price.get("price_per_unit", 0)),
                            unit=price.get("unit", "count"),
                            url=price.get("url"),
                        )
                        session.add(price_obj)
            session.commit()
            print("Loaded ingredient prices")
        except Exception as e:
            print(f"Error loading ingredient prices: {e}")
            session.rollback()

        # Load recipes
        print("Loading recipes...")
        try:
            with open("data/sample_recipes.json", "r", encoding="utf-8") as f:
                import json
                data = json.load(f)
                recipes_data = data if isinstance(data, list) else data.get("recipes", [])

                # Build ingredient name to ID map
                ing_map = {}
                all_ingredients = session.exec(select(Ingredient)).all()
                for ing in all_ingredients:
                    ing_map[ing.name.lower()] = ing.id

                for recipe_data in recipes_data:
                    recipe = Recipe(
                        name=recipe_data.get("name"),
                        prep_minutes=int(recipe_data.get("prep_minutes", 10)),
                        cook_minutes=int(recipe_data.get("cook_minutes", 20)),
                        servings=int(recipe_data.get("servings", 1)),
                        cost_per_serving=float(recipe_data.get("cost_per_serving", 5.0)),
                        diet=recipe_data.get("diet", "omnivore"),
                        allergens=recipe_data.get("allergens", ""),
                    )
                    session.add(recipe)
                    session.flush()  # To get the ID

                    # Add ingredients
                    for ingredient_data in recipe_data.get("ingredients", []):
                        ing_name = ingredient_data.get("name", "").lower()
                        ing_id = ing_map.get(ing_name)
                        if ing_id:
                            ri = RecipeIngredient(
                                recipe_id=recipe.id,
                                ingredient_id=ing_id,
                                quantity_g=float(ingredient_data.get("quantity_g", 100)),
                            )
                            session.add(ri)

            session.commit()
            print("Loaded recipes")
        except Exception as e:
            print(f"Error loading recipes: {e}")

if __name__ == "__main__":
    init_database()
    print("Database initialized successfully!")
