#!/usr/bin/env python
"""
Seed nutrition data: ingredients, recipes, and prices.
Run from project root: python seed_nutrition_data.py
"""
import json
from sqlmodel import Session, select
from backend.database import engine, create_db_and_tables
from backend.models import Ingredient, Recipe, RecipeIngredient, IngredientPrice


def seed_ingredients():
    """Load ingredients from sample_ingredients.json."""
    with open("data/sample_ingredients.json", "r") as f:
        ingredients_data = json.load(f)

    with Session(engine) as session:
        # Clear existing
        session.query(Ingredient).delete()
        session.commit()

        # Create new
        for item in ingredients_data:
            ingredient = Ingredient(
                name=item["name"],
                calories=item["calories"],
                protein_g=item["protein_g"],
                fat_g=item["fat_g"],
                carbs_g=item["carbs_g"],
                category=item["category"],
                allergens=item["allergens"],
            )
            session.add(ingredient)

        session.commit()
        print(f"✅ Seeded {len(ingredients_data)} ingredients")


def seed_recipes():
    """Load recipes from sample_recipes.json."""
    with open("data/sample_recipes.json", "r") as f:
        recipes_data = json.load(f)

    with Session(engine) as session:
        # Get all ingredients for lookup
        stmt = select(Ingredient)
        all_ingredients = session.exec(stmt).all()
        ingredient_map = {ing.name: ing.id for ing in all_ingredients}

        # Clear existing
        session.query(RecipeIngredient).delete()
        session.query(Recipe).delete()
        session.commit()

        # Create recipes
        for recipe_data in recipes_data:
            ingredients_list = recipe_data.pop("ingredients")  # Remove from dict

            # Create recipe
            recipe = Recipe(
                name=recipe_data["name"],
                prep_minutes=recipe_data["prep_minutes"],
                cook_minutes=recipe_data["cook_minutes"],
                cost_per_serving=recipe_data["cost_per_serving"],
                servings=recipe_data["servings"],
                diet=recipe_data.get("diet", "omnivore"),
                allergens=recipe_data.get("allergens", ""),
                ingredients_json="",  # Will update after adding ingredients
            )
            session.add(recipe)
            session.flush()  # Get recipe ID

            # Add ingredients
            ingredients_dict = {}
            for ingredient_info in ingredients_list:
                ingredient_name = ingredient_info["name"]
                quantity_g = ingredient_info["quantity_g"]

                ingredient_id = ingredient_map.get(ingredient_name)
                if not ingredient_id:
                    print(f"⚠️  Ingredient not found: {ingredient_name}")
                    continue

                # Create RecipeIngredient
                recipe_ingredient = RecipeIngredient(
                    recipe_id=recipe.id,
                    ingredient_id=ingredient_id,
                    quantity_g=quantity_g,
                )
                session.add(recipe_ingredient)
                ingredients_dict[ingredient_id] = quantity_g

            # Update recipe with ingredients JSON
            recipe.ingredients_json = json.dumps(ingredients_dict)
            session.add(recipe)

        session.commit()
        print(f"✅ Seeded {len(recipes_data)} recipes with ingredients")


def seed_ingredient_prices():
    """Load ingredient prices from sample_ingredient_prices.json."""
    with open("data/sample_ingredient_prices.json", "r") as f:
        prices_data = json.load(f)

    with Session(engine) as session:
        # Get all ingredients for lookup
        stmt = select(Ingredient)
        all_ingredients = session.exec(stmt).all()
        ingredient_map = {ing.name: ing.id for ing in all_ingredients}

        # Clear existing
        session.query(IngredientPrice).delete()
        session.commit()

        # Create prices
        count = 0
        for price_data in prices_data:
            ingredient_name = price_data["ingredient"]
            ingredient_id = ingredient_map.get(ingredient_name)

            if not ingredient_id:
                print(f"⚠️  Ingredient not found for price: {ingredient_name}")
                continue

            price = IngredientPrice(
                ingredient_id=ingredient_id,
                store=price_data["store"],
                price_per_unit=price_data["price_per_unit"],
                unit=price_data["unit"],
                url=price_data.get("url", ""),
            )
            session.add(price)
            count += 1

        session.commit()
        print(f"✅ Seeded {count} ingredient prices")


def main():
    print("🌱 Seeding nutrition data...")

    # Create tables
    create_db_and_tables()
    print("✅ Database tables created")

    # Seed data
    seed_ingredients()
    seed_recipes()
    seed_ingredient_prices()

    print("\n✨ All nutrition data seeded successfully!")


if __name__ == "__main__":
    main()
