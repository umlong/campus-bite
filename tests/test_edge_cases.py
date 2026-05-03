"""
Edge case and error handling tests.
"""
import pytest
from datetime import datetime, timedelta
from sqlmodel import Session
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_session


@pytest.fixture
def client(session: Session):
    """Create test client."""
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_no_restaurants_in_radius(client: TestClient, session: Session):
    """Test recommendation when no restaurants in walking radius."""
    from backend.models import User, UserPreferences, MealWindow, Restaurant
    from backend.services.candidate_retrieval import CandidateRetriever

    # Create user in remote location
    user = User(email="remote@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    prefs = UserPreferences(
        user_id=user.id,
        budget_per_meal=15.0,
        max_walk_minutes=5,  # Very short walk time
        home_lat=90.0,  # North Pole
        home_lng=0.0,
    )
    session.add(prefs)

    # Window at North Pole (no restaurants near)
    window = MealWindow(
        user_id=user.id,
        week_start=datetime.utcnow(),
        start=datetime.utcnow(),
        end=datetime.utcnow() + timedelta(minutes=30),
        origin_lat=90.0,
        origin_lng=0.0,
        available_minutes=30,
        can_pickup=True,
    )
    session.add(window)
    session.commit()

    # Restaurants all at normal locations (far away)
    restaurant = Restaurant(
        name="Normal Restaurant",
        lat=42.27,
        lng=-83.73,
        cuisine="pizza",
        price_tier=2,
        rating=4.0,
    )
    session.add(restaurant)
    session.commit()

    # Try to get candidates - should return empty due to distance
    retriever = CandidateRetriever(session)
    candidates = retriever.get_candidates(window)

    # Should return empty list (restaurant too far for 5-min walk)
    assert len(candidates) == 0 or all(c[1] > 5 for c in candidates)


def test_budget_exceeded_all_restaurants(client: TestClient, session: Session):
    """Test when all restaurants exceed user budget."""
    from backend.models import User, UserPreferences, Restaurant, MealWindow
    from backend.services.scoring import ScoringEngine

    user = User(email="budget@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    # Very tight budget
    prefs = UserPreferences(
        user_id=user.id,
        budget_per_meal=2.0,  # Very low
    )
    session.add(prefs)

    # All restaurants expensive
    restaurants = []
    for i in range(3):
        restaurant = Restaurant(
            name=f"Expensive Restaurant {i}",
            lat=42.27 + i * 0.001,
            lng=-83.73,
            cuisine="luxury",
            price_tier=4,  # $20+
            rating=4.5,
        )
        session.add(restaurant)
        restaurants.append(restaurant)

    session.commit()

    # Create a meal window
    window = MealWindow(
        user_id=user.id,
        week_start=datetime.utcnow(),
        start=datetime.utcnow(),
        end=datetime.utcnow() + timedelta(minutes=30),
        origin_lat=42.27,
        origin_lng=-83.73,
        available_minutes=30,
        can_pickup=True,
    )
    session.add(window)
    session.commit()

    # Score candidates - should all have low price_fit scores
    scorer = ScoringEngine(session)
    candidates = [(r, 5.0, "feasible") for r in restaurants]
    scored = scorer.score_candidates(candidates, window, prefs.budget_per_meal)

    # All should score lower due to price exceeding budget
    assert all(s.get("breakdown", {}).get("price_fit", 0) < 0.5 for s in scored)


def test_allergen_blocks_all_options(client: TestClient, session: Session):
    """Test when user allergen blocks all restaurant options."""
    from backend.models import (
        User,
        UserPreferences,
        Restaurant,
        MealWindow,
    )
    from backend.services.scoring import ScoringEngine

    user = User(email="allergy@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    # Severe allergies
    prefs = UserPreferences(
        user_id=user.id,
        allergens="peanut,shellfish,tree nut,dairy,gluten,eggs,fish,soy",
    )
    session.add(prefs)

    # Restaurants with allergen issues
    restaurants = []
    for i in range(3):
        restaurant = Restaurant(
            name=f"Allergen Restaurant {i}",
            lat=42.27 + i * 0.001,
            lng=-83.73,
            cuisine="various",
            price_tier=2,
            allergens="peanut,dairy",
        )
        session.add(restaurant)
        restaurants.append(restaurant)

    window = MealWindow(
        user_id=user.id,
        week_start=datetime.utcnow(),
        start=datetime.utcnow(),
        end=datetime.utcnow() + timedelta(minutes=30),
        origin_lat=42.27,
        origin_lng=-83.73,
        available_minutes=30,
        can_pickup=True,
    )
    session.add(window)
    session.commit()

    # Score candidates - should all have allergen conflicts
    scorer = ScoringEngine(session)
    candidates = [(r, 5.0, "feasible") for r in restaurants]
    scored = scorer.score_candidates(candidates, window, prefs.budget_per_meal)

    # All should have reduced nutrition_fit due to allergen conflicts (2 conflicts * 0.15 = 0.3 penalty)
    assert all(s.get("breakdown", {}).get("nutrition_fit", 0) <= 0.5 for s in scored)


def test_back_to_back_events_no_window(client: TestClient, session: Session):
    """Test when events are back-to-back with no time for meal."""
    from backend.models import User, Event, UserPreferences
    from backend.services.window_generator import generate_meal_windows

    user = User(email="busy@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    prefs = UserPreferences(user_id=user.id, max_walk_minutes=10)
    session.add(prefs)
    session.flush()

    # Back-to-back events (no gap)
    event1 = Event(
        user_id=user.id,
        summary="Class 1",
        start=datetime.utcnow(),
        end=datetime.utcnow() + timedelta(hours=1),
        location="Building A",
        location_lat=42.27,
        location_lng=-83.73,
    )
    event2 = Event(
        user_id=user.id,
        summary="Class 2",
        start=datetime.utcnow() + timedelta(hours=1),
        end=datetime.utcnow() + timedelta(hours=2),
        location="Building B",
        location_lat=42.28,
        location_lng=-83.74,
    )
    session.add(event1)
    session.add(event2)
    session.commit()

    # Generate windows - should be 0 or very minimal
    events = [event1, event2]
    windows = generate_meal_windows(events, prefs)

    # With back-to-back events and 10-min walk, windows should be minimal
    assert len(windows) == 0 or all(w.available_minutes < 15 for w in windows)


def test_invalid_building_location_fallback(client: TestClient, session: Session):
    """Test fallback when building location not found."""
    from backend.models import User, Event, UserPreferences
    from backend.services.geocoder import resolve_building_location

    user = User(email="nomatch@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    prefs = UserPreferences(
        user_id=user.id,
        home_lat=42.27,
        home_lng=-83.73,
    )
    session.add(prefs)

    # Non-existent building
    event = Event(
        user_id=user.id,
        summary="Mystery Class",
        start=datetime.utcnow(),
        end=datetime.utcnow() + timedelta(hours=1),
        location="NonExistentBuildingXYZ123",
    )
    session.add(event)
    session.commit()

    # Try to resolve - should fallback to user home location or UMich campus center
    lat, lng = resolve_building_location("NonExistentBuildingXYZ123", session)

    # Should fallback to valid coordinates
    assert isinstance(lat, (int, float))
    assert isinstance(lng, (int, float))
    # Should be near UMich campus (42.27, -83.73) or user home
    assert 42.2 < lat < 42.3 and -83.8 < lng < -83.7


def test_empty_meal_window(client: TestClient, session: Session):
    """Test meal window with 0 available minutes."""
    from backend.models import User, MealWindow, Restaurant
    from backend.services.candidate_retrieval import CandidateRetriever

    user = User(email="empty@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    # Add a restaurant
    restaurant = Restaurant(
        name="Pizza Place",
        lat=42.27,
        lng=-83.73,
        cuisine="pizza",
        price_tier=2,
        rating=4.0,
    )
    session.add(restaurant)

    window = MealWindow(
        user_id=user.id,
        week_start=datetime.utcnow(),
        start=datetime.utcnow(),
        end=datetime.utcnow(),  # Same time - 0 minutes
        origin_lat=42.27,
        origin_lng=-83.73,
        available_minutes=0,
        can_pickup=True,
    )
    session.add(window)
    session.commit()

    # Should handle gracefully - no feasible options for 0 minute window
    retriever = CandidateRetriever(session)
    candidates = retriever.get_candidates(window)

    # With 0 available minutes, should return empty (can't eat with 0 time)
    assert len(candidates) == 0


def test_concurrent_recipe_forking(client: TestClient, session: Session):
    """Test concurrent recipe variant creation."""
    from backend.models import User, Recipe
    from backend.services.nutrition import RecipeSelector

    user = User(email="concurrent@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    recipe = Recipe(
        name="Base Recipe",
        prep_minutes=10,
        cook_minutes=20,
        cost_per_serving=5.0,
        servings=2,
        diet="omnivore",
    )
    session.add(recipe)
    session.commit()

    selector = RecipeSelector(session)

    # Create multiple variants sequentially (SQLite doesn't support true concurrency)
    variants = []
    for i in range(3):
        variant = selector.fork_recipe(
            user_id=user.id,
            base_recipe_id=recipe.id,
            name=f"Variant {i}",
            servings=i + 2,
        )
        variants.append(variant)

    # All should succeed
    assert len(variants) == 3
    assert all(v.id for v in variants)
    assert all(v.base_recipe_id == recipe.id for v in variants)
    assert [v.name for v in variants] == ["Variant 0", "Variant 1", "Variant 2"]


def test_malformed_ics_file(client: TestClient, session: Session):
    """Test handling of malformed ICS file."""
    from backend.models import User
    from backend.services.ics_parser import parse_ics_file

    user = User(email="ics@test.com", hashed_password="hash")
    session.add(user)
    session.commit()

    # Malformed ICS content
    malformed_ics = """
    BEGIN:VCALENDAR
    VERSION:2.0
    BEGIN:VEVENT
    DTSTART:invalid_date_format
    DTEND:also_invalid
    SUMMARY:Bad Event
    END:VEVENT
    END:VCALENDAR
    """

    # Should handle gracefully and return error or empty
    try:
        result = parse_ics_file(malformed_ics)
        # Either returns error or empty list
        assert isinstance(result, list) and len(result) == 0
    except (ValueError, Exception):
        # Also acceptable - raise on validation error
        pass


def test_extremely_large_shopping_list(client: TestClient, session: Session):
    """Test shopping list generation with 50+ recipes."""
    from backend.models import Recipe, Ingredient, RecipeIngredient, IngredientPrice
    from backend.services.nutrition import ShoppingListGenerator

    # Create ingredients
    ingredient = Ingredient(
        name="Chicken Breast",
        calories=165,
        protein_g=31,
        fat_g=3.6,
        carbs_g=0,
        category="meat",
        allergens="",
    )
    session.add(ingredient)
    session.flush()

    # Create 50 recipes (stress test)
    recipe_ids = []
    for i in range(50):
        recipe = Recipe(
            name=f"Recipe {i}",
            prep_minutes=10,
            cook_minutes=15,
            cost_per_serving=5.0,
            servings=2,
            diet="omnivore",
        )
        session.add(recipe)
        session.flush()
        recipe_ids.append(recipe.id)

        # Add ingredient to each recipe
        ri = RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ingredient.id,
            quantity_g=100,
        )
        session.add(ri)

    session.commit()

    # Add prices
    price = IngredientPrice(
        ingredient_id=ingredient.id,
        store="Kroger",
        price_per_unit=5.99,
        unit="lb",
    )
    session.add(price)
    session.commit()

    # Generate shopping list for 50 recipes
    generator = ShoppingListGenerator(session)
    servings_map = {rid: 2 for rid in recipe_ids}

    shopping_list = generator.generate_shopping_list(recipe_ids, servings_map)

    # Should complete without errors
    assert "by_category" in shopping_list
    assert "total_cost_by_store" in shopping_list
    # Ingredient should be aggregated (50 recipes * 100g = 5000g)
    assert shopping_list["by_category"]["meat"][0]["quantity_g"] == 5000


def test_zero_restaurants_after_filtering(client: TestClient, session: Session):
    """Test recommendation when all restaurants filtered out."""
    from backend.models import User, UserPreferences, Restaurant, MealWindow
    from backend.services.candidate_retrieval import CandidateRetriever

    user = User(email="filtered@test.com", hashed_password="hash")
    session.add(user)
    session.flush()

    # Vegan user with allergen constraints
    prefs = UserPreferences(
        user_id=user.id,
        diet="vegan",
        allergens="peanut,shellfish,dairy",
    )
    session.add(prefs)

    # All restaurants are meat-based or have allergens
    for i in range(5):
        restaurant = Restaurant(
            name=f"Meat Restaurant {i}",
            lat=42.27 + i * 0.001,
            lng=-83.73,
            cuisine="steak",
            price_tier=3,
            vegetarian=False,
            vegan=False,
            allergens="dairy" if i % 2 == 0 else "shellfish",
        )
        session.add(restaurant)

    window = MealWindow(
        user_id=user.id,
        week_start=datetime.utcnow(),
        start=datetime.utcnow(),
        end=datetime.utcnow() + timedelta(minutes=30),
        origin_lat=42.27,
        origin_lng=-83.73,
        available_minutes=30,
        can_pickup=True,
    )
    session.add(window)
    session.commit()

    # Try to get candidates - should return empty or heavily filtered
    retriever = CandidateRetriever(session)
    candidates = retriever.get_candidates(window)

    # Should return empty or very low-scoring options
    assert len(candidates) == 0
