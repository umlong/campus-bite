from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.database import create_db_and_tables
from backend.routers import auth, preferences, events, windows, recommendations, websocket_handler, recipes, favorites, shopping_lists

# Create tables immediately
try:
    create_db_and_tables()
except Exception as e:
    print(f"Warning: Could not create tables: {e}")

app = FastAPI(
    title="Campus Bites API",
    description="Calendar-aware meal planner for college students",
    version="0.1.0",
)

# Add cache-busting middleware
from fastapi.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware

class NoCacheMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

app.add_middleware(NoCacheMiddleware)

# Add CORS middleware (must be before routes)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(preferences.router, prefix="/api/preferences", tags=["preferences"])
app.include_router(events.router, prefix="/api/events", tags=["events"])
app.include_router(windows.router, prefix="/api/windows", tags=["windows"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["recommendations"])
app.include_router(recipes.router, prefix="/api/recipes", tags=["recipes"])
app.include_router(favorites.router, prefix="/api/favorites", tags=["favorites"])
app.include_router(shopping_lists.router, prefix="/api/shopping-lists", tags=["shopping-lists"])
app.include_router(websocket_handler.router, tags=["websocket"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}
