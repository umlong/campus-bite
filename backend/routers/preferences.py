from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from pydantic import BaseModel, field_validator
from typing import Optional

from backend.database import get_session
from backend.models import User, UserPreferences
from backend.security import get_current_user
from backend.services.cache import get_cache

router = APIRouter()

VALID_DIETS = {"omnivore", "vegetarian", "vegan"}


class PreferencesUpdate(BaseModel):
    timezone: Optional[str] = None
    budget_per_meal: Optional[float] = None
    diet: Optional[str] = None
    allergens: Optional[str] = None
    max_walk_minutes: Optional[int] = None
    has_kitchen: Optional[bool] = None
    home_lat: Optional[float] = None
    home_lng: Optional[float] = None

    @field_validator("budget_per_meal")
    @classmethod
    def validate_budget(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Budget must be greater than 0")
        if v is not None and v > 1000:
            raise ValueError("Budget seems too high (> $1000)")
        return v

    @field_validator("max_walk_minutes")
    @classmethod
    def validate_walk_minutes(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v < 1:
            raise ValueError("Walk time must be at least 1 minute")
        if v is not None and v > 120:
            raise ValueError("Walk time must be less than 120 minutes")
        return v

    @field_validator("diet")
    @classmethod
    def validate_diet(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.lower() not in VALID_DIETS:
            raise ValueError(f"Diet must be one of: {', '.join(VALID_DIETS)}")
        return v.lower() if v else v

    @field_validator("home_lat", "home_lng")
    @classmethod
    def validate_coordinates(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and (v < -180 or v > 180):
            raise ValueError("Coordinates must be valid lat/lng (-180 to 180)")
        return v


class PreferencesResponse(BaseModel):
    timezone: str
    budget_per_meal: float
    diet: str
    allergens: str
    max_walk_minutes: int
    has_kitchen: bool
    home_lat: Optional[float]
    home_lng: Optional[float]


@router.get("/", response_model=PreferencesResponse)
async def get_preferences(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    ).first()

    if not prefs:
        # Create default preferences
        prefs = UserPreferences(user_id=current_user.id)
        session.add(prefs)
        session.commit()
        session.refresh(prefs)

    return prefs


@router.put("/", response_model=PreferencesResponse)
async def update_preferences(
    preferences: PreferencesUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    db_prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    ).first()

    if not db_prefs:
        db_prefs = UserPreferences(user_id=current_user.id)

    update_data = preferences.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_prefs, key, value)

    session.add(db_prefs)
    session.commit()
    session.refresh(db_prefs)

    # Invalidate cache
    cache = get_cache()
    cache.invalidate_pattern(f"{current_user.id}:recommendations")

    return db_prefs


@router.delete("/reset")
async def reset_preferences(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    db_prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    ).first()

    if db_prefs:
        session.delete(db_prefs)
        session.commit()

    prefs = UserPreferences(user_id=current_user.id)
    session.add(prefs)
    session.commit()
    session.refresh(prefs)

    cache = get_cache()
    cache.invalidate_pattern(f"{current_user.id}:recommendations")

    return {"status": "success", "message": "Preferences reset to defaults"}
