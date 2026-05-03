"""
Real-time notifications service.
"""
from datetime import datetime, timedelta
from sqlmodel import Session, select
from backend.models import Notification, User


class NotificationService:
    """Manage user notifications."""

    def __init__(self, session: Session):
        self.session = session

    def send_notification(
        self,
        user_id: int,
        notification_type: str,
        title: str,
        message: str,
        data: dict = None,
    ) -> dict:
        """Send notification to user."""
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            title=title,
            message=message,
            data=str(data) if data else None,
        )
        self.session.add(notification)
        self.session.commit()

        return {
            "status": "sent",
            "notification_id": notification.id,
            "created_at": notification.created_at.isoformat(),
        }

    def get_unread_notifications(self, user_id: int) -> list:
        """Get unread notifications."""
        stmt = select(Notification).where(
            Notification.user_id == user_id,
            Notification.read == False,
        ).order_by(Notification.created_at.desc())

        notifications = self.session.exec(stmt).all()

        return [
            {
                "id": n.id,
                "type": n.type,
                "title": n.title,
                "message": n.message,
                "data": n.data,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifications
        ]

    def get_all_notifications(self, user_id: int, limit: int = 20) -> list:
        """Get recent notifications."""
        stmt = select(Notification).where(
            Notification.user_id == user_id
        ).order_by(Notification.created_at.desc()).limit(limit)

        notifications = self.session.exec(stmt).all()

        return [
            {
                "id": n.id,
                "type": n.type,
                "title": n.title,
                "message": n.message,
                "read": n.read,
                "created_at": n.created_at.isoformat(),
            }
            for n in notifications
        ]

    def mark_as_read(self, notification_id: int) -> dict:
        """Mark notification as read."""
        notification = self.session.get(Notification, notification_id)

        if not notification:
            return {"status": "not_found"}

        notification.read = True
        self.session.commit()

        return {"status": "marked_read"}

    def mark_all_as_read(self, user_id: int) -> dict:
        """Mark all notifications as read."""
        stmt = select(Notification).where(
            Notification.user_id == user_id,
            Notification.read == False,
        )

        notifications = self.session.exec(stmt).all()

        for notif in notifications:
            notif.read = True

        self.session.commit()

        return {"status": "all_marked_read", "count": len(notifications)}

    def delete_notification(self, notification_id: int) -> dict:
        """Delete notification."""
        notification = self.session.get(Notification, notification_id)

        if not notification:
            return {"status": "not_found"}

        self.session.delete(notification)
        self.session.commit()

        return {"status": "deleted"}

    def trigger_recommendation_notification(self, user_id: int, restaurant_name: str, reason: str) -> None:
        """Send notification about new recommendation."""
        self.send_notification(
            user_id,
            "recommendation",
            "🍽️ New Recommendation",
            f"Check out {restaurant_name}! {reason}",
            {"type": "recommendation"},
        )

    def trigger_budget_alert(self, user_id: int, spent: float, budget: float) -> None:
        """Send budget alert notification."""
        percentage = (spent / budget * 100) if budget else 0

        self.send_notification(
            user_id,
            "budget_alert",
            "💰 Budget Alert",
            f"You've spent ${spent:.2f} of ${budget:.2f} ({percentage:.0f}%)",
            {"spent": spent, "budget": budget},
        )

    def trigger_nutrition_milestone(self, user_id: int, macro: str, percentage: int) -> None:
        """Send nutrition milestone notification."""
        emojis = {"protein": "💪", "calories": "🔥", "carbs": "🌾", "fat": "🥑"}
        emoji = emojis.get(macro, "📊")

        self.send_notification(
            user_id,
            "nutrition",
            f"{emoji} Nutrition Milestone",
            f"You've reached {percentage}% of your {macro} goal!",
            {"macro": macro, "percentage": percentage},
        )
