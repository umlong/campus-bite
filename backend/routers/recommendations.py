from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select
from sqlalchemy import text, update
from pydantic import BaseModel
from typing import List, Optional
from io import BytesIO

from backend.database import get_session
from backend.models import User, MealWindow, Visit, Restaurant, Plan, PlanSlot
from backend.security import get_current_user
from backend.services.candidate_retrieval import CandidateRetriever
from backend.services.scoring import ScoringEngine
from backend.services.ics_export import generate_plan_ics
from backend.services.cache import get_cache, cache_key

router = APIRouter()


class RestaurantResponse(BaseModel):
    id: int
    name: str
    lat: float
    lng: float
    cuisine: str
    price_tier: int
    rating: Optional[float]
    rating_count: Optional[int]
    source: str
    hours: Optional[str]
    menu_items: Optional[str] = None


class RecommendationResponse(BaseModel):
    restaurant: RestaurantResponse
    score: float
    reason: str
    walk_minutes: float
    breakdown: dict


class FeedbackRequest(BaseModel):
    feedback: str  # "thumbs_up" or "thumbs_down"


@router.get("/windows/{window_id}/restaurants", response_model=List[RecommendationResponse])
async def get_window_restaurants(
    window_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Get ranked restaurant recommendations for a meal window.

    Algorithm:
    1. Fetch the meal window and user preferences
    2. Retrieve restaurant candidates within walking distance
    3. Filter by feasibility (open during window, matches diet/allergens)
    4. Score using 5-factor algorithm:
       - Time fit (how well duration matches restaurant type)
       - Travel penalty (walking distance)
       - Price fit (budget alignment)
       - Novelty bonus (avoid recent repeats)
       - Quality bonus (based on rating)
       - Nutrition fit (matches diet)
    5. Return restaurants sorted by score (highest first)

    Returns:
        List of restaurants with scores, breakdowns, and reasons
    """

    # Check cache
    cache = get_cache()
    cache_k = cache_key(current_user.id, f"recommendations:window:{window_id}")
    cached = cache.get(cache_k)
    if cached is not None:
        return cached

    # Fetch meal window
    meal_window = session.exec(
        select(MealWindow).where(
            MealWindow.id == window_id,
            MealWindow.user_id == current_user.id,
        )
    ).first()

    if not meal_window:
        raise HTTPException(status_code=404, detail="Meal window not found")

    # Get user preferences
    from backend.models import UserPreferences
    prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    ).first()

    if not prefs:
        raise HTTPException(status_code=400, detail="Please set preferences first")

    # Get candidates
    retriever = CandidateRetriever(session)
    candidates = retriever.get_candidates(
        meal_window,
        max_walk_minutes=prefs.max_walk_minutes,
        allergens=prefs.allergens if prefs.allergens else None,
    )

    # Filter by time pressure
    candidates = retriever.filter_by_time_pressure(candidates, meal_window)

    if not candidates:
        return []

    # Score candidates
    scorer = ScoringEngine(session)
    scored = scorer.score_candidates(
        candidates,
        meal_window,
        budget_per_meal=prefs.budget_per_meal,
    )

    # Convert to response format
    recommendations = []
    for item in scored:
        restaurant = item["restaurant"]
        recommendations.append(
            RecommendationResponse(
                restaurant=RestaurantResponse(
                    id=restaurant.id,
                    name=restaurant.name,
                    lat=restaurant.lat,
                    lng=restaurant.lng,
                    cuisine=restaurant.cuisine,
                    price_tier=restaurant.price_tier,
                    rating=restaurant.rating,
                    rating_count=restaurant.rating_count,
                    source=restaurant.source,
                    hours=restaurant.hours,
                    menu_items=restaurant.menu_items,
                ),
                score=item["score"],
                reason=item["reason"],
                walk_minutes=item["walk_minutes"],
                breakdown=item["breakdown"],
            )
        )

    # Cache result
    cache.set(cache_k, recommendations)

    return recommendations


@router.post("/windows/{window_id}/choose-restaurant/{restaurant_id}")
async def choose_restaurant(
    window_id: int,
    restaurant_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Choose a restaurant for a meal window and record the visit."""
    import os


    # Verify window exists
    meal_window = session.exec(
        select(MealWindow).where(
            MealWindow.id == window_id,
            MealWindow.user_id == current_user.id,
        )
    ).first()

    if not meal_window:
        raise HTTPException(status_code=404, detail="Meal window not found")

    # Verify restaurant exists
    restaurant = session.exec(
        select(Restaurant).where(Restaurant.id == restaurant_id)
    ).first()

    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    # Update meal window - fetch, modify, save
    meal_window.selected_restaurant_id = restaurant_id
    session.add(meal_window)
    session.commit()
    print(f"Updated meal_window {window_id} with selected_restaurant_id = {restaurant_id}")

    # Verify update worked
    updated_window = session.exec(
        select(MealWindow).where(MealWindow.id == window_id)
    ).first()

    # Create and add visit
    visit = Visit(
        user_id=current_user.id,
        restaurant_id=restaurant_id,
    )
    session.add(visit)
    session.commit()
    visit_id = visit.id

    # Invalidate cache
    cache = get_cache()
    cache.invalidate_pattern(f"{current_user.id}:recommendations")

    return {
        "status": "success",
        "visit_id": visit_id,
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
        },
        "message": f"Added {restaurant.name} to your meal plan",
    }


@router.post("/restaurants/{restaurant_id}/feedback")
async def submit_feedback(
    restaurant_id: int,
    feedback: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Submit thumbs up/down feedback for a restaurant."""

    if feedback.feedback not in ["thumbs_up", "thumbs_down"]:
        raise HTTPException(
            status_code=400,
            detail="Feedback must be 'thumbs_up' or 'thumbs_down'",
        )

    # Check if restaurant exists
    restaurant = session.exec(
        select(Restaurant).where(Restaurant.id == restaurant_id)
    ).first()

    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    # Find most recent visit by user for this restaurant
    visit = session.exec(
        select(Visit).where(
            Visit.user_id == current_user.id,
            Visit.restaurant_id == restaurant_id,
        )
        .order_by(Visit.visited_at.desc())
    ).first()

    if not visit:
        # Create a new feedback entry
        visit = Visit(
            user_id=current_user.id,
            restaurant_id=restaurant_id,
            feedback=feedback.feedback,
        )
        session.add(visit)
    else:
        # Update existing visit
        visit.feedback = feedback.feedback

    session.add(visit)
    session.commit()

    # Invalidate cache for all recommendations
    cache = get_cache()
    cache.invalidate_pattern(f"{current_user.id}:recommendations")

    return {
        "status": "success",
        "feedback": feedback.feedback,
        "restaurant": restaurant.name,
        "message": f"Thanks for your feedback on {restaurant.name}",
    }


@router.get("/plans/{plan_id}/export-ics")
async def export_plan_ics(
    plan_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Export meal plan as ICS file."""

    # Fetch plan
    plan = session.exec(
        select(Plan).where(
            Plan.id == plan_id,
            Plan.user_id == current_user.id,
        )
    ).first()

    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    # Fetch plan slots
    slots = session.exec(
        select(PlanSlot).where(PlanSlot.plan_id == plan_id)
    ).all()

    # Generate ICS
    ics_content = generate_plan_ics(plan, slots, session)

    # Return as downloadable file
    return StreamingResponse(
        iter([ics_content]),
        media_type="text/calendar",
        headers={"Content-Disposition": "attachment; filename=meal_plan.ics"},
    )
