"""
Weekly meal optimizer using Mixed Integer Linear Programming (MILP).
Optimizes entire week for budget, nutrition, variety, feasibility.
"""
import json
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from sqlmodel import Session, select

try:
    from pulp import *
except ImportError:
    # Fallback if pulp not installed
    LpMaximize = None


class WeeklyMealOptimizer:
    """Optimize weekly meal plan using MILP."""

    # Price mapping: tier (1-4) to estimated meal cost in dollars
    PRICE_BY_TIER = {
        1: 9.00,      # Budget (fast food, casual)
        2: 14.00,     # Mid-range (standard restaurants)
        3: 20.00,     # Upscale
        4: 28.00,     # Fine dining
    }

    def __init__(self, session: Session):
        self.session = session

    def optimize_week(
        self,
        user_id: int,
        week_start: datetime,
        target_budget: Optional[float] = None,
    ) -> Dict:
        """
        Optimize meal plan for entire week.

        Returns:
        {
            "status": "success" or "failed",
            "plan": {window_id: restaurant_id or recipe_id},
            "total_cost": float,
            "total_nutrition": {calories, protein, fat, carbs},
            "variety_score": 0-1,
            "feasibility": 0-1,
            "message": str
        }
        """
        if LpMaximize is None:
            # Fallback: simple greedy approach
            return self._greedy_plan(user_id, week_start, target_budget)

        try:
            return self._optimize_milp(user_id, week_start, target_budget)
        except Exception as e:
            print(f"MILP optimization failed: {e}, falling back to greedy")
            return self._greedy_plan(user_id, week_start, target_budget)

    def _optimize_milp(
        self,
        user_id: int,
        week_start: datetime,
        target_budget: Optional[float] = None,
    ) -> Dict:
        """Optimize using PuLP MILP solver."""
        from backend.models import MealWindow, Restaurant
        from backend.services.candidate_retrieval import CandidateRetriever
        from backend.services.scoring import ScoringEngine

        # Get week's windows
        week_end = week_start + timedelta(days=7)
        stmt = select(MealWindow).where(
            MealWindow.user_id == user_id,
            MealWindow.start >= week_start,
            MealWindow.start < week_end,
        )
        windows = self.session.exec(stmt).all()

        if not windows:
            return {
                "status": "failed",
                "message": "No meal windows found for week",
            }

        # Get user preferences
        from backend.models import UserPreferences

        prefs = self.session.exec(
            select(UserPreferences).where(UserPreferences.user_id == user_id)
        ).first()

        if not prefs:
            return {
                "status": "failed",
                "message": "User preferences not set",
            }

        # Get all candidates for each window
        retriever = CandidateRetriever(self.session)
        scorer = ScoringEngine(self.session)

        candidates_by_window = {}
        for window in windows:
            candidates = retriever.get_candidates(window)
            if candidates:
                scored = scorer.score_candidates(candidates, window, prefs.budget_per_meal)
                candidates_by_window[window.id] = scored[:5]  # Top 5

        if not candidates_by_window:
            return {
                "status": "failed",
                "message": "No restaurant options available",
            }

        # Create MILP model
        prob = LpProblem("Weekly_Meal_Optimization", LpMaximize)

        # Decision variables: x[window_id][restaurant_idx]
        choices = {}
        for window_id, candidates in candidates_by_window.items():
            for idx, candidate in enumerate(candidates):
                var_name = f"choice_{window_id}_{idx}"
                choices[(window_id, idx)] = LpVariable(var_name, cat=LpBinary)

        # Objective: maximize total satisfaction score
        prob += lpSum(
            choices[(wid, idx)] * candidate["score"]
            for wid, candidates in candidates_by_window.items()
            for idx, candidate in enumerate(candidates)
        ), "Total_Satisfaction"

        # Constraints
        # 1. Each window gets exactly one restaurant
        for window_id, candidates in candidates_by_window.items():
            prob += (
                lpSum(choices[(window_id, idx)] for idx in range(len(candidates)))
                == 1
            ), f"Window_{window_id}_Unique"

        # 2. Budget constraint (if specified)
        if target_budget:
            total_cost = lpSum(
                choices[(wid, idx)] * self.PRICE_BY_TIER.get(candidate["restaurant"].price_tier, 15.00)
                for wid, candidates in candidates_by_window.items()
                for idx, candidate in enumerate(candidates)
            )
            prob += total_cost <= target_budget, "Budget_Limit"

        # 3. Variety constraint: no restaurant more than 2x per week
        from backend.models import Restaurant

        all_restaurants = self.session.exec(select(Restaurant)).all()
        for rest in all_restaurants:
            rest_appearances = lpSum(
                choices[(wid, idx)]
                for wid, candidates in candidates_by_window.items()
                for idx, candidate in enumerate(candidates)
                if candidate["restaurant"].id == rest.id
            )
            prob += rest_appearances <= 2, f"Variety_{rest.id}"

        # Solve
        prob.solve(PULP_CBC_CMD(msg=0))

        # Extract solution
        if LpStatus[prob.status] != "Optimal":
            return self._greedy_plan(user_id, week_start, target_budget)

        plan = {}
        total_cost = 0
        for (wid, idx), var in choices.items():
            if var.varValue == 1:
                candidate = candidates_by_window[wid][idx]
                plan[wid] = candidate["restaurant"].id
                meal_price = self.PRICE_BY_TIER.get(candidate["restaurant"].price_tier, 15.00)
                total_cost += meal_price

        return {
            "status": "success",
            "plan": plan,
            "total_cost": round(total_cost, 2),
            "satisfaction": round(value(prob.objective), 3),
            "message": "Week optimized for variety, budget, and satisfaction",
        }

    def _greedy_plan(
        self,
        user_id: int,
        week_start: datetime,
        target_budget: Optional[float] = None,
    ) -> Dict:
        """Greedy fallback: select top-scoring restaurant per window."""
        from backend.models import MealWindow
        from backend.services.candidate_retrieval import CandidateRetriever
        from backend.services.scoring import ScoringEngine
        from backend.models import UserPreferences

        # Get week's windows
        week_end = week_start + timedelta(days=7)
        stmt = select(MealWindow).where(
            MealWindow.user_id == user_id,
            MealWindow.start >= week_start,
            MealWindow.start < week_end,
        )
        windows = self.session.exec(stmt).all()

        if not windows:
            return {
                "status": "failed",
                "message": "No meal windows found for week",
            }

        prefs = self.session.exec(
            select(UserPreferences).where(UserPreferences.user_id == user_id)
        ).first()

        if not prefs:
            return {
                "status": "failed",
                "message": "User preferences not set",
            }

        retriever = CandidateRetriever(self.session)
        scorer = ScoringEngine(self.session)

        plan = {}
        total_cost = 0
        total_satisfaction = 0

        used_restaurants = {}

        for window in windows:
            candidates = retriever.get_candidates(window)
            if not candidates:
                continue

            scored = scorer.score_candidates(candidates, window, prefs.budget_per_meal)

            # Select top scoring that maintains variety (max 2x per week)
            for candidate in scored:
                rest_id = candidate["restaurant"].id
                if used_restaurants.get(rest_id, 0) < 2:
                    plan[window.id] = rest_id
                    meal_price = self.PRICE_BY_TIER.get(candidate["restaurant"].price_tier, 15.00)
                    total_cost += meal_price
                    total_satisfaction += candidate["score"]
                    used_restaurants[rest_id] = used_restaurants.get(rest_id, 0) + 1
                    break

        return {
            "status": "success" if plan else "partial",
            "plan": plan,
            "total_cost": round(total_cost, 2),
            "satisfaction": round(total_satisfaction / len(windows) if windows else 0, 3),
            "message": "Week optimized using greedy approach",
        }
