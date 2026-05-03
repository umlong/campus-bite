"""
Favorites and ratings service for restaurants and recipes.
"""
from datetime import datetime
from sqlmodel import Session, select, func
from backend.models import Favorite, Review, Restaurant


class FavoritesService:
    """Manage user favorites and ratings."""

    def __init__(self, session: Session):
        self.session = session

    def add_favorite(self, user_id: int, entity_id: int, entity_type: str) -> dict:
        """Add restaurant or recipe to favorites."""
        if entity_type not in ["restaurant", "recipe"]:
            raise ValueError("entity_type must be 'restaurant' or 'recipe'")

        # Check if already favorited
        existing = self.session.exec(
            select(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.entity_id == entity_id,
                Favorite.entity_type == entity_type,
            )
        ).first()

        if existing:
            return {"status": "already_favorited", "id": existing.id}

        # Add favorite
        favorite = Favorite(
            user_id=user_id,
            entity_id=entity_id,
            entity_type=entity_type,
        )
        self.session.add(favorite)
        self.session.commit()

        return {"status": "added", "id": favorite.id}

    def remove_favorite(self, user_id: int, entity_id: int, entity_type: str) -> dict:
        """Remove from favorites."""
        favorite = self.session.exec(
            select(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.entity_id == entity_id,
                Favorite.entity_type == entity_type,
            )
        ).first()

        if not favorite:
            return {"status": "not_found"}

        self.session.delete(favorite)
        self.session.commit()

        return {"status": "removed"}

    def get_user_favorites(self, user_id: int, entity_type: str = None) -> list:
        """Get user's favorites."""
        stmt = select(Favorite).where(Favorite.user_id == user_id)

        if entity_type:
            stmt = stmt.where(Favorite.entity_type == entity_type)

        favorites = self.session.exec(stmt.order_by(Favorite.created_at.desc())).all()

        return [
            {
                "id": f.id,
                "entity_id": f.entity_id,
                "entity_type": f.entity_type,
                "created_at": f.created_at.isoformat(),
            }
            for f in favorites
        ]

    def is_favorited(self, user_id: int, entity_id: int, entity_type: str) -> bool:
        """Check if item is favorited."""
        favorite = self.session.exec(
            select(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.entity_id == entity_id,
                Favorite.entity_type == entity_type,
            )
        ).first()

        return favorite is not None

    def add_review(self, user_id: int, restaurant_id: int, rating: int, comment: str = "") -> dict:
        """Add or update review for restaurant."""
        if not 1 <= rating <= 5:
            raise ValueError("Rating must be between 1 and 5")

        # Check if review exists
        existing = self.session.exec(
            select(Review).where(
                Review.user_id == user_id,
                Review.restaurant_id == restaurant_id,
            )
        ).first()

        if existing:
            existing.rating = rating
            existing.comment = comment
            existing.created_at = datetime.utcnow()
        else:
            review = Review(
                user_id=user_id,
                restaurant_id=restaurant_id,
                rating=rating,
                comment=comment,
            )
            self.session.add(review)

        self.session.commit()

        return {"status": "saved", "rating": rating}

    def get_restaurant_reviews(self, restaurant_id: int) -> dict:
        """Get all reviews for restaurant."""
        reviews = self.session.exec(
            select(Review).where(Review.restaurant_id == restaurant_id)
        ).all()

        if not reviews:
            return {
                "restaurant_id": restaurant_id,
                "average_rating": None,
                "review_count": 0,
                "reviews": [],
            }

        ratings = [r.rating for r in reviews]
        avg_rating = sum(ratings) / len(ratings)

        return {
            "restaurant_id": restaurant_id,
            "average_rating": round(avg_rating, 2),
            "review_count": len(reviews),
            "reviews": [
                {
                    "id": r.id,
                    "user_id": r.user_id,
                    "rating": r.rating,
                    "comment": r.comment,
                    "created_at": r.created_at.isoformat(),
                }
                for r in sorted(reviews, key=lambda r: r.created_at, reverse=True)
            ],
        }

    def get_user_review(self, user_id: int, restaurant_id: int) -> dict:
        """Get user's review for restaurant."""
        review = self.session.exec(
            select(Review).where(
                Review.user_id == user_id,
                Review.restaurant_id == restaurant_id,
            )
        ).first()

        if not review:
            return None

        return {
            "id": review.id,
            "rating": review.rating,
            "comment": review.comment,
            "created_at": review.created_at.isoformat(),
        }
