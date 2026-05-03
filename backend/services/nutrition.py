"""
Nutrition calculation and recipe selection services.
"""
import json
from typing import List, Dict, Optional, Tuple
from sqlmodel import Session, select
from backend.models import (
    Ingredient,
    RecipeIngredient,
    Recipe,
    RecipeVariant,
    Restaurant,
    DiningHallMenu,
)


class NutritionCalculator:
    """Calculate nutrition information and dietary alignment."""

    def __init__(self, session: Session):
        self.session = session

    def calculate_recipe_macros(self, recipe_id: int) -> Dict[str, float]:
        """
        Calculate total macros for recipe by summing ingredient nutrition * quantity.
        Falls back to stored macros if no ingredients. Returns: {calories, protein, fat, carbs}
        """
        # Get recipe
        recipe = self.session.get(Recipe, recipe_id)
        if not recipe:
            return {"calories": 0, "protein": 0, "fat": 0, "carbs": 0}

        # Get all ingredients for this recipe
        stmt = select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
        recipe_ingredients = self.session.exec(stmt).all()

        total_calories = 0
        total_protein = 0
        total_fat = 0
        total_carbs = 0

        for ri in recipe_ingredients:
            ingredient = self.session.get(Ingredient, ri.ingredient_id)
            if not ingredient:
                continue

            # Convert from per-100g to per-quantity_g
            scale = ri.quantity_g / 100.0
            total_calories += ingredient.calories * scale
            total_protein += ingredient.protein_g * scale
            total_fat += ingredient.fat_g * scale
            total_carbs += ingredient.carbs_g * scale

        # If we calculated macros from ingredients, use those
        if recipe_ingredients:
            # Adjust for servings (divide by number of servings)
            if recipe.servings > 0:
                total_calories /= recipe.servings
                total_protein /= recipe.servings
                total_fat /= recipe.servings
                total_carbs /= recipe.servings
            return {
                "calories": round(total_calories, 1),
                "protein": round(total_protein, 1),
                "fat": round(total_fat, 1),
                "carbs": round(total_carbs, 1),
            }

        # Fallback to stored macros if no ingredients
        if recipe.macros:
            import json
            try:
                stored = json.loads(recipe.macros)
                return {
                    "calories": round(stored.get("calories", 0), 1),
                    "protein": round(stored.get("protein", 0), 1),
                    "fat": round(stored.get("fat", 0), 1),
                    "carbs": round(stored.get("carbs", 0), 1),
                }
            except:
                pass

        return {"calories": 0, "protein": 0, "fat": 0, "carbs": 0}

    def calculate_allergen_conflicts(
        self, recipe_id: int, user_allergens: str
    ) -> List[str]:
        """
        Check if recipe contains any allergens user is allergic to.
        Returns: list of allergens present in recipe
        """
        if not user_allergens:
            return []

        user_allergen_list = [
            a.strip().lower() for a in user_allergens.split(",") if a.strip()
        ]

        # Get all ingredients for this recipe
        stmt = select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
        recipe_ingredients = self.session.exec(stmt).all()

        conflicts = set()
        for ri in recipe_ingredients:
            ingredient = self.session.get(Ingredient, ri.ingredient_id)
            if not ingredient or not ingredient.allergens:
                continue

            ingredient_allergens = [
                a.strip().lower()
                for a in ingredient.allergens.split(",")
                if a.strip()
            ]
            conflicts.update(set(ingredient_allergens) & set(user_allergen_list))

        return sorted(list(conflicts))

    def score_nutrition_fit(
        self, recipe: Recipe, user_diet: str, user_allergens: str
    ) -> float:
        """
        Score nutrition alignment for a recipe (0-1).
        - Match user diet (vegetarian/vegan)
        - No allergen conflicts
        - High protein + moderate calories for meals
        """
        score = 0.8  # baseline

        # Check diet match
        if user_diet == "vegetarian" and recipe.diet == "omnivore":
            # Only penalize if recipe has meat
            if "meat" in recipe.ingredients_json or recipe.allergens:
                score -= 0.25
        elif user_diet == "vegan":
            if recipe.diet in ["omnivore", "vegetarian"]:
                score -= 0.25

        # Check allergens
        conflicts = self.calculate_allergen_conflicts(recipe.id, user_allergens)
        score -= len(conflicts) * 0.1

        # Clamp 0-1
        return max(0.0, min(1.0, score))

    def filter_by_diet(
        self, recipes: List[Recipe], diet: str, allergens: str
    ) -> List[Recipe]:
        """Filter recipes by dietary restrictions."""
        filtered = []

        for recipe in recipes:
            # Check diet match
            if diet == "vegetarian" and recipe.diet == "omnivore":
                continue
            if diet == "vegan" and recipe.diet in ["omnivore", "vegetarian"]:
                continue

            # Check allergens
            conflicts = self.calculate_allergen_conflicts(recipe.id, allergens)
            if conflicts:
                continue

            filtered.append(recipe)

        return filtered


class RecipeSelector:
    """Select and rank recipes for meal windows."""

    def __init__(self, session: Session):
        self.session = session
        self.nutrition_calc = NutritionCalculator(session)

    def get_recipes_for_window(
        self,
        available_minutes: int,
        budget_per_meal: float,
        diet: str,
        allergens: str,
        can_cook: bool = False,
        can_pack: bool = False,
        can_pickup: bool = False,
    ) -> List[Recipe]:
        """
        Get recipes feasible for meal window.
        - Filter by prep_minutes <= available_minutes
        - Filter by cost <= budget
        - Filter by diet + allergens
        - Rank by nutrition score
        """
        # Get all recipes
        stmt = select(Recipe)
        all_recipes = self.session.exec(stmt).all()

        candidates = []
        for recipe in all_recipes:
            # Check feasibility by type
            if can_cook and recipe.cook_minutes <= available_minutes:
                pass
            elif can_pack and recipe.prep_minutes + recipe.cook_minutes <= available_minutes:
                pass
            elif can_pickup and recipe.prep_minutes <= available_minutes:
                pass
            else:
                continue

            # Check cost
            if recipe.cost_per_serving > budget_per_meal:
                continue

            candidates.append(recipe)

        # Filter by diet
        candidates = self.nutrition_calc.filter_by_diet(candidates, diet, allergens)

        # Rank by nutrition score
        candidates.sort(
            key=lambda r: self.nutrition_calc.score_nutrition_fit(r, diet, allergens),
            reverse=True,
        )

        return candidates

    def fork_recipe(
        self,
        user_id: int,
        base_recipe_id: int,
        name: str,
        servings: int,
        ingredient_adjustments: Optional[Dict[int, float]] = None,
    ) -> RecipeVariant:
        """
        Create user-customized variant of base recipe.
        ingredient_adjustments: {ingredient_id: quantity_g}
        """
        base_recipe = self.session.get(Recipe, base_recipe_id)
        if not base_recipe:
            raise ValueError(f"Recipe {base_recipe_id} not found")

        # Start with base recipe ingredients
        base_ingredients = {}
        stmt = select(RecipeIngredient).where(
            RecipeIngredient.recipe_id == base_recipe_id
        )
        for ri in self.session.exec(stmt).all():
            base_ingredients[ri.ingredient_id] = ri.quantity_g

        # Apply adjustments
        if ingredient_adjustments:
            base_ingredients.update(ingredient_adjustments)

        # Scale prep/cook time by servings
        new_prep_minutes = int(base_recipe.prep_minutes * (servings / base_recipe.servings))
        new_cook_minutes = int(base_recipe.cook_minutes * (servings / base_recipe.servings))

        # Calculate new cost
        new_cost = base_recipe.cost_per_serving * (servings / base_recipe.servings)

        # Create variant
        variant = RecipeVariant(
            user_id=user_id,
            base_recipe_id=base_recipe_id,
            name=name,
            servings=servings,
            prep_minutes=new_prep_minutes,
            cook_minutes=new_cook_minutes,
            cost_per_serving=round(new_cost, 2),
            ingredients_json=json.dumps(base_ingredients),
        )

        self.session.add(variant)
        self.session.commit()
        self.session.refresh(variant)

        # Calculate macros for the variant
        # (simplified - in real app would recalculate from adjusted ingredients)
        variant.macros = json.dumps({"calories": 0, "protein": 0, "fat": 0, "carbs": 0})
        self.session.add(variant)
        self.session.commit()

        return variant

    def get_user_recipe_variants(self, user_id: int) -> List[RecipeVariant]:
        """Get all recipe variants created by user."""
        stmt = select(RecipeVariant).where(RecipeVariant.user_id == user_id)
        return self.session.exec(stmt).all()


class ShoppingListGenerator:
    """Generate shopping lists from recipes."""

    def __init__(self, session: Session):
        self.session = session

    def generate_shopping_list(
        self, recipe_ids: List[int], servings_map: Dict[int, int]
    ) -> Dict:
        """
        Generate shopping list for multiple recipes.
        servings_map: {recipe_id: num_servings}
        Returns:
        {
            "by_category": {
                "produce": [
                    {
                        "ingredient_id": 1,
                        "name": "broccoli",
                        "total_quantity_g": 400,
                        "category": "produce",
                        "prices": [
                            {store, price_per_unit, url}
                        ],
                        "best_price": 2.49
                    }
                ]
            },
            "total_cost_by_store": {store: total},
            "best_store": "Kroger",
            "allergen_warnings": []
        }
    """
        # Aggregate ingredients
        ingredient_quantities = {}  # {ingredient_id: total_quantity_g}
        allergens_found = set()

        for recipe_id, num_servings in servings_map.items():
            recipe = self.session.get(Recipe, recipe_id)
            if not recipe:
                continue

            # Scale factor for requested servings
            scale = num_servings / recipe.servings if recipe.servings > 0 else 1

            # Get recipe ingredients
            stmt = select(RecipeIngredient).where(
                RecipeIngredient.recipe_id == recipe_id
            )
            for ri in self.session.exec(stmt).all():
                ingredient_id = ri.ingredient_id
                scaled_quantity = ri.quantity_g * scale

                if ingredient_id in ingredient_quantities:
                    ingredient_quantities[ingredient_id] += scaled_quantity
                else:
                    ingredient_quantities[ingredient_id] = scaled_quantity

            # Collect allergens
            if recipe.allergens:
                for allergen in recipe.allergens.split(","):
                    allergens_found.add(allergen.strip())

        # Build shopping list by category with prices
        from backend.models import IngredientPrice

        by_category = {}
        total_cost_by_store = {}

        for ingredient_id, total_qty in ingredient_quantities.items():
            ingredient = self.session.get(Ingredient, ingredient_id)
            if not ingredient:
                continue

            # Get prices from all stores
            stmt = select(IngredientPrice).where(
                IngredientPrice.ingredient_id == ingredient_id
            )
            prices = self.session.exec(stmt).all()

            price_list = [
                {
                    "store": p.store,
                    "price_per_unit": p.price_per_unit,
                    "url": p.url or "",
                }
                for p in prices
            ]

            best_price = min([p["price_per_unit"] for p in price_list], default=0)

            item = {
                "ingredient_id": ingredient_id,
                "name": ingredient.name,
                "quantity_g": round(total_qty, 1),
                "category": ingredient.category,
                "prices": price_list,
                "best_price": best_price,
            }

            # Organize by category
            category = ingredient.category
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(item)

            # Add to store totals
            for price_info in price_list:
                store = price_info["store"]
                cost = price_info["price_per_unit"] * total_qty
                if store not in total_cost_by_store:
                    total_cost_by_store[store] = 0
                total_cost_by_store[store] += cost

        # Find best store
        best_store = (
            min(total_cost_by_store.items(), key=lambda x: x[1])[0]
            if total_cost_by_store
            else ""
        )

        return {
            "by_category": by_category,
            "total_cost_by_store": {
                store: round(cost, 2) for store, cost in total_cost_by_store.items()
            },
            "best_store": best_store,
            "allergen_warnings": sorted(list(allergens_found)),
        }
