#!/bin/bash

echo "�� Starting Options Trading System..."

# Check if conda environment exists
if ! conda env list | grep -q "options_trading"; then
    echo "❌ Conda environment 'options_trading' not found. Creating it..."
    conda env create -f environment.yml
fi

# Activate conda environment
echo "🐍 Activating conda environment..."
eval "$(conda shell.bash hook)"
conda activate options_trading

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Start database
echo "📊 Starting PostgreSQL database..."
cd database
docker-compose up -d
cd ..

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 10

# Check if database is accessible
echo "🔍 Checking database connection..."
until docker exec options_trading_db pg_isready -U postgres > /dev/null 2>&1; do
    echo "⏳ Database not ready yet, waiting..."
    sleep 2
done

echo "✅ Database is ready!"

# Initialize database
echo "🗄️ Initializing database..."
docker exec options_trading_db psql -U postgres -d options_trading -c "SELECT 1;" > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "✅ Database initialized successfully"
else
    echo "❌ Failed to initialize database"
    exit 1
fi

# Start backend
echo "🐍 Starting Python backend..."
cd backend

echo "📦 Installing dependencies..."
pip install -r requirements.txt

echo "🚀 Starting FastAPI server..."
python main.py &
BACKEND_PID=$!
cd ..

# Wait for backend to be ready
echo "⏳ Waiting for backend to be ready..."
sleep 5

# Check if backend is accessible
echo "🔍 Checking backend connection..."
until curl -s http://localhost:8001/health > /dev/null 2>&1; do
    echo "⏳ Backend not ready yet, waiting..."
    sleep 2
done

echo "✅ Backend is ready!"

# Start frontend
echo "⚛️ Starting React frontend..."
cd frontend
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

echo "�� Starting React development server..."
npm start &
FRONTEND_PID=$!
cd ..

echo ""
echo "🎉 Options Trading System is starting up!"
echo ""
echo "📊 Database: http://localhost:5432 (PostgreSQL)"
echo "🔧 PgAdmin: http://localhost:5050 (admin@options.com / admin123)"
echo "🐍 Backend API: http://localhost:8001"
echo "📚 API Docs: http://localhost:8001/docs"
echo "⚛️ Frontend: http://localhost:3001"
echo ""
echo "Press Ctrl+C to stop all services"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down services..."
    
    # Stop frontend
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
        echo "✅ Frontend stopped"
    fi
    
    # Stop backend
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
        echo "✅ Backend stopped"
    fi
    
    # Stop database
    cd database
    docker-compose down
    cd ..
    echo "✅ Database stopped"
    
    echo "👋 All services stopped. Goodbye!"
    exit 0
}

# Set trap to cleanup on exit
trap cleanup SIGINT SIGTERM

# Wait for user to stop
wait
