from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlmodel import Session, select
import json
import asyncio
from datetime import datetime
from typing import Dict, Tuple, Optional

from backend.database import get_session
from backend.models import User, MealWindow, UserPreferences
from backend.security import get_current_user
from backend.services.candidate_retrieval import CandidateRetriever
from backend.services.scoring import ScoringEngine

router = APIRouter()

# Store active connections
active_connections: dict[int, list[WebSocket]] = {}

# Debounce tracking: window_id -> (task, timestamp)
pending_updates: Dict[int, Tuple[asyncio.Task, datetime]] = {}
DEBOUNCE_MS = 2000  # 2 second batching window


@router.websocket("/ws/recommendations/{window_id}")
async def websocket_recommendations(
    websocket: WebSocket,
    window_id: int,
    session: Session = Depends(get_session),
):
    """WebSocket endpoint for live recommendation updates with debouncing."""
    user_id = None
    try:
        await websocket.accept()

        # Get token from query
        token = websocket.query_params.get("token")
        if not token:
            await websocket.send_json({"error": "No auth token"})
            await websocket.close()
            return

        # Verify window exists and get user_id
        meal_window = session.exec(
            select(MealWindow).where(MealWindow.id == window_id)
        ).first()

        if not meal_window:
            await websocket.send_json({"error": "Window not found"})
            await websocket.close()
            return

        user_id = meal_window.user_id

        # Store connection by user_id
        if user_id not in active_connections:
            active_connections[user_id] = []
        active_connections[user_id].append(websocket)

        # Send initial data
        await send_recommendations(websocket, window_id, session)

        # Listen for updates
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
            except (json.JSONDecodeError, TypeError):
                await websocket.send_json({"error": "Invalid JSON"})
                continue

            if message.get("type") == "update":
                # Queue debounced update instead of sending immediately
                await queue_recommendation_update(window_id, user_id, session)

    except WebSocketDisconnect:
        # Clean up
        if user_id is not None and user_id in active_connections:
            try:
                active_connections[user_id].remove(websocket)
            except ValueError:
                pass
    except Exception as e:
        print(f"WebSocket error: {e}")
        try:
            await websocket.close()
        except Exception:
            pass


async def send_recommendations(websocket: WebSocket, window_id: int, session: Session):
    """Send ranked recommendations to WebSocket client."""
    try:
        meal_window = session.exec(
            select(MealWindow).where(MealWindow.id == window_id)
        ).first()

        if not meal_window:
            await websocket.send_json({"error": "Window not found"})
            return

        # Get preferences
        prefs = session.exec(
            select(UserPreferences).where(UserPreferences.user_id == meal_window.user_id)
        ).first()

        if not prefs:
            await websocket.send_json({"error": "Preferences not set"})
            return

        # Get candidates and score
        retriever = CandidateRetriever(session)
        candidates = retriever.get_candidates(
            meal_window,
            max_walk_minutes=prefs.max_walk_minutes,
        )
        candidates = retriever.filter_by_time_pressure(candidates, meal_window)

        scorer = ScoringEngine(session)
        scored = scorer.score_candidates(
            candidates,
            meal_window,
            budget_per_meal=prefs.budget_per_meal,
        )

        # Format response
        recommendations = []
        for item in scored:
            r = item["restaurant"]
            recommendations.append({
                "id": r.id,
                "name": r.name,
                "score": item["score"],
                "reason": item["reason"],
                "walk_minutes": item["walk_minutes"],
            })

        await websocket.send_json({
            "type": "recommendations",
            "data": recommendations,
            "updated_at": str(__import__("datetime").datetime.utcnow()),
        })
    except Exception as e:
        await websocket.send_json({"error": str(e)})


async def queue_recommendation_update(window_id: int, user_id: int, session: Session):
    """Queue debounced recommendation update - only send if no update in last 2s."""
    global pending_updates

    # Cancel previous pending update for this window
    if window_id in pending_updates:
        task, _ = pending_updates[window_id]
        try:
            task.cancel()
        except Exception:
            pass

    # Schedule new update
    async def delayed_update():
        try:
            await asyncio.sleep(DEBOUNCE_MS / 1000.0)
            # Send update to all connections for this window/user
            await broadcast_recommendation_update(window_id, user_id, session)
        except asyncio.CancelledError:
            pass  # Update was cancelled, new one queued
        except Exception as e:
            print(f"Debounced update error: {e}")
        finally:
            # Clean up from tracking dict
            if window_id in pending_updates:
                del pending_updates[window_id]

    task = asyncio.create_task(delayed_update())
    pending_updates[window_id] = (task, datetime.utcnow())


async def broadcast_recommendation_update(window_id: int, user_id: int, session: Session):
    """Broadcast recommendation update to all connected clients for a window."""
    if user_id in active_connections:
        for connection in active_connections[user_id]:
            try:
                await send_recommendations(connection, window_id, session)
            except Exception as e:
                print(f"Broadcast error: {e}")


async def broadcast_update(user_id: int, message: dict):
    """Broadcast custom update to all connected clients for a user."""
    if user_id in active_connections:
        for connection in active_connections[user_id]:
            try:
                await connection.send_json(message)
            except Exception:
                pass
