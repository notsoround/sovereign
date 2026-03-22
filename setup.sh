#!/bin/bash
# Sovereign - Setup Script

echo "👑 SOVEREIGN SETUP"
echo "==================="
echo ""

# Check if in correct directory
if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo "❌ Error: Please run this script from the Sovereign directory"
    exit 1
fi

echo "📦 Installing dependencies..."
echo ""

# Backend dependencies
echo "🐍 Installing Python dependencies..."
cd backend
pip3 install --break-system-packages -r requirements.txt
if [ $? -eq 0 ]; then
    echo "✅ Python dependencies installed"
else
    echo "❌ Failed to install Python dependencies"
    exit 1
fi
cd ..

echo ""

# Frontend dependencies
echo "📦 Installing Node dependencies..."
cd frontend
npm install
if [ $? -eq 0 ]; then
    echo "✅ Node dependencies installed"
else
    echo "❌ Failed to install Node dependencies"
    exit 1
fi
cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "To start Sovereign, run:"
echo "  ./start.sh"
echo ""
