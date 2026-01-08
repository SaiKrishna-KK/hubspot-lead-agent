#!/bin/bash

echo "🚀 HubSpot Lead Intake Agent - Startup Script"
echo "=============================================="
echo ""

# Navigate to project directory
cd "$(dirname "$0")"

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Verify config
echo "🔍 Checking configuration..."
python -c "from src.core.config import settings; print('✅ Config loaded'); print(f'   Environment: {settings.environment}'); print(f'   Mock mode: {settings.hubspot_mock_mode}')" 2>&1

if [ $? -ne 0 ]; then
    echo "❌ Configuration error. Please check your .env file."
    exit 1
fi

echo ""
echo "🎯 Starting FastAPI service..."
echo ""
echo "   📡 API: http://localhost:8000"
echo "   📚 Docs: http://localhost:8000/docs"
echo "   🏥 Health: http://localhost:8000/api/v1/health"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Run the service
python src/main.py
