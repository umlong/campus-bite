from icalendar import Calendar
from datetime import datetime
from typing import List, Dict, Any


def parse_ics_file(ics_content: str) -> List[Dict[str, Any]]:
    """Parse ICS file and extract events."""
    events = []
    cal = Calendar.from_ical(ics_content)

    for component in cal.walk():
        if component.name == "VEVENT":
            summary = str(component.get("summary", "Untitled"))
            start = component.get("dtstart")
            end = component.get("dtend")
            location = component.get("location")

            # Handle datetime objects
            if start:
                start_dt = start.dt if hasattr(start, "dt") else start
                if isinstance(start_dt, str):
                    start_dt = datetime.fromisoformat(start_dt)
                elif not isinstance(start_dt, datetime):
                    # Date object, convert to datetime at midnight
                    start_dt = datetime.combine(start_dt, datetime.min.time())
            else:
                continue

            if end:
                end_dt = end.dt if hasattr(end, "dt") else end
                if isinstance(end_dt, str):
                    end_dt = datetime.fromisoformat(end_dt)
                elif not isinstance(end_dt, datetime):
                    end_dt = datetime.combine(end_dt, datetime.min.time())
            else:
                end_dt = start_dt

            events.append(
                {
                    "summary": summary,
                    "start": start_dt,
                    "end": end_dt,
                    "location": str(location) if location else None,
                }
            )

    return events
