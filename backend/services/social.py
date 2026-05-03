"""
Social features - sharing meal plans and group meals.
"""
import random
import string
from datetime import datetime, timedelta, date
from sqlmodel import Session, select
from backend.models import SharedMealPlan, MealGroup


class SocialService:
    """Social sharing and group meal features."""

    def __init__(self, session: Session):
        self.session = session

    def _generate_share_code(self, length: int = 8) -> str:
        """Generate short share code."""
        chars = string.ascii_letters + string.digits
        return "".join(random.choice(chars) for _ in range(length))

    def share_meal_plan(
        self,
        user_id: int,
        title: str,
        week_start: date,
        plan_json: str,
        description: str = "",
        public: bool = False,
    ) -> dict:
        """Create shareable meal plan."""
        share_code = self._generate_share_code()

        plan = SharedMealPlan(
            creator_id=user_id,
            share_code=share_code,
            title=title,
            week_start=week_start,
            plan_json=plan_json,
            description=description,
            public=public,
        )
        self.session.add(plan)
        self.session.commit()

        return {
            "share_code": share_code,
            "url": f"/api/social/plans/{share_code}",
            "created_at": plan.created_at.isoformat(),
        }

    def get_shared_plan(self, share_code: str) -> dict:
        """Get shared meal plan."""
        plan = self.session.exec(
            select(SharedMealPlan).where(SharedMealPlan.share_code == share_code)
        ).first()

        if not plan:
            return {"status": "not_found"}

        # Increment view count
        plan.views += 1
        self.session.commit()

        return {
            "id": plan.id,
            "title": plan.title,
            "creator_id": plan.creator_id,
            "week_start": plan.week_start.isoformat(),
            "description": plan.description,
            "plan": plan.plan_json,
            "views": plan.views,
            "created_at": plan.created_at.isoformat(),
        }

    def get_user_shared_plans(self, user_id: int) -> list:
        """Get all plans user has shared."""
        stmt = select(SharedMealPlan).where(
            SharedMealPlan.creator_id == user_id
        ).order_by(SharedMealPlan.created_at.desc())

        plans = self.session.exec(stmt).all()

        return [
            {
                "id": p.id,
                "title": p.title,
                "share_code": p.share_code,
                "views": p.views,
                "week_start": p.week_start.isoformat(),
                "created_at": p.created_at.isoformat(),
            }
            for p in plans
        ]

    def create_meal_group(
        self,
        creator_id: int,
        name: str,
        target_restaurant_id: int,
        date_planned: date,
        time: str = None,
        max_members: int = 10,
        description: str = "",
    ) -> dict:
        """Create group meal event."""
        group = MealGroup(
            creator_id=creator_id,
            name=name,
            target_restaurant_id=target_restaurant_id,
            date=date_planned,
            time=time,
            max_members=max_members,
            description=description,
            members_json=str([creator_id]),  # Creator is first member
        )
        self.session.add(group)
        self.session.commit()

        return {
            "group_id": group.id,
            "name": name,
            "members_count": 1,
            "created_at": group.created_at.isoformat(),
        }

    def join_meal_group(self, group_id: int, user_id: int) -> dict:
        """Join an existing meal group."""
        group = self.session.get(MealGroup, group_id)

        if not group:
            return {"status": "not_found"}

        # Parse members
        import json
        try:
            members = json.loads(group.members_json) if group.members_json else []
        except:
            members = []

        if user_id in members:
            return {"status": "already_member"}

        if len(members) >= group.max_members:
            return {"status": "group_full"}

        members.append(user_id)
        group.members_json = json.dumps(members)
        self.session.commit()

        return {
            "status": "joined",
            "group_id": group_id,
            "members_count": len(members),
        }

    def leave_meal_group(self, group_id: int, user_id: int) -> dict:
        """Leave meal group."""
        group = self.session.get(MealGroup, group_id)

        if not group:
            return {"status": "not_found"}

        import json
        try:
            members = json.loads(group.members_json) if group.members_json else []
        except:
            members = []

        if user_id not in members:
            return {"status": "not_member"}

        members.remove(user_id)
        group.members_json = json.dumps(members)
        self.session.commit()

        return {"status": "left", "group_id": group_id}

    def get_meal_group(self, group_id: int) -> dict:
        """Get meal group details."""
        group = self.session.get(MealGroup, group_id)

        if not group:
            return {"status": "not_found"}

        import json
        try:
            members = json.loads(group.members_json) if group.members_json else []
        except:
            members = []

        return {
            "id": group.id,
            "name": group.name,
            "description": group.description,
            "restaurant_id": group.target_restaurant_id,
            "date": group.date.isoformat(),
            "time": group.time,
            "members": members,
            "members_count": len(members),
            "max_members": group.max_members,
            "spots_available": group.max_members - len(members),
            "created_at": group.created_at.isoformat(),
        }

    def get_upcoming_groups(self, user_id: int) -> list:
        """Get upcoming meal groups user is in."""
        today = date.today()

        stmt = select(MealGroup).where(MealGroup.date >= today)

        groups = self.session.exec(stmt).all()

        user_groups = []
        for group in groups:
            import json
            try:
                members = json.loads(group.members_json) if group.members_json else []
            except:
                members = []

            if user_id in members or group.creator_id == user_id:
                user_groups.append({
                    "id": group.id,
                    "name": group.name,
                    "date": group.date.isoformat(),
                    "time": group.time,
                    "members_count": len(members),
                    "max_members": group.max_members,
                })

        return sorted(user_groups, key=lambda x: x["date"])

    def get_public_groups(self, limit: int = 10) -> list:
        """Get all public meal groups."""
        today = date.today()

        stmt = select(MealGroup).where(
            MealGroup.date >= today
        ).order_by(MealGroup.date).limit(limit)

        groups = self.session.exec(stmt).all()

        result = []
        for group in groups:
            import json
            try:
                members = json.loads(group.members_json) if group.members_json else []
            except:
                members = []

            result.append({
                "id": group.id,
                "name": group.name,
                "creator_id": group.creator_id,
                "date": group.date.isoformat(),
                "time": group.time,
                "members_count": len(members),
                "max_members": group.max_members,
                "spots_available": group.max_members - len(members),
            })

        return result
