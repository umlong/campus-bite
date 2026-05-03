"""
Advanced recipe search with filtering.
"""
from sqlmodel import Session, select
from backend.models import Recipe, Ingredient, RecipeIngredient


class RecipeSearchService:
    """Search and filter recipes by multiple criteria."""

    def __init__(self, session: Session):
        self.session = session

    def search_recipes(
        self,
        query: str = "",
        diet: str = None,
        ingredient_ids: list = None,
        max_prep_time: int = None,
        max_cost: float = None,
        min_calories: int = None,
        max_calories: int = None,
        allergens_exclude: str = "",
    ) -> list:
        """Search recipes with multiple filters."""
        stmt = select(Recipe)

        # Full-text search on name
        if query:
            stmt = stmt.where(Recipe.name.ilike(f"%{query}%"))

        # Diet filter
        if diet:
            if diet == "vegan":
                stmt = stmt.where(Recipe.diet == "vegan")
            elif diet == "vegetarian":
                stmt = stmt.where(Recipe.diet.in_(["vegetarian", "vegan"]))
            # omnivore includes all

        # Prep time filter
        if max_prep_time:
            stmt = stmt.where(Recipe.prep_minutes <= max_prep_time)

        # Cost filter
        if max_cost:
            stmt = stmt.where(Recipe.cost_per_serving <= max_cost)

        # Allergen exclusion
        if allergens_exclude:
            allergen_list = [a.strip() for a in allergens_exclude.split(",")]
            for allergen in allergen_list:
                stmt = stmt.where(~Recipe.allergens.ilike(f"%{allergen}%"))

        recipes = self.session.exec(stmt).all()

        # Ingredient filtering (post-fetch as requires joins)
        if ingredient_ids:
            recipes = self._filter_by_ingredients(recipes, ingredient_ids)

        # Sort by relevance (prep time, then cost)
        recipes = sorted(recipes, key=lambda r: (r.prep_minutes, r.cost_per_serving))

        return recipes

    def _filter_by_ingredients(self, recipes: list, ingredient_ids: list) -> list:
        """Filter recipes that contain specified ingredients."""
        filtered = []

        for recipe in recipes:
            stmt = select(RecipeIngredient).where(
                RecipeIngredient.recipe_id == recipe.id,
                RecipeIngredient.ingredient_id.in_(ingredient_ids),
            )
            matches = self.session.exec(stmt).all()

            if matches:
                filtered.append(recipe)

        return filtered

    def get_recipes_by_ingredient(self, ingredient_id: int) -> list:
        """Get all recipes containing ingredient."""
        stmt = select(RecipeIngredient).where(
            RecipeIngredient.ingredient_id == ingredient_id
        )
        recipe_ingredients = self.session.exec(stmt).all()

        recipe_ids = [ri.recipe_id for ri in recipe_ingredients]

        if not recipe_ids:
            return []

        stmt = select(Recipe).where(Recipe.id.in_(recipe_ids))
        recipes = self.session.exec(stmt).all()

        return recipes

    def get_recipes_by_time(self, max_minutes: int) -> list:
        """Get recipes that can be prepared in time."""
        stmt = select(Recipe).where(
            Recipe.prep_minutes + Recipe.cook_minutes <= max_minutes
        ).order_by(Recipe.prep_minutes + Recipe.cook_minutes)

        return self.session.exec(stmt).all()

    def get_budget_recipes(self, max_cost: float) -> list:
        """Get recipes under budget."""
        stmt = select(Recipe).where(
            Recipe.cost_per_serving <= max_cost
        ).order_by(Recipe.cost_per_serving)

        return self.session.exec(stmt).all()

    def get_recipe_details(self, recipe_id: int) -> dict:
        """Get full recipe details with ingredients."""
        recipe = self.session.get(Recipe, recipe_id)

        if not recipe:
            return None

        # Get ingredients
        stmt = select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
        recipe_ingredients = self.session.exec(stmt).all()

        ingredients = []
        for ri in recipe_ingredients:
            ingredient = self.session.get(Ingredient, ri.ingredient_id)
            if ingredient:
                ingredients.append({
                    "id": ingredient.id,
                    "name": ingredient.name,
                    "quantity_g": ri.quantity_g,
                    "category": ingredient.category,
                    "allergens": ingredient.allergens,
                })

        return {
            "id": recipe.id,
            "name": recipe.name,
            "prep_minutes": recipe.prep_minutes,
            "cook_minutes": recipe.cook_minutes,
            "total_time": recipe.prep_minutes + recipe.cook_minutes,
            "cost_per_serving": recipe.cost_per_serving,
            "servings": recipe.servings,
            "diet": recipe.diet,
            "allergens": recipe.allergens,
            "ingredients": ingredients,
            "created_at": recipe.created_at.isoformat() if recipe.created_at else None,
        }
