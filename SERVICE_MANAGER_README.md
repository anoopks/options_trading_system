# 🚀 Options Trading System Service Manager

This directory contains scripts to easily manage both the backend and frontend services of the Options Trading System.

## 📁 Files

- **`manage_services.sh`** - Unix/Linux/macOS bash script
- **`manage_services.bat`** - Windows batch script
- **`SERVICE_MANAGER_README.md`** - This documentation

## 🖥️ Platform Support

### Unix/Linux/macOS
Use the bash script: `./manage_services.sh`

### Windows
Use the batch file: `manage_services.bat`

## 🎯 Features

- ✅ **Start/Stop/Restart** both services
- ✅ **Individual service control** (backend or frontend only)
- ✅ **Service status monitoring** with port verification
- ✅ **Real-time log viewing** for debugging
- ✅ **Automatic dependency installation** for frontend
- ✅ **Process management** with PID tracking
- ✅ **Colored output** for better readability
- ✅ **Error handling** and validation

## 🚀 Quick Start

### 1. Make the script executable (Unix/Linux/macOS only)
```bash
chmod +x manage_services.sh
```

### 2. Start both services
```bash
# Unix/Linux/macOS
./manage_services.sh start

# Windows
manage_services.bat start
```

### 3. Check service status
```bash
# Unix/Linux/macOS
./manage_services.sh status

# Windows
manage_services.bat status
```

## 📋 Available Commands

### Start Services
```bash
# Start both services (default)
./manage_services.sh start
./manage_services.sh start all

# Start only backend
./manage_services.sh start backend
./manage_services.sh start b

# Start only frontend
./manage_services.sh start frontend
./manage_services.sh start f
```

### Stop Services
```bash
# Stop both services (default)
./manage_services.sh stop
./manage_services.sh stop all

# Stop only backend
./manage_services.sh stop backend
./manage_services.sh stop b

# Stop only frontend
./manage_services.sh stop frontend
./manage_services.sh stop f
```

### Restart Services
```bash
# Restart both services (default)
./manage_services.sh restart
./manage_services.sh restart all

# Restart only backend
./manage_services.sh restart backend
./manage_services.sh restart b

# Restart only frontend
./manage_services.sh restart frontend
./manage_services.sh restart f
```

### Monitor Services
```bash
# Show service status
./manage_services.sh status

# View logs
./manage_services.sh logs                    # Show all logs (50 lines)
./manage_services.sh logs backend            # Backend logs (50 lines)
./manage_services.sh logs frontend           # Frontend logs (50 lines)
./manage_services.sh logs all 100            # All logs (100 lines)
./manage_services.sh logs backend 200        # Backend logs (200 lines)
```

### Maintenance
```bash
# Clean up PID files
./manage_services.sh cleanup

# Show help
./manage_services.sh help
./manage_services.sh -h
./manage_services.sh --help
```

## 🔧 Service Configuration

### Ports
- **Backend**: Port 8001 (FastAPI server)
- **Frontend**: Port 3001 (React development server)

### Directories
- **Backend**: `./backend/`
- **Frontend**: `./frontend/`

### Log Files
- **Backend**: `./backend/backend.log`
- **Frontend**: `./frontend/frontend.log`

### PID Files
- **Backend**: `/tmp/options_trading_backend.pid` (Unix) or `%TEMP%\options_trading_backend.pid` (Windows)
- **Frontend**: `/tmp/options_trading_frontend.pid` (Unix) or `%TEMP%\options_trading_frontend.pid` (Windows)

## 📊 Service Status Output

The status command provides comprehensive information:

```
=== Options Trading System Status ===

Backend Service:
✓ Backend is running (PID: 12345) (Port 8001 active)

Frontend Service:
✓ Frontend is running (PID: 12346) (Port 3001 active)

Service URLs:
  Backend API: http://localhost:8001
  API Docs:    http://localhost:8001/docs
  Frontend:    http://localhost:3001

Log Files:
  Backend:  ./backend/backend.log
  Frontend: ./frontend/frontend.log

Overall Status:
  ✓ All services are running
```

## 🚨 Troubleshooting

### Common Issues

#### 1. Permission Denied (Unix/Linux/macOS)
```bash
chmod +x manage_services.sh
```

#### 2. Service Won't Start
- Check if Python is installed: `python --version`
- Check if Node.js is installed: `npm --version`
- Check if dependencies are installed: `cd frontend && npm install`

#### 3. Port Already in Use
```bash
# Check what's using the port
lsof -i :8001  # Backend
lsof -i :3001  # Frontend

# Kill the process
kill -9 <PID>
```

#### 4. Stale PID Files
```bash
./manage_services.sh cleanup
```

#### 5. Service Not Responding
```bash
# Check logs
./manage_services.sh logs backend 100
./manage_services.sh logs frontend 100

# Restart service
./manage_services.sh restart
```

### Debug Mode

For detailed debugging, you can run the services manually:

#### Backend
```bash
cd backend
python main.py
```

#### Frontend
```bash
cd frontend
npm start
```

## 🔄 Workflow Examples

### Development Workflow
```bash
# 1. Start both services
./manage_services.sh start

# 2. Check status
./manage_services.sh status

# 3. View logs while developing
./manage_services.sh logs all 100

# 4. Restart backend after code changes
./manage_services.sh restart backend

# 5. Stop services when done
./manage_services.sh stop
```

### Backend Development
```bash
# Start only backend for API development
./manage_services.sh start backend

# Monitor backend logs
./manage_services.sh logs backend 200

# Restart backend after changes
./manage_services.sh restart backend
```

### Frontend Development
```bash
# Start only frontend for UI development
./manage_services.sh start frontend

# Monitor frontend logs
./manage_services.sh logs frontend 200

# Restart frontend after changes
./manage_services.sh restart frontend
```

## 🎨 Customization

### Change Ports
Edit the script files and modify these variables:
```bash
BACKEND_PORT=8001
FRONTEND_PORT=3001
```

### Change Directories
Edit the script files and modify these variables:
```bash
BACKEND_DIR="backend"
FRONTEND_DIR="frontend"
```

### Change PID File Locations
Edit the script files and modify these variables:
```bash
# Unix/Linux/macOS
BACKEND_PID_FILE="/tmp/options_trading_backend.pid"
FRONTEND_PID_FILE="/tmp/options_trading_frontend.pid"

# Windows
BACKEND_PID_FILE=%TEMP%\options_trading_backend.pid
FRONTEND_PID_FILE=%TEMP%\options_trading_frontend.pid
```

## 🔒 Security Notes

- PID files are stored in temporary directories
- Services run with current user permissions
- No elevated privileges required
- Log files contain sensitive information (API keys, etc.)

## 📝 Logging

### Backend Logs
- FastAPI server logs
- Database connection logs
- API request/response logs
- Error and exception logs

### Frontend Logs
- React development server logs
- Build process logs
- Error and warning logs
- Network request logs

## 🚀 Performance Tips

1. **Use specific service commands** instead of starting all services when you only need one
2. **Monitor logs regularly** to catch issues early
3. **Clean up PID files** if services crash unexpectedly
4. **Restart services** after major dependency updates

## 🤝 Contributing

To improve the service manager scripts:

1. Test on your platform
2. Add error handling for edge cases
3. Improve logging and debugging features
4. Add support for additional platforms
5. Submit pull requests with improvements

## 📞 Support

If you encounter issues:

1. Check the troubleshooting section above
2. View service logs: `./manage_services.sh logs all`
3. Check service status: `./manage_services.sh status`
4. Clean up and restart: `./manage_services.sh cleanup && ./manage_services.sh start`

---

**Happy Trading! 🎯📈**
