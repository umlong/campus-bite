from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from backend.database import get_session
from backend.models import User, Favorite
from backend.security import get_current_user

router = APIRouter()


@router.get("/")
async def list_favorites(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    favorites = session.exec(
        select(Favorite).where(Favorite.user_id == current_user.id)
    ).all()
    return favorites


@router.delete("/clear-all", response_model=dict)
async def clear_all_favorites(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    deleted_count = session.query(Favorite).filter(Favorite.user_id == current_user.id).delete()
    session.commit()
    return {"status": "success", "deleted": deleted_count}


@router.post("/add/{restaurant_id}")
async def add_favorite(
    restaurant_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.exec(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.entity_id == restaurant_id,
            Favorite.entity_type == "restaurant",
        )
    ).first()

    if existing:
        return {"status": "already_exists"}

    favorite = Favorite(user_id=current_user.id, entity_id=restaurant_id, entity_type="restaurant")
    session.add(favorite)
    session.commit()
    return {"status": "success"}


@router.delete("/remove/{restaurant_id}")
async def remove_favorite(
    restaurant_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    favorite = session.exec(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.entity_id == restaurant_id,
            Favorite.entity_type == "restaurant",
        )
    ).first()

    if not favorite:
        return {"status": "not_found"}

    session.delete(favorite)
    session.commit()
    return {"status": "success"}
