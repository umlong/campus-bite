from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from datetime import datetime, timedelta
from pydantic import BaseModel

from backend.database import get_session
from backend.models import User, Event, MealWindow, UserPreferences
from backend.security import get_current_user
from backend.services.window_generator import generate_meal_windows

class PrepMealRequest(BaseModel):
    meal_name: str = "Self-Prepared Meal"

router = APIRouter()


@router.get("/")
async def get_meal_windows(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    from backend.models import Restaurant

    windows = session.exec(
        select(MealWindow)
        .where(MealWindow.user_id == current_user.id)
        .order_by(MealWindow.start)
    ).all()

    # Enrich with restaurant data
    result = []
    for window in windows:
        window_dict = {
            "id": window.id,
            "user_id": window.user_id,
            "week_start": window.week_start,
            "start": window.start,
            "end": window.end,
            "origin_lat": window.origin_lat,
            "origin_lng": window.origin_lng,
            "destination_lat": window.destination_lat,
            "destination_lng": window.destination_lng,
            "available_minutes": window.available_minutes,
            "can_cook": window.can_cook,
            "can_pack": window.can_pack,
            "can_pickup": window.can_pickup,
            "can_dine_in": window.can_dine_in,
            "selected_restaurant_id": window.selected_restaurant_id,
            "selected_restaurant": None,
            "is_self_prep": window.is_self_prep,
            "self_prep_name": window.self_prep_name,
            "created_at": window.created_at,
        }

        if window.selected_restaurant_id:
            restaurant = session.exec(
                select(Restaurant).where(Restaurant.id == window.selected_restaurant_id)
            ).first()
            if restaurant:
                window_dict["selected_restaurant"] = {
                    "id": restaurant.id,
                    "name": restaurant.name,
                    "lat": restaurant.lat,
                    "lng": restaurant.lng,
                    "cuisine": restaurant.cuisine,
                    "price_tier": restaurant.price_tier,
                    "rating": restaurant.rating,
                    "rating_count": restaurant.rating_count,
                    "hours": restaurant.hours,
                }

        result.append(window_dict)

    return result


@router.post("/regenerate")
async def regenerate_windows(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    # Get user events and preferences
    events = session.exec(
        select(Event).where(Event.user_id == current_user.id).order_by(Event.start)
    ).all()

    prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    ).first()

    if not prefs:
        prefs = UserPreferences(user_id=current_user.id)
        session.add(prefs)
        session.commit()

    # Generate windows
    windows = generate_meal_windows(events, prefs)

    # Clear existing windows
    session.query(MealWindow).filter(MealWindow.user_id == current_user.id).delete()

    # Store new windows
    for window_data in windows:
        db_window = MealWindow(
            user_id=current_user.id,
            week_start=window_data["week_start"],
            start=window_data["start"],
            end=window_data["end"],
            origin_lat=window_data.get("origin_lat"),
            origin_lng=window_data.get("origin_lng"),
            destination_lat=window_data.get("destination_lat"),
            destination_lng=window_data.get("destination_lng"),
            available_minutes=window_data["available_minutes"],
            can_cook=window_data.get("can_cook", False),
            can_pack=window_data.get("can_pack", False),
            can_pickup=window_data.get("can_pickup", False),
            can_dine_in=window_data.get("can_dine_in", False),
        )
        session.add(db_window)

    session.commit()

    return {
        "status": "success",
        "message": f"Generated {len(windows)} meal windows",
        "count": len(windows),
    }


@router.delete("/clear-all", response_model=dict)
async def clear_meal_windows(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    deleted_count = session.query(MealWindow).filter(MealWindow.user_id == current_user.id).delete()
    session.commit()
    return {"status": "success", "deleted": deleted_count}


@router.post("/{window_id}/clear-selection")
async def clear_window_selection(
    window_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    window = session.exec(
        select(MealWindow).where(
            MealWindow.id == window_id,
            MealWindow.user_id == current_user.id,
        )
    ).first()

    if not window:
        raise HTTPException(status_code=404, detail="Meal window not found")

    window.selected_restaurant_id = None
    window.is_self_prep = False
    window.self_prep_name = None
    session.add(window)
    session.commit()

    return {
        "status": "success",
        "message": "Selection cleared",
    }


@router.post("/{window_id}/mark-self-prep")
async def mark_window_as_self_prep(
    window_id: int,
    request: PrepMealRequest = PrepMealRequest(),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    window = session.exec(
        select(MealWindow).where(
            MealWindow.id == window_id,
            MealWindow.user_id == current_user.id,
        )
    ).first()

    if not window:
        raise HTTPException(status_code=404, detail="Meal window not found")

    window.is_self_prep = True
    window.self_prep_name = request.meal_name
    window.selected_restaurant_id = None
    session.add(window)
    session.commit()

    return {
        "status": "success",
        "message": "Meal window marked as self-prep",
        "window": {
            "id": window.id,
            "is_self_prep": window.is_self_prep,
            "self_prep_name": window.self_prep_name,
        }
    }
