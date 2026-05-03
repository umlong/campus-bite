#!/bin/bash

# Campus Bites - Quick Start Script

echo "Campus Bites - Calendar-Aware Meal Planner"
echo "=========================================="
echo ""
echo "Features:"
echo "  • AI-powered meal recommendations"
echo "  • Calendar-integrated meal windows"
echo "  • Sophisticated muted design (warm monochromatic palette)"
echo "  • Card-based responsive UI"
echo "  • WebSocket real-time updates"
echo ""

# Check if database exists, seed if not
if [ ! -f "campus_bites.db" ]; then
  echo "Initializing database..."
  python seed_data.py
fi

# Start backend in background
echo "Starting backend API on http://127.0.0.1:8000..."
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# Start frontend
echo "Starting frontend on http://127.0.0.1:5173..."
echo ""
echo "When ready, open: http://127.0.0.1:5173"
echo "Test user: demo@example.com / password"
echo ""
cd frontend
npm run dev
