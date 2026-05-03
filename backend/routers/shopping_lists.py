"""Shopping list management endpoints."""
import json
from typing import List, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlmodel import Session, select
from pydantic import BaseModel

from backend.database import get_session
from backend.models import User, SavedShoppingList
from backend.security import get_current_user

router = APIRouter()


@router.post("/")
async def save_shopping_list(
    name: str = Body(...),
    recipe_ids: List[int] = Body(...),
    servings_map: Dict[int, int] = Body(...),
    shopping_list_data: Dict = Body(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Save a shopping list."""
    # Extract total cost and best store from shopping_list_data
    total_cost_by_store = shopping_list_data.get("total_cost_by_store", {})
    best_store = shopping_list_data.get("best_store", "Unknown")
    total_cost = total_cost_by_store.get(best_store, 0.0)

    # Create saved shopping list
    saved_list = SavedShoppingList(
        user_id=current_user.id,
        name=name,
        recipe_ids=json.dumps(recipe_ids),
        servings_map=json.dumps(servings_map),
        shopping_list_data=json.dumps(shopping_list_data),
        total_cost=total_cost,
        best_store=best_store,
    )
    session.add(saved_list)
    session.commit()
    session.refresh(saved_list)

    return {
        "status": "success",
        "id": saved_list.id,
        "message": "Shopping list saved",
    }


@router.get("/")
async def list_saved_shopping_lists(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """List all saved shopping lists for user."""
    lists = session.exec(
        select(SavedShoppingList).where(SavedShoppingList.user_id == current_user.id)
    ).all()

    result = []
    for lst in lists:
        try:
            recipe_ids = json.loads(lst.recipe_ids)
        except (json.JSONDecodeError, TypeError):
            recipe_ids = []
        result.append(
            {
                "id": lst.id,
                "name": lst.name,
                "total_cost": lst.total_cost,
                "best_store": lst.best_store,
                "recipe_count": len(recipe_ids),
                "created_at": lst.created_at.isoformat(),
            }
        )

    return result


@router.get("/{list_id}")
async def get_saved_shopping_list(
    list_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get a specific saved shopping list."""
    saved_list = session.get(SavedShoppingList, list_id)

    if not saved_list or saved_list.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Shopping list not found")

    try:
        recipe_ids = json.loads(saved_list.recipe_ids)
        servings_map = json.loads(saved_list.servings_map)
        shopping_list_data = json.loads(saved_list.shopping_list_data)
    except (json.JSONDecodeError, TypeError):
        recipe_ids = []
        servings_map = {}
        shopping_list_data = {}

    return {
        "id": saved_list.id,
        "name": saved_list.name,
        "recipe_ids": recipe_ids,
        "servings_map": servings_map,
        "shopping_list_data": shopping_list_data,
        "total_cost": saved_list.total_cost,
        "best_store": saved_list.best_store,
        "created_at": saved_list.created_at.isoformat(),
    }


@router.put("/{list_id}")
async def update_saved_shopping_list(
    list_id: int,
    name: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Update a saved shopping list name."""
    saved_list = session.get(SavedShoppingList, list_id)

    if not saved_list or saved_list.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Shopping list not found")

    saved_list.name = name
    session.add(saved_list)
    session.commit()

    return {"status": "success"}


@router.delete("/{list_id}")
async def delete_saved_shopping_list(
    list_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Delete a saved shopping list."""
    saved_list = session.get(SavedShoppingList, list_id)

    if not saved_list or saved_list.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Shopping list not found")

    session.delete(saved_list)
    session.commit()

    return {"status": "success"}
