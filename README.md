# Options Trading System

A comprehensive options trading system built with Python, PostgreSQL, and React that provides real-time and historical options chain data with a professional UI similar to Zerodha Kite.

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Conda (for Python environment management)
- Node.js 16+

### Start the System
```bash
./start.sh
```

This will:
1. Create and activate the conda environment
2. Start PostgreSQL database with PgAdmin
3. Start the FastAPI backend
4. Start the React frontend

### Access Points
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Database: localhost:5432
- PgAdmin: http://localhost:5050 (admin@options.com / admin123)

## 🏗️ Architecture

- **Backend**: FastAPI with SQLAlchemy ORM
- **Database**: PostgreSQL with optimized schema
- **Frontend**: React TypeScript with Tailwind CSS
- **Data Sources**: NSE and YFinance integration

## 📊 Features

- Real-time options chain data
- Historical data analysis
- Professional trading UI
- Multiple data sources
- WebSocket real-time updates
- Comprehensive database indexing

## 🔧 Development

### Conda Environment
```bash
conda activate options_trading
```

### Manual Setup
1. **Database**: `cd database && docker-compose up -d`
2. **Backend**: `cd backend && pip install -r requirements.txt && python main.py`
3. **Frontend**: `cd frontend && npm install && npm start`
