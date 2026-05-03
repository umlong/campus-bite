from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlmodel import Session, select
from datetime import datetime
from io import StringIO

from backend.database import get_session
from backend.models import User, Event, BuildingGeocode
from backend.security import get_current_user
from backend.services.ics_parser import parse_ics_file
from backend.services.geocoder import resolve_building_location

router = APIRouter()


@router.post("/upload-ics")
async def upload_ics(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".ics"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an ICS file (.ics extension)",
        )

    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is empty",
            )

        ics_text = contents.decode("utf-8")

        # Parse ICS file
        events = parse_ics_file(ics_text)

        if not events:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid events found in ICS file",
            )

        # Clear existing events for this user
        session.query(Event).filter(Event.user_id == current_user.id).delete()

        # Store events
        unresolved_locations = []
        for event_data in events:
            # Try to resolve location
            location_lat, location_lng = None, None
            if event_data.get("location"):
                location_lat, location_lng = resolve_building_location(
                    event_data["location"], session
                )
                if location_lat is None:
                    unresolved_locations.append(event_data.get("location"))

            db_event = Event(
                user_id=current_user.id,
                summary=event_data["summary"],
                start=event_data["start"],
                end=event_data["end"],
                location=event_data.get("location"),
                location_lat=location_lat,
                location_lng=location_lng,
            )
            session.add(db_event)

        session.commit()

        response = {
            "status": "success",
            "message": f"Imported {len(events)} events",
            "count": len(events),
        }

        # Warn if some locations weren't found
        if unresolved_locations:
            response["warnings"] = {
                "unresolved_locations": list(set(unresolved_locations)),
                "message": f"Could not locate {len(set(unresolved_locations))} building(s). Using home location instead."
            }

        return response
    except HTTPException:
        raise
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File encoding error. Please ensure file is UTF-8 encoded.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse ICS file: {str(e)}",
        )


@router.get("/")
async def list_events(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    events = session.exec(
        select(Event).where(Event.user_id == current_user.id).order_by(Event.start)
    ).all()
    return events


@router.delete("/clear-all", response_model=dict)
async def delete_all_events(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    deleted_count = session.query(Event).filter(Event.user_id == current_user.id).delete()
    session.commit()
    return {"status": "success", "deleted": deleted_count}


@router.delete("/{event_id}")
async def delete_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    event = session.exec(
        select(Event).where(
            Event.id == event_id, Event.user_id == current_user.id
        )
    ).first()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    session.delete(event)
    session.commit()
    return {"status": "deleted"}
