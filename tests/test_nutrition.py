"""
Unit tests for nutrition services.
"""
import pytest
from datetime import datetime
from sqlmodel import Session, select
from backend.models import Ingredient, Recipe, RecipeIngredient, IngredientPrice
from backend.services.nutrition import (
    NutritionCalculator,
    RecipeSelector,
    ShoppingListGenerator,
)


@pytest.fixture
def nutrition_calc(session: Session):
    """Create NutritionCalculator instance."""
    return NutritionCalculator(session)


@pytest.fixture
def recipe_selector(session: Session):
    """Create RecipeSelector instance."""
    return RecipeSelector(session)


def seed_test_data(session: Session):
    """Seed test ingredients and recipes."""
    # Create ingredients
    chicken = Ingredient(
        name="Chicken Breast",
        calories=165,
        protein_g=31,
        fat_g=3.6,
        carbs_g=0,
        category="meat",
        allergens="",
    )
    spinach = Ingredient(
        name="Spinach",
        calories=23,
        protein_g=2.9,
        fat_g=0.4,
        carbs_g=3.6,
        category="produce",
        allergens="",
    )
    peanut_butter = Ingredient(
        name="Peanut Butter",
        calories=588,
        protein_g=25,
        fat_g=50,
        carbs_g=20,
        category="pantry",
        allergens="peanut,tree nut",
    )

    for ing in [chicken, spinach, peanut_butter]:
        session.add(ing)

    session.commit()

    # Create recipe
    recipe = Recipe(
        name="Chicken & Spinach",
        prep_minutes=5,
        cook_minutes=15,
        cost_per_serving=5.00,
        servings=2,
        diet="omnivore",
        allergens="",
    )
    session.add(recipe)
    session.flush()

    # Add ingredients
    ri_chicken = RecipeIngredient(
        recipe_id=recipe.id,
        ingredient_id=chicken.id,
        quantity_g=150,
    )
    ri_spinach = RecipeIngredient(
        recipe_id=recipe.id,
        ingredient_id=spinach.id,
        quantity_g=100,
    )

    session.add(ri_chicken)
    session.add(ri_spinach)
    session.commit()

    return {"recipe": recipe, "ingredients": [chicken, spinach, peanut_butter]}


def test_calculate_recipe_macros(session: Session, nutrition_calc: NutritionCalculator):
    """Test macro calculation for a recipe."""
    data = seed_test_data(session)
    recipe = data["recipe"]

    macros = nutrition_calc.calculate_recipe_macros(recipe.id)

    assert macros["calories"] > 0
    assert macros["protein"] > 0
    assert "fat" in macros
    assert "carbs" in macros


def test_calculate_allergen_conflicts(
    session: Session, nutrition_calc: NutritionCalculator
):
    """Test allergen conflict detection."""
    data = seed_test_data(session)
    recipe = data["recipe"]

    # No allergens in recipe
    conflicts = nutrition_calc.calculate_allergen_conflicts(recipe.id, "peanut")
    assert len(conflicts) == 0

    # Create recipe with peanut
    peanut_recipe = Recipe(
        name="Peanut Butter Cup",
        prep_minutes=5,
        cook_minutes=0,
        cost_per_serving=3.00,
        servings=1,
        diet="vegan",
        allergens="peanut",
    )
    session.add(peanut_recipe)
    session.flush()

    ri = RecipeIngredient(
        recipe_id=peanut_recipe.id,
        ingredient_id=data["ingredients"][2].id,  # peanut butter
        quantity_g=32,
    )
    session.add(ri)
    session.commit()

    # Now should find peanut conflict
    conflicts = nutrition_calc.calculate_allergen_conflicts(peanut_recipe.id, "peanut")
    assert "peanut" in conflicts


def test_score_nutrition_fit(session: Session, nutrition_calc: NutritionCalculator):
    """Test nutrition fit scoring."""
    data = seed_test_data(session)
    recipe = data["recipe"]

    # Omnivore recipe, omnivore user
    score = nutrition_calc.score_nutrition_fit(recipe, "omnivore", "")
    assert 0 <= score <= 1

    # Vegetarian user, omnivore recipe
    score = nutrition_calc.score_nutrition_fit(recipe, "vegetarian", "")
    assert 0 <= score <= 1


def test_filter_by_diet(session: Session, nutrition_calc: NutritionCalculator):
    """Test recipe filtering by dietary restrictions."""
    data = seed_test_data(session)

    # Get all recipes
    stmt = select(Recipe)
    all_recipes = session.exec(stmt).all()

    # Filter for vegetarian
    filtered = nutrition_calc.filter_by_diet(all_recipes, "vegetarian", "")

    # Omnivore chicken recipe should be excluded
    recipe_names = [r.name for r in filtered]
    assert "Chicken & Spinach" not in recipe_names


def test_get_recipes_for_window(session: Session, recipe_selector: RecipeSelector):
    """Test recipe selection for meal window."""
    from backend.models import User, UserPreferences, MealWindow

    seed_test_data(session)

    # Create user
    user = User(email="test@example.com", hashed_password="hash")
    session.add(user)
    session.flush()

    # Create preferences
    prefs = UserPreferences(
        user_id=user.id,
        budget_per_meal=10.0,
        diet="omnivore",
        allergens="",
    )
    session.add(prefs)
    session.commit()

    # Create window
    window = MealWindow(
        user_id=user.id,
        week_start=datetime.utcnow(),
        start=datetime.utcnow(),
        end=datetime.utcnow(),
        available_minutes=30,
        can_cook=True,
    )

    recipes = recipe_selector.get_recipes_for_window(
        available_minutes=30,
        budget_per_meal=10.0,
        diet="omnivore",
        allergens="",
        can_cook=True,
    )

    assert len(recipes) > 0


def test_fork_recipe(session: Session, recipe_selector: RecipeSelector):
    """Test recipe variant creation."""
    from backend.models import User

    data = seed_test_data(session)
    recipe = data["recipe"]

    # Create user
    user = User(email="test@example.com", hashed_password="hash")
    session.add(user)
    session.commit()

    # Fork recipe
    variant = recipe_selector.fork_recipe(
        user_id=user.id,
        base_recipe_id=recipe.id,
        name="Extra Spicy Version",
        servings=3,
    )

    assert variant.id is not None
    assert variant.name == "Extra Spicy Version"
    assert variant.servings == 3
    assert variant.base_recipe_id == recipe.id


def test_shopping_list_generation(session: Session):
    """Test shopping list generation."""
    data = seed_test_data(session)
    recipe = data["recipe"]

    # Add prices
    from backend.models import IngredientPrice

    for ing in data["ingredients"][:2]:  # chicken and spinach
        for store in ["Kroger", "Whole Foods"]:
            price = IngredientPrice(
                ingredient_id=ing.id,
                store=store,
                price_per_unit=5.00,
                unit="lb",
            )
            session.add(price)

    session.commit()

    generator = ShoppingListGenerator(session)

    shopping_list = generator.generate_shopping_list(
        recipe_ids=[recipe.id],
        servings_map={recipe.id: 2},
    )

    assert "by_category" in shopping_list
    assert "total_cost_by_store" in shopping_list
    assert "best_store" in shopping_list
    assert len(shopping_list["by_category"]) > 0
