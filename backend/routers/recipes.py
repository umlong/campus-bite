"""
Recipe, shopping list, and optimization endpoints.
"""
import json
from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from backend.database import get_session
from backend.security import get_current_user
from backend.models import User, MealWindow, Recipe, RecipeVariant, DiningHallMenu
from backend.services.nutrition import (
    NutritionCalculator,
    RecipeSelector,
    ShoppingListGenerator,
)
from backend.services.dining_scraper import DiningHallScraper
from backend.services.optimizer import WeeklyMealOptimizer
from backend.services.cache import get_cache

router = APIRouter()


@router.get("/window/{window_id}")
def get_recipes_for_window(
    window_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get recipes available for a meal window."""
    # Get window
    window = session.get(MealWindow, window_id)
    if not window or window.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Window not found")

    # Get user preferences
    from backend.models import UserPreferences

    prefs = session.exec(
        select(UserPreferences).where(UserPreferences.user_id == current_user.id)
    ).first()

    if not prefs:
        raise HTTPException(status_code=400, detail="Please set your preferences first")

    # Get recipes for window
    selector = RecipeSelector(session)
    recipes = selector.get_recipes_for_window(
        available_minutes=window.available_minutes,
        budget_per_meal=prefs.budget_per_meal,
        diet=prefs.diet,
        allergens=prefs.allergens,
        can_cook=window.can_cook,
        can_pack=window.can_pack,
        can_pickup=window.can_pickup,
    )

    # Format response
    result = []
    nutrition_calc = NutritionCalculator(session)
    for recipe in recipes:
        macros = nutrition_calc.calculate_recipe_macros(recipe.id)
        allergen_conflicts = nutrition_calc.calculate_allergen_conflicts(
            recipe.id, prefs.allergens
        )

        # Get ingredients
        from backend.models import RecipeIngredient, Ingredient

        ingredients = []
        recipe_ingredients = session.exec(
            select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe.id)
        ).all()
        for ri in recipe_ingredients:
            ingredient = session.get(Ingredient, ri.ingredient_id)
            if ingredient:
                ingredients.append(
                    {
                        "id": ingredient.id,
                        "name": ingredient.name,
                        "quantity_g": ri.quantity_g,
                        "allergens": ingredient.allergens,
                    }
                )

        item = {
            "id": recipe.id,
            "name": recipe.name,
            "prep_minutes": recipe.prep_minutes,
            "cook_minutes": recipe.cook_minutes,
            "cost_per_serving": recipe.cost_per_serving,
            "servings": recipe.servings,
            "diet": recipe.diet,
            "macros": macros,
            "ingredients": ingredients,
            "allergen_conflicts": allergen_conflicts,
        }
        print(f"DEBUG ENDPOINT: {recipe.id} {recipe.name} macros={macros}")
        result.append(item)

    return result


@router.post("/{recipe_id}/fork")
def fork_recipe(
    recipe_id: int,
    name: str,
    servings: int,
    ingredient_adjustments: Optional[dict] = None,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Create a user-customized variant of a recipe."""
    selector = RecipeSelector(session)

    try:
        variant = selector.fork_recipe(
            user_id=current_user.id,
            base_recipe_id=recipe_id,
            name=name,
            servings=servings,
            ingredient_adjustments=ingredient_adjustments,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {
        "variant_id": variant.id,
        "name": variant.name,
        "servings": variant.servings,
        "prep_minutes": variant.prep_minutes,
        "cook_minutes": variant.cook_minutes,
        "cost_per_serving": variant.cost_per_serving,
        "message": "Recipe variant created",
    }


@router.post("/shopping-list")
def generate_shopping_list(
    recipe_ids: List[int],
    servings_map: dict,  # {recipe_id: servings}
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Generate shopping list for selected recipes."""
    generator = ShoppingListGenerator(session)

    shopping_list = generator.generate_shopping_list(
        recipe_ids=recipe_ids, servings_map=servings_map
    )

    return shopping_list


@router.get("/dining-halls/menus")
def get_dining_hall_menus(
    date_target: Optional[date] = Query(None),
    meal_type: Optional[str] = Query(None),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get dining hall menus for specific date and meal type."""
    try:
        scraper = DiningHallScraper(session)

        if not date_target:
            date_target = date.today()

        # Update menus if needed
        scraper.update_menus_if_needed()

        # Get menus
        menus = scraper.get_menus_for_date(date_target, meal_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching menus: {str(e)}")

    # Format response
    result = []
    for menu in menus:
        try:
            items = json.loads(menu.items) if menu.items else []
        except (json.JSONDecodeError, TypeError):
            items = []
        result.append(
            {
                "dining_hall": menu.dining_hall,
                "date": menu.date.isoformat() if menu.date else None,
                "meal_type": menu.meal_type,
                "items": items,
                "last_scraped": menu.last_scraped.isoformat() if menu.last_scraped else None,
            }
        )

    return result


@router.get("/variants")
def get_user_recipe_variants(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get all recipe variants created by user."""
    selector = RecipeSelector(session)
    variants = selector.get_user_recipe_variants(current_user.id)

    return [
        {
            "id": v.id,
            "base_recipe_id": v.base_recipe_id,
            "name": v.name,
            "servings": v.servings,
            "prep_minutes": v.prep_minutes,
            "cost_per_serving": v.cost_per_serving,
            "created_at": v.created_at.isoformat(),
        }
        for v in variants
    ]


@router.post("/optimize/week")
def optimize_weekly_plan(
    week_start: Optional[date] = Query(None),
    target_budget: Optional[float] = Query(None),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Optimize entire week's meal plan for budget, nutrition, variety."""
    if not week_start:
        week_start = date.today()

    # Convert date to datetime
    week_start_dt = datetime.combine(week_start, datetime.min.time())

    optimizer = WeeklyMealOptimizer(session)
    result = optimizer.optimize_week(
        user_id=current_user.id,
        week_start=week_start_dt,
        target_budget=target_budget,
    )

    if result.get("status") == "failed":
        raise HTTPException(status_code=400, detail=result.get("message"))

    return result
