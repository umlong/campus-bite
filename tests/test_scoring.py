import pytest
from datetime import datetime
from backend.models import Restaurant, MealWindow
from backend.services.scoring import ScoringEngine
from sqlmodel import Session


def create_test_restaurant(
    id: int,
    name: str,
    cuisine: str = "pizza",
    price_tier: int = 2,
    rating: float = 4.0,
    rating_count: int = 100,
) -> Restaurant:
    """Helper to create test restaurants."""
    return Restaurant(
        id=id,
        name=name,
        lat=42.2750,
        lng=-83.7370,
        cuisine=cuisine,
        price_tier=price_tier,
        rating=rating,
        rating_count=rating_count,
    )


def create_test_window(available_minutes: int = 30) -> MealWindow:
    """Helper to create test meal windows."""
    start = datetime(2026, 3, 27, 12, 0)
    from datetime import timedelta
    end = start + timedelta(minutes=available_minutes)

    return MealWindow(
        id=1,
        user_id=1,
        week_start=start,
        start=start,
        end=end,
        origin_lat=42.2750,
        origin_lng=-83.7370,
        destination_lat=42.2755,
        destination_lng=-83.7375,
        available_minutes=available_minutes,
    )


def test_score_time_fit_tight_window(session: Session):
    """Test scoring prefers fast food for tight windows."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=20)

    fast_pizza = create_test_restaurant(1, "Blaze Pizza", cuisine="pizza")
    sit_down = create_test_restaurant(2, "Sweetwater Tavern", cuisine="american")

    candidates = [(fast_pizza, 5.0, "feasible"), (sit_down, 5.0, "feasible")]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=15.0)

    # Fast pizza should rank higher
    assert scored[0]["restaurant"].name == "Blaze Pizza"
    assert scored[0]["breakdown"]["time_fit"] > scored[1]["breakdown"]["time_fit"]


def test_score_time_fit_relaxed_window(session: Session):
    """Test scoring is flexible for relaxed windows."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=60)

    fast_pizza = create_test_restaurant(1, "Blaze Pizza", cuisine="pizza")
    sit_down = create_test_restaurant(2, "Ramen House", cuisine="ramen")

    candidates = [(fast_pizza, 5.0, "feasible"), (sit_down, 5.0, "feasible")]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=15.0)

    # Both should score well
    assert scored[0]["breakdown"]["time_fit"] > 0.7
    assert scored[1]["breakdown"]["time_fit"] > 0.7


def test_score_travel_distance(session: Session):
    """Test scoring penalizes long walks."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=40)

    nearby = create_test_restaurant(1, "Nearby Pizza", cuisine="pizza")
    far = create_test_restaurant(2, "Far Pizza", cuisine="pizza")

    candidates = [(nearby, 3.0, "feasible"), (far, 20.0, "feasible")]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=15.0)

    # Nearby should rank higher
    assert scored[0]["restaurant"].name == "Nearby Pizza"
    assert scored[0]["breakdown"]["travel_penalty"] > scored[1]["breakdown"]["travel_penalty"]


def test_score_price_fit_budget(session: Session):
    """Test scoring prefers restaurants within budget."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=30)
    budget = 12.0  # Tier 2 typical ($10-15)

    cheap = create_test_restaurant(1, "Taco Bell", cuisine="mexican", price_tier=1)
    perfect = create_test_restaurant(2, "Chipotle", cuisine="mexican", price_tier=2)
    expensive = create_test_restaurant(3, "Tavern", cuisine="american", price_tier=4)

    candidates = [
        (cheap, 5.0, "feasible"),
        (perfect, 5.0, "feasible"),
        (expensive, 5.0, "feasible"),
    ]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=budget)

    # Perfect price should rank highest (or very close)
    assert scored[0]["breakdown"]["price_fit"] >= scored[1]["breakdown"]["price_fit"] * 0.95


def test_score_quality_rating(session: Session):
    """Test scoring prefers higher-rated restaurants."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=30)

    low_rated = create_test_restaurant(1, "Bad Place", cuisine="pizza", rating=3.2, rating_count=50)
    high_rated = create_test_restaurant(2, "Good Place", cuisine="pizza", rating=4.7, rating_count=300)

    candidates = [(low_rated, 5.0, "feasible"), (high_rated, 5.0, "feasible")]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=15.0)

    # High-rated should rank higher
    assert scored[0]["restaurant"].name == "Good Place"
    assert scored[0]["breakdown"]["quality_bonus"] > scored[1]["breakdown"]["quality_bonus"]


def test_overall_score_combination(session: Session):
    """Test that overall score combines all factors."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=35)

    restaurant = create_test_restaurant(
        1, "Perfect Place", cuisine="pizza", price_tier=2, rating=4.5, rating_count=200
    )

    candidates = [(restaurant, 5.0, "feasible")]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=12.0)

    # Score should be a combination of all factors
    total_score = scored[0]["score"]
    breakdown = scored[0]["breakdown"]

    assert 0 <= total_score <= 1
    assert sum(breakdown.values()) > 0

    # All factors should contribute
    assert all(0 <= v <= 1 for v in breakdown.values())


def test_reason_generation(session: Session):
    """Test that reason text is generated."""
    scorer = ScoringEngine(session)
    window = create_test_window(available_minutes=40)

    restaurant = create_test_restaurant(1, "Good Place", cuisine="pizza", rating=4.5)
    candidates = [(restaurant, 7.0, "feasible")]
    scored = scorer.score_candidates(candidates, window, budget_per_meal=15.0)

    reason = scored[0]["reason"]
    assert len(reason) > 0
    assert "walk" in reason.lower() or "highly" in reason.lower() or "budget" in reason.lower()
