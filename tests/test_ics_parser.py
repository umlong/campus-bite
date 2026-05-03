import pytest
from datetime import datetime
from backend.services.ics_parser import parse_ics_file


def test_parse_basic_event():
    """Test parsing a basic ICS event."""
    ics_content = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//EN
BEGIN:VEVENT
UID:test-001@test.local
DTSTART:20260327T080000Z
DTEND:20260327T090000Z
SUMMARY:Test Event
END:VEVENT
END:VCALENDAR"""

    events = parse_ics_file(ics_content)
    assert len(events) == 1
    assert events[0]["summary"] == "Test Event"
    assert events[0]["location"] is None


def test_parse_event_with_location():
    """Test parsing ICS with location."""
    ics_content = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//EN
BEGIN:VEVENT
UID:test-002@test.local
DTSTART:20260327T100000Z
DTEND:20260327T110000Z
SUMMARY:Class
LOCATION:CHEM
END:VEVENT
END:VCALENDAR"""

    events = parse_ics_file(ics_content)
    assert len(events) == 1
    assert events[0]["location"] == "CHEM"


def test_parse_multiple_events():
    """Test parsing multiple events."""
    ics_content = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//EN
BEGIN:VEVENT
UID:test-001@test.local
DTSTART:20260327T080000Z
DTEND:20260327T090000Z
SUMMARY:Event 1
END:VEVENT
BEGIN:VEVENT
UID:test-002@test.local
DTSTART:20260327T100000Z
DTEND:20260327T110000Z
SUMMARY:Event 2
END:VEVENT
END:VCALENDAR"""

    events = parse_ics_file(ics_content)
    assert len(events) == 2
    assert events[0]["summary"] == "Event 1"
    assert events[1]["summary"] == "Event 2"


def test_parse_event_with_date_only():
    """Test parsing all-day events."""
    ics_content = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//EN
BEGIN:VEVENT
UID:test-003@test.local
DTSTART;VALUE=DATE:20260327
DTEND;VALUE=DATE:20260328
SUMMARY:All Day Event
END:VEVENT
END:VCALENDAR"""

    events = parse_ics_file(ics_content)
    assert len(events) == 1
    assert events[0]["summary"] == "All Day Event"
    # Should convert to datetime
    assert isinstance(events[0]["start"], datetime)
