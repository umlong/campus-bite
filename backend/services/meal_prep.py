"""
Meal prep suggestions service - batch cooking and leftovers.
"""
from sqlmodel import Session, select
from backend.models import Recipe, Ingredient, RecipeIngredient


class MealPrepService:
    """Suggest batch cooking and leftovers usage."""

    def __init__(self, session: Session):
        self.session = session

    def suggest_batch_recipes(self, user_id: int, budget: float = 100.0) -> dict:
        """Suggest recipes that batch well together."""
        # Get all recipes under budget
        stmt = select(Recipe).where(Recipe.cost_per_serving * Recipe.servings <= budget)
        recipes = self.session.exec(stmt).all()

        # Group by prep_minutes (recipes with similar prep time can be batched)
        prep_groups = {}
        for recipe in recipes:
            prep_key = recipe.prep_minutes // 10 * 10  # Group by 10-min blocks
            if prep_key not in prep_groups:
                prep_groups[prep_key] = []
            prep_groups[prep_key].append(recipe)

        suggestions = []
        for prep_block, recipes_in_block in prep_groups.items():
            if len(recipes_in_block) >= 2:  # Only suggest if 2+ recipes
                total_cost = sum(r.cost_per_serving * r.servings for r in recipes_in_block)
                individual_cost = sum(r.cost_per_serving for r in recipes_in_block)
                savings = individual_cost * 0.15  # Estimate 15% savings from batching

                suggestions.append({
                    "prep_time_block": f"{prep_block}-{prep_block+10} minutes",
                    "recipes": [
                        {
                            "id": r.id,
                            "name": r.name,
                            "prep_minutes": r.prep_minutes,
                            "cook_minutes": r.cook_minutes,
                            "cost_per_serving": r.cost_per_serving,
                            "servings": r.servings,
                        }
                        for r in recipes_in_block
                    ],
                    "total_cost": round(total_cost, 2),
                    "estimated_savings": round(savings, 2),
                    "efficiency_score": len(recipes_in_block) / 2.0,  # 0-1 scale
                })

        return {
            "budget": budget,
            "suggestions_count": len(suggestions),
            "batch_suggestions": sorted(suggestions, key=lambda x: x["efficiency_score"], reverse=True),
        }

    def suggest_leftovers_usage(self, available_ingredients: list) -> dict:
        """Suggest recipes using leftover ingredients.

        Args:
            available_ingredients: List of {ingredient_id: quantity_g}
        """
        # Find recipes that use these ingredients
        matched_recipes = {}

        for ingredient_id in available_ingredients:
            stmt = select(RecipeIngredient).where(
                RecipeIngredient.ingredient_id == ingredient_id
            )
            recipe_ingredients = self.session.exec(stmt).all()

            for ri in recipe_ingredients:
                if ri.recipe_id not in matched_recipes:
                    matched_recipes[ri.recipe_id] = 0
                matched_recipes[ri.recipe_id] += 1

        # Score recipes by how many ingredients they use
        scored_recipes = []
        for recipe_id, ingredient_count in matched_recipes.items():
            recipe = self.session.get(Recipe, recipe_id)
            if recipe:
                # Calculate match percentage
                stmt = select(RecipeIngredient).where(
                    RecipeIngredient.recipe_id == recipe_id
                )
                total_ingredients = len(self.session.exec(stmt).all())
                match_percentage = (ingredient_count / total_ingredients * 100) if total_ingredients else 0

                scored_recipes.append({
                    "recipe_id": recipe.id,
                    "recipe_name": recipe.name,
                    "match_percentage": round(match_percentage, 1),
                    "ingredient_count": ingredient_count,
                    "total_ingredients": total_ingredients,
                    "cost_per_serving": recipe.cost_per_serving,
                    "prep_minutes": recipe.prep_minutes,
                })

        # Sort by match percentage
        scored_recipes.sort(key=lambda x: x["match_percentage"], reverse=True)

        return {
            "available_ingredients_count": len(available_ingredients),
            "suggested_recipes": scored_recipes[:5],  # Top 5
        }

    def calculate_batch_efficiency(self, recipe_ids: list) -> dict:
        """Calculate cost and time savings from batch cooking."""
        recipes = []
        for recipe_id in recipe_ids:
            recipe = self.session.get(Recipe, recipe_id)
            if recipe:
                recipes.append(recipe)

        if not recipes:
            return {"status": "no_recipes"}

        # Individual cooking
        individual_time = sum(r.prep_minutes + r.cook_minutes for r in recipes)
        individual_cost = sum(r.cost_per_serving for r in recipes)

        # Batch cooking (estimate 20-30% time savings, 15% cost savings)
        batch_time = individual_time * 0.75
        batch_cost = individual_cost * 0.85

        time_saved = individual_time - batch_time
        cost_saved = individual_cost - batch_cost

        return {
            "recipe_count": len(recipes),
            "individual": {
                "total_time_minutes": individual_time,
                "total_cost": round(individual_cost, 2),
            },
            "batch": {
                "total_time_minutes": round(batch_time, 1),
                "total_cost": round(batch_cost, 2),
            },
            "savings": {
                "time_minutes": round(time_saved, 1),
                "time_percentage": round((time_saved / individual_time * 100) if individual_time else 0, 1),
                "cost_dollars": round(cost_saved, 2),
                "cost_percentage": round((cost_saved / individual_cost * 100) if individual_cost else 0, 1),
            },
            "recommendation": "Batch cooking is recommended!" if time_saved > 20 else "Individual cooking is faster",
        }
