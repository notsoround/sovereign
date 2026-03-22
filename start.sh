#!/bin/bash
# Sovereign - Quick Start Script

echo "👑 SOVEREIGN - AI Voice Command Center"
echo "======================================"
echo ""

# Check if in correct directory
if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo "❌ Error: Please run this script from the Sovereign directory"
    exit 1
fi

echo "🚀 Starting Sovereign..."
echo ""

# Start backend
echo "📡 Starting backend server on port 3847..."
cd backend
python3 server.py &
BACKEND_PID=$!
cd ..

# Wait a moment for backend to start
sleep 3

# Start frontend
echo "🎨 Starting frontend..."
cd frontend
npm start &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Sovereign is running!"
echo ""
echo "📍 Backend API: http://localhost:3847"
echo "🌐 Frontend UI: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Wait for Ctrl+C
trap "echo ''; echo '👋 Shutting down Sovereign...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT

# Keep script running
wait
