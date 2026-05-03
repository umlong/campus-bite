from datetime import datetime, timedelta
from typing import List, Optional
from icalendar import Calendar, Event as ICalEvent
from backend.models import Plan, PlanSlot, MealWindow, Restaurant


def generate_plan_ics(
    plan: Plan, plan_slots: List[PlanSlot], session
) -> str:
    """
    Generate ICS file content for a meal plan.
    Each chosen meal becomes an event in the calendar.
    """
    cal = Calendar()
    cal.add("prodid", "-//Campus Bites//EN")
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("method", "PUBLISH")

    for slot in plan_slots:
        # Get the meal window details
        from backend.models import select
        from sqlmodel import select as sql_select

        window = session.exec(
            sql_select(MealWindow).where(MealWindow.id == slot.meal_window_id)
        ).first()

        if not window:
            continue

        # Get restaurant details if applicable
        restaurant_name = "Meal"
        if slot.choice_type == "restaurant" and slot.choice_id:
            restaurant = session.exec(
                sql_select(Restaurant).where(Restaurant.id == slot.choice_id)
            ).first()
            if restaurant:
                restaurant_name = restaurant.name

        # Create event
        event = ICalEvent()
        event.add("uid", f"campusbites-{slot.id}@campusbites.local")
        event.add("dtstamp", datetime.utcnow())
        event.add("dtstart", window.start)
        event.add("dtend", window.end)
        event.add("summary", f"Meal: {restaurant_name}")
        event.add("description", f"Type: {slot.choice_type}\nCost: ${slot.cost:.2f}")

        # Add location if available
        if window.destination_lat and window.destination_lng:
            event.add(
                "location",
                f"{window.destination_lat},{window.destination_lng}"
            )

        cal.add_component(event)

    return cal.to_ical().decode("utf-8")


def generate_prep_schedule_ics(
    prep_blocks: List[dict],
) -> str:
    """
    Generate ICS file for meal prep schedule.
    prep_blocks: list of {name, start, end}
    """
    cal = Calendar()
    cal.add("prodid", "-//Campus Bites Prep//EN")
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")

    for i, block in enumerate(prep_blocks):
        event = ICalEvent()
        event.add("uid", f"campusbites-prep-{i}@campusbites.local")
        event.add("dtstamp", datetime.utcnow())
        event.add("dtstart", block["start"])
        event.add("dtend", block["end"])
        event.add("summary", f"Meal Prep: {block['name']}")
        event.add("description", "Prepare meals for upcoming windows")

        cal.add_component(event)

    return cal.to_ical().decode("utf-8")
