@echo off
REM Campus Bites - Quick Start Script for Windows

echo Campus Bites - Calendar-Aware Meal Planner
echo.
echo Features:
echo   - AI-powered meal recommendations
echo   - Calendar-integrated meal windows
echo   - Sophisticated muted design (warm monochromatic palette)
echo   - Card-based responsive UI
echo   - WebSocket real-time updates
echo.

REM Check if database exists
if not exist "campus_bites.db" (
  echo Initializing database...
  python seed_data.py
)

REM Start backend
echo Starting backend API on http://127.0.0.1:8000...
start cmd /k python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

REM Wait a moment for backend to start
timeout /t 2

REM Start frontend
echo Starting frontend on http://127.0.0.1:5173...
echo.
echo When ready, open: http://127.0.0.1:5173
echo Test user: demo@example.com / password
echo.
cd frontend
npm run dev
