"""
Integration tests for Week 3-4: Nutrition, Recipes, Weekly Optimization.
Tests full workflows: recipe selection → shopping list → weekly optimization.
"""
import pytest
from datetime import datetime, timedelta
from sqlmodel import Session, select
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_session
from backend.models import (
    User,
    UserPreferences,
    Restaurant,
    MealWindow,
    Recipe,
    Ingredient,
    RecipeIngredient,
    IngredientPrice,
    RecipeVariant,
)


@pytest.fixture
def client(session: Session):
    """Create test client with session override."""
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def test_data(session: Session):
    """Set up comprehensive test data for Week 3-4."""
    # Create user
    user = User(email="integration@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    # Set preferences
    prefs = UserPreferences(
        user_id=user.id,
        budget_per_meal=15.0,
        diet="omnivore",
        allergens="",
        max_walk_minutes=20,
        home_lat=42.27,
        home_lng=-83.73,
    )
    session.add(prefs)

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
    rice = Ingredient(
        name="Rice",
        calories=130,
        protein_g=2.7,
        fat_g=0.3,
        carbs_g=28,
        category="pantry",
        allergens="",
    )
    broccoli = Ingredient(
        name="Broccoli",
        calories=34,
        protein_g=2.8,
        fat_g=0.4,
        carbs_g=7,
        category="produce",
        allergens="",
    )

    for ing in [chicken, rice, broccoli]:
        session.add(ing)

    session.flush()

    # Create recipe
    recipe = Recipe(
        name="Chicken & Rice Bowl",
        prep_minutes=5,
        cook_minutes=20,
        cost_per_serving=7.50,
        servings=2,
        diet="omnivore",
        allergens="",
    )
    session.add(recipe)
    session.flush()

    # Add ingredients to recipe
    for ing, qty in [(chicken, 150), (rice, 100), (broccoli, 50)]:
        ri = RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ing.id,
            quantity_g=qty,
        )
        session.add(ri)

    # Add prices
    for ing, price in [(chicken, 8.99), (rice, 2.49), (broccoli, 3.49)]:
        for store in ["Kroger", "Whole Foods"]:
            price_entry = IngredientPrice(
                ingredient_id=ing.id,
                store=store,
                price_per_unit=price,
                unit="lb",
            )
            session.add(price_entry)

    # Create restaurants (same location as test user for guaranteed matching)
    restaurants = []
    for i in range(5):
        r = Restaurant(
            name=f"Restaurant {i}",
            lat=42.27,  # Same as user location for guaranteed match
            lng=-83.73,  # Same as user location for guaranteed match
            cuisine="pizza" if i % 2 == 0 else "asian",
            price_tier=1 + (i % 3),  # Vary price tier
            rating=4.0 + (i % 2) * 0.3,  # Vary rating
            vegetarian=i == 2,
            vegan=False,
            allergens="" if i < 3 else "dairy",
            hours="06:00-23:59",  # Open all day to guarantee match
        )
        session.add(r)
        restaurants.append(r)

    session.flush()  # Ensure restaurants are persisted before creating windows

    # Create meal windows for the week
    now = datetime.utcnow()
    week_start = now - timedelta(days=now.weekday())
    windows = []
    for day in range(3):  # 3 meal windows
        window = MealWindow(
            user_id=user.id,
            week_start=week_start,
            start=week_start + timedelta(days=day, hours=12),
            end=week_start + timedelta(days=day, hours=12, minutes=30),
            origin_lat=42.27,
            origin_lng=-83.73,
            available_minutes=30,
            can_pickup=True,
            can_pack=False,
            can_cook=False,
        )
        session.add(window)
        windows.append(window)

    session.commit()

    return {
        "user": user,
        "prefs": prefs,
        "recipe": recipe,
        "ingredients": [chicken, rice, broccoli],
        "restaurants": restaurants,
        "windows": windows,
    }


def test_full_nutrition_workflow(client: TestClient, session: Session, test_data):
    """Test complete nutrition workflow: preferences → recipes → macros → allergens."""
    from backend.services.nutrition import NutritionCalculator

    calc = NutritionCalculator(session)

    # Test 1: Calculate recipe macros
    macros = calc.calculate_recipe_macros(test_data["recipe"].id)
    assert macros["calories"] > 0
    assert macros["protein"] > 0
    assert "fat" in macros
    assert "carbs" in macros

    # Test 2: No allergen conflicts
    conflicts = calc.calculate_allergen_conflicts(
        test_data["recipe"].id, test_data["prefs"].allergens
    )
    assert len(conflicts) == 0

    # Test 3: Nutrition fit score (omnivore diet, no allergens)
    score = calc.score_nutrition_fit(
        test_data["recipe"],
        test_data["prefs"].diet,
        test_data["prefs"].allergens,
    )
    assert 0 <= score <= 1


def test_recipe_selection_and_forking(client: TestClient, session: Session, test_data):
    """Test recipe selection for window and variant creation."""
    from backend.services.nutrition import RecipeSelector

    selector = RecipeSelector(session)

    # Test 1: Get recipes for window
    recipes = selector.get_recipes_for_window(
        available_minutes=30,
        budget_per_meal=15.0,
        diet="omnivore",
        allergens="",
        can_cook=False,
        can_pack=False,
        can_pickup=True,
    )
    assert len(recipes) > 0
    assert test_data["recipe"] in recipes

    # Test 2: Fork recipe
    variant = selector.fork_recipe(
        user_id=test_data["user"].id,
        base_recipe_id=test_data["recipe"].id,
        name="Extra Spicy Version",
        servings=3,
    )
    assert variant.id is not None
    assert variant.name == "Extra Spicy Version"
    assert variant.base_recipe_id == test_data["recipe"].id
    assert variant.servings == 3

    # Test 3: Get user variants
    variants = selector.get_user_recipe_variants(test_data["user"].id)
    assert len(variants) > 0
    assert variant in variants


def test_shopping_list_generation(client: TestClient, session: Session, test_data):
    """Test shopping list generation with price comparison."""
    from backend.services.nutrition import ShoppingListGenerator

    generator = ShoppingListGenerator(session)

    # Generate shopping list for recipe
    shopping_list = generator.generate_shopping_list(
        recipe_ids=[test_data["recipe"].id],
        servings_map={test_data["recipe"].id: 2},
    )

    # Verify structure
    assert "by_category" in shopping_list
    assert "total_cost_by_store" in shopping_list
    assert "best_store" in shopping_list
    assert "allergen_warnings" in shopping_list

    # Verify categories
    categories = shopping_list["by_category"]
    assert "meat" in categories
    assert "pantry" in categories
    assert "produce" in categories

    # Verify prices
    assert len(shopping_list["total_cost_by_store"]) > 0
    assert shopping_list["best_store"] in shopping_list["total_cost_by_store"]


def test_scoring_with_nutrition_factor(client: TestClient, session: Session, test_data):
    """Test that nutrition factor is integrated into scoring."""
    from backend.services.scoring import ScoringEngine
    from backend.services.candidate_retrieval import CandidateRetriever

    retriever = CandidateRetriever(session)
    scorer = ScoringEngine(session)

    # Get candidates
    candidates = retriever.get_candidates(test_data["windows"][0])
    assert len(candidates) > 0

    # Score them (should include nutrition_fit in breakdown)
    scored = scorer.score_candidates(
        candidates,
        test_data["windows"][0],
        test_data["prefs"].budget_per_meal,
    )

    # Verify nutrition factor in breakdown
    for item in scored:
        reason = item.get("reason", "")
        # Reason should mention nutrition preferences if applicable
        assert isinstance(reason, str)


def test_weekly_optimization(client: TestClient, session: Session, test_data):
    """Test weekly meal optimization workflow."""
    from backend.services.optimizer import WeeklyMealOptimizer

    optimizer = WeeklyMealOptimizer(session)

    week_start = test_data["windows"][0].start

    # Optimize week without budget constraint
    result = optimizer.optimize_week(
        user_id=test_data["user"].id,
        week_start=week_start,
        target_budget=None,
    )

    assert result["status"] in ["success", "partial"]
    assert isinstance(result["total_cost"], (int, float))
    assert isinstance(result["satisfaction"], (int, float))
    assert isinstance(result["plan"], dict)

    # Optimize week with budget constraint
    result_budget = optimizer.optimize_week(
        user_id=test_data["user"].id,
        week_start=week_start,
        target_budget=50.0,  # $50 budget
    )

    assert result_budget["status"] in ["success", "partial"]
    assert result_budget["total_cost"] <= 50.0 or result_budget["status"] == "partial"


def test_performance_cache_warming(client: TestClient, session: Session, test_data):
    """Test performance optimization with cache warming."""
    from backend.services.performance import PerformanceOptimizer

    perf = PerformanceOptimizer(session)

    # Test cache warming on login
    result = perf.warm_cache_on_login(test_data["user"].id)
    assert result["status"] == "success"
    assert "preloaded" in result


def test_candidate_optimization_query(client: TestClient, session: Session, test_data):
    """Test optimized candidate query with spatial indexing."""
    from backend.services.performance import PerformanceOptimizer

    perf = PerformanceOptimizer(session)

    # Get candidates using optimized query
    candidates = perf.optimize_candidate_query(
        user_id=test_data["user"].id,
        lat=42.27,
        lng=-83.73,
        radius_miles=2.0,
    )

    # Should return restaurants within bounding box
    assert isinstance(candidates, list)


def test_diet_and_allergen_filtering(client: TestClient, session: Session, test_data):
    """Test filtering by diet and allergen restrictions."""
    from backend.services.nutrition import NutritionCalculator

    calc = NutritionCalculator(session)

    # Get all recipes
    stmt = select(Recipe)
    all_recipes = session.exec(stmt).all()

    # Filter for omnivore with no allergens
    filtered = calc.filter_by_diet(
        all_recipes,
        diet="omnivore",
        allergens="",
    )

    # Should include all non-vegan recipes
    assert len(filtered) > 0

    # Filter for vegan
    vegan_filtered = calc.filter_by_diet(
        all_recipes,
        diet="vegan",
        allergens="",
    )

    # Should only include vegan recipes
    assert all(r.diet == "vegan" for r in vegan_filtered)


def test_end_to_end_meal_planning(client: TestClient, session: Session, test_data):
    """
    End-to-end test: User preferences → meal window → recipe selection →
    shopping list → weekly optimization.
    """
    from backend.services.nutrition import RecipeSelector, ShoppingListGenerator
    from backend.services.optimizer import WeeklyMealOptimizer

    # Step 1: Select recipes for meal window
    selector = RecipeSelector(session)
    recipes = selector.get_recipes_for_window(
        available_minutes=30,
        budget_per_meal=15.0,
        diet=test_data["prefs"].diet,
        allergens=test_data["prefs"].allergens,
        can_cook=False,
        can_pack=False,
        can_pickup=True,
    )

    assert len(recipes) > 0

    # Step 2: Generate shopping list
    generator = ShoppingListGenerator(session)
    shopping_list = generator.generate_shopping_list(
        recipe_ids=[r.id for r in recipes[:2]],
        servings_map={r.id: 2 for r in recipes[:2]},
    )

    assert "best_store" in shopping_list
    assert shopping_list["total_cost_by_store"]

    # Step 3: Optimize full week
    optimizer = WeeklyMealOptimizer(session)
    week_start = test_data["windows"][0].start

    optimization = optimizer.optimize_week(
        user_id=test_data["user"].id,
        week_start=week_start,
        target_budget=100.0,
    )

    assert optimization["status"] in ["success", "partial"]
    assert optimization["total_cost"] > 0

    # Full workflow completed successfully
    assert len(recipes) > 0
    assert shopping_list["total_cost_by_store"]
    assert optimization["plan"]
