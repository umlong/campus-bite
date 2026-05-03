from datetime import datetime
from datetime import date as DateType
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    preferences: Optional["UserPreferences"] = Relationship(back_populates="user")
    events: List["Event"] = Relationship(back_populates="user")
    meal_windows: List["MealWindow"] = Relationship(back_populates="user")
    plans: List["Plan"] = Relationship(back_populates="user")
    recipe_variants: List["RecipeVariant"] = Relationship(back_populates="user")
    visits: List["Visit"] = Relationship(back_populates="user")
    analytics: Optional["UserAnalytics"] = Relationship(back_populates="user")
    daily_stats: List["DailyStats"] = Relationship(back_populates="user")
    favorites: List["Favorite"] = Relationship(back_populates="user")
    reviews: List["Review"] = Relationship(back_populates="user")
    nutrition_goals: Optional["UserNutritionGoals"] = Relationship(back_populates="user")
    nutrition_tracking: List["DailyNutrition"] = Relationship(back_populates="user")
    notifications: List["Notification"] = Relationship(back_populates="user")
    personalization_settings: Optional["UserPreference"] = Relationship(back_populates="user")
    shared_plans: List["SharedMealPlan"] = Relationship(back_populates="creator")
    created_groups: List["MealGroup"] = Relationship(back_populates="creator")
    budget_forecasts: List["BudgetForecast"] = Relationship(back_populates="user")
    monthly_goals: List["MonthlyDietaryGoals"] = Relationship(back_populates="user")
    meal_history: List["MealHistory"] = Relationship(back_populates="user")
    saved_weeks: List["SavedWeek"] = Relationship(back_populates="user")
    saved_shopping_lists: List["SavedShoppingList"] = Relationship(back_populates="user")
    recommendation_feedback: List["RecommendationFeedback"] = Relationship(back_populates="user")


class UserPreferences(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    timezone: str = "America/Detroit"
    budget_per_meal: float = 15.0
    diet: str = "omnivore"  # omnivore, vegetarian, vegan
    allergens: str = ""  # comma-separated
    max_walk_minutes: int = 15
    has_kitchen: bool = True
    home_lat: Optional[float] = None
    home_lng: Optional[float] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="preferences")


class BuildingGeocode(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)
    name: str
    lat: float
    lng: float


class Event(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    summary: str
    start: datetime = Field(index=True)
    end: datetime
    location: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="events")


class MealWindow(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    week_start: DateType
    start: datetime = Field(index=True)
    end: datetime
    origin_lat: Optional[float] = None
    origin_lng: Optional[float] = None
    destination_lat: Optional[float] = None
    destination_lng: Optional[float] = None
    available_minutes: int
    can_cook: bool = False
    can_pack: bool = False
    can_pickup: bool = False
    can_dine_in: bool = False
    selected_restaurant_id: Optional[int] = Field(default=None, foreign_key="restaurant.id")
    is_self_prep: bool = False
    self_prep_name: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="meal_windows")
    plan_slots: List["PlanSlot"] = Relationship(back_populates="meal_window")


class Plan(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    week_start: DateType
    total_cost: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="plans")
    slots: List["PlanSlot"] = Relationship(back_populates="plan")


class PlanSlot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="plan.id")
    meal_window_id: int = Field(foreign_key="mealwindow.id")
    choice_type: str  # cook, pack, pickup, dine_in, restaurant
    choice_id: Optional[int] = None  # restaurant_id or recipe_id
    cost: float = 0.0

    plan: Optional[Plan] = Relationship(back_populates="slots")
    meal_window: Optional[MealWindow] = Relationship(back_populates="plan_slots")


class Restaurant(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    lat: float = Field(index=True)
    lng: float = Field(index=True)
    categories: str = ""
    cuisine: str = ""
    hours: Optional[str] = None
    price_tier: int = 2  # 1-4
    rating: Optional[float] = None
    rating_count: Optional[int] = None
    source: str = "campus"  # campus or off_campus
    allergens: str = ""  # comma-separated
    vegetarian: bool = False
    vegan: bool = False
    nutrition_source: str = ""  # manual, api, estimated
    menu_items: str = "[]"  # JSON array of menu item names

    reviews: List["Review"] = Relationship(back_populates="restaurant")
    accessibility: Optional["RestaurantAccessibility"] = Relationship(back_populates="restaurant")


class Recipe(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    prep_minutes: int
    cook_minutes: int
    cost_per_serving: float
    servings: int
    macros: Optional[str] = None  # JSON: {calories, protein, fat, carbs}
    ingredients_json: str = ""  # JSON: {ingredient_id: quantity_g}
    diet: str = "omnivore"  # omnivore, vegetarian, vegan
    allergens: str = ""  # comma-separated
    created_at: datetime = Field(default_factory=datetime.utcnow)

    variants: List["RecipeVariant"] = Relationship(back_populates="base_recipe")
    ingredients: List["RecipeIngredient"] = Relationship(back_populates="recipe")


class Visit(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    restaurant_id: int = Field(foreign_key="restaurant.id")
    visited_at: datetime = Field(default_factory=datetime.utcnow)
    feedback: Optional[str] = None  # thumbs_up, thumbs_down

    user: Optional[User] = Relationship(back_populates="visits")


class Ingredient(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    calories: float  # per 100g
    protein_g: float
    fat_g: float
    carbs_g: float
    allergens: str = ""  # comma-separated
    category: str = "other"  # produce, dairy, meat, pantry, spices, other
    created_at: datetime = Field(default_factory=datetime.utcnow)

    recipe_ingredients: List["RecipeIngredient"] = Relationship(back_populates="ingredient")
    prices: List["IngredientPrice"] = Relationship(back_populates="ingredient")


class RecipeIngredient(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    recipe_id: int = Field(foreign_key="recipe.id", index=True)
    ingredient_id: int = Field(foreign_key="ingredient.id", index=True)
    quantity_g: float  # quantity in grams

    recipe: Optional[Recipe] = Relationship(back_populates="ingredients")
    ingredient: Optional[Ingredient] = Relationship(back_populates="recipe_ingredients")


class DiningHallMenu(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    dining_hall: str = Field(index=True)  # "North Quad", "South Quad", etc
    date: DateType
    meal_type: str  # breakfast, lunch, dinner
    items: str  # JSON array: [{name, category, allergens}]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_scraped: datetime = Field(default_factory=datetime.utcnow)


class IngredientPrice(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ingredient_id: int = Field(foreign_key="ingredient.id", index=True)
    store: str  # Kroger, Whole Foods, Local Coop, etc
    price_per_unit: float
    unit: str  # lb, oz, count, bunch, etc
    url: Optional[str] = None  # Link to product page
    last_updated: datetime = Field(default_factory=datetime.utcnow)

    ingredient: Optional[Ingredient] = Relationship(back_populates="prices")


class RecipeVariant(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    base_recipe_id: int = Field(foreign_key="recipe.id")
    name: str  # e.g. "Grilled Chicken & Rice - Extra Spicy"
    servings: int
    prep_minutes: int
    cook_minutes: int
    cost_per_serving: float
    ingredients_json: str  # JSON: {ingredient_id: quantity_g}
    macros: Optional[str] = None  # JSON: {calories, protein, fat, carbs}
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="recipe_variants")
    base_recipe: Optional[Recipe] = Relationship(back_populates="variants")


# Feature 1: Analytics
class UserAnalytics(SQLModel, table=True):
    """Aggregate analytics for user."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True, index=True)
    total_spent: float = 0.0
    meals_count: int = 0
    avg_cost_per_meal: float = 0.0
    favorite_cuisine: Optional[str] = None
    total_calories: int = 0
    total_prep_time_minutes: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="analytics")


class DailyStats(SQLModel, table=True):
    """Daily tracking stats."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    date: DateType = Field(index=True)
    meals_count: int = 0
    total_cost: float = 0.0
    total_calories: int = 0
    total_protein_g: float = 0.0
    total_fat_g: float = 0.0
    total_carbs_g: float = 0.0

    user: Optional[User] = Relationship(back_populates="daily_stats")


# Feature 2: Favorites & Ratings
class Favorite(SQLModel, table=True):
    """User favorites (restaurants or recipes)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    entity_id: int  # restaurant_id or recipe_id
    entity_type: str  # "restaurant" or "recipe"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="favorites")


class Review(SQLModel, table=True):
    """User reviews for restaurants."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", index=True)
    rating: int  # 1-5 stars
    comment: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="reviews")
    restaurant: Optional[Restaurant] = Relationship(back_populates="reviews")


# Feature 3: Nutrition Goals Tracker
class UserNutritionGoals(SQLModel, table=True):
    """Daily nutrition targets for user."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True, index=True)
    daily_calories: int = 2000
    daily_protein_g: float = 50.0
    daily_fat_g: float = 65.0
    daily_carbs_g: float = 300.0
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="nutrition_goals")


class DailyNutrition(SQLModel, table=True):
    """Daily nutrition tracking."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    date: DateType = Field(index=True)
    calories: int = 0
    protein_g: float = 0.0
    fat_g: float = 0.0
    carbs_g: float = 0.0
    meals_count: int = 0

    user: Optional[User] = Relationship(back_populates="nutrition_tracking")


# Feature 5: Real-time Notifications
class Notification(SQLModel, table=True):
    """User notifications."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    type: str  # "recommendation", "budget_alert", "nutrition", "social"
    title: str
    message: str
    data: Optional[str] = None  # JSON: {entity_id, entity_type, etc}
    read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="notifications")


# Feature 6: Personalization Engine
class UserPreference(SQLModel, table=True):
    """User personalization settings."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True, index=True)
    # Recommendation weights (sum to 1.0)
    weight_time: float = 0.20
    weight_travel: float = 0.15
    weight_price: float = 0.18
    weight_novelty: float = 0.17
    weight_quality: float = 0.15
    weight_nutrition: float = 0.15
    # Preferences
    prefer_new_places: bool = True
    prefer_highly_rated: bool = True
    cuisine_bias: Optional[str] = None  # preferred cuisine
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="personalization_settings")


# Feature 7: Social Sharing
class SharedMealPlan(SQLModel, table=True):
    """Shared meal plans between users."""
    id: Optional[int] = Field(default=None, primary_key=True)
    creator_id: int = Field(foreign_key="user.id", index=True)
    share_code: str = Field(unique=True, index=True)  # Short code for sharing
    title: str
    week_start: DateType
    plan_json: str  # JSON: {window_id: restaurant_id, ...}
    description: Optional[str] = None
    public: bool = False  # can anyone access
    views: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    creator: Optional[User] = Relationship(back_populates="shared_plans")


class MealGroup(SQLModel, table=True):
    """Group meals coordination."""
    id: Optional[int] = Field(default=None, primary_key=True)
    creator_id: int = Field(foreign_key="user.id")
    name: str
    description: Optional[str] = None
    members_json: str  # JSON: [user_id, ...]
    target_restaurant_id: Optional[int] = Field(foreign_key="restaurant.id")
    date: DateType
    time: Optional[str] = None
    max_members: int = 10
    created_at: datetime = Field(default_factory=datetime.utcnow)

    creator: Optional[User] = Relationship(back_populates="created_groups")


# Feature 8: Budget Forecasting
class BudgetForecast(SQLModel, table=True):
    """Monthly budget forecasts."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    year_month: str  # "2026-03"
    predicted_spend: float  # ML prediction
    actual_spend: float = 0.0
    budget_goal: float  # user's target
    confidence: float  # 0-1 prediction confidence
    trend: str  # "increasing", "stable", "decreasing"
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="budget_forecasts")


# Feature 9: Dietary Goals Monthly
class MonthlyDietaryGoals(SQLModel, table=True):
    """Monthly nutrition targets."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    year_month: str  # "2026-03"
    target_meals: int = 60  # meals per month
    target_total_calories: int = 120000  # 60 meals * 2000 cal
    target_total_protein_g: float = 3000
    actual_meals: int = 0
    actual_calories: int = 0
    actual_protein_g: float = 0.0
    progress_percentage: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="monthly_goals")


# Feature 10: Meal History & Replay
class MealHistory(SQLModel, table=True):
    """Historical meal selections."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    restaurant_id: Optional[int] = Field(foreign_key="restaurant.id")
    recipe_id: Optional[int] = Field(foreign_key="recipe.id")
    date: DateType = Field(index=True)
    cost: float
    rating: Optional[int] = None  # 1-5, user's rating after eating
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="meal_history")


class SavedWeek(SQLModel, table=True):
    """Saved meal weeks for quick reuse."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    name: str  # "Beach Week", "Busy Week", etc
    plan_json: str  # JSON: {window_id: restaurant_id, ...}
    week_start: DateType
    replayed_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="saved_weeks")


class SavedShoppingList(SQLModel, table=True):
    """User's saved shopping lists."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    name: str
    recipe_ids: str  # JSON: [1, 2, 3]
    servings_map: str  # JSON: {1: 2, 2: 1, 3: 3}
    shopping_list_data: str  # JSON: full response from ShoppingListGenerator
    total_cost: float
    best_store: str
    reused_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used: Optional[datetime] = None

    user: Optional[User] = Relationship(back_populates="saved_shopping_lists")


# Feature 11: Restaurant Accessibility Info
class RestaurantAccessibility(SQLModel, table=True):
    """Detailed restaurant accessibility information."""
    id: Optional[int] = Field(default=None, primary_key=True)
    restaurant_id: int = Field(foreign_key="restaurant.id", unique=True, index=True)
    # Allergen details
    common_allergens: str = ""  # comma-separated top allergens
    prep_clean: bool = True  # clean prep procedures
    allergen_warning: Optional[str] = None
    # Accessibility
    wheelchair_accessible: bool = False
    parking: bool = False
    public_transport: bool = False
    outdoor_seating: bool = False
    indoor_seating: bool = False
    # Dietary options
    vegan_options_count: int = 0
    vegetarian_options_count: int = 0
    gluten_free_options_count: int = 0
    # Hours
    hours_json: Optional[str] = None  # {day: "9am-10pm"}
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    restaurant: Optional[Restaurant] = Relationship(back_populates="accessibility")


# Feature 12: Recommendation Customization
class RecommendationFeedback(SQLModel, table=True):
    """User feedback on recommendations."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    recommendation_id: str  # unique ID of recommendation shown
    liked: bool  # thumbs up/down
    reason: Optional[str] = None  # "too expensive", "too long", etc
    visited: bool = False  # did they actually visit
    rating: Optional[int] = None  # 1-5 after visiting
    created_at: datetime = Field(default_factory=datetime.utcnow)

    user: Optional[User] = Relationship(back_populates="recommendation_feedback")
