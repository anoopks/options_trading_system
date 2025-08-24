#!/bin/bash

# Options Trading System Service Manager
# This script manages both backend and frontend services

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Service configuration
BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/backend"
FRONTEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/frontend"
BACKEND_PORT=8001
FRONTEND_PORT=3001
BACKEND_PID_FILE="/tmp/options_trading_backend.pid"
FRONTEND_PID_FILE="/tmp/options_trading_frontend.pid"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if a service is running
is_service_running() {
    local pid_file=$1
    local service_name=$2
    local port=$3
    
    # First check if we have a PID file and the process is running
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            return 0
        else
            # PID file exists but process is dead, clean it up
            rm -f "$pid_file"
        fi
    fi
    
    # If no PID file or process is dead, check if port is in use
    if lsof -i :$port > /dev/null 2>&1; then
        # Port is in use, try to find the actual service process
        # Filter out browser processes and look for actual services
        local port_pid=""
        
        # For backend, look for Python processes
        if [ "$service_name" = "Backend" ]; then
            port_pid=$(lsof -i :$port | grep "python" | awk '{print $2}' | head -1)
        # For frontend, look for Node.js processes
        elif [ "$service_name" = "Frontend" ]; then
            port_pid=$(lsof -i :$port | grep "node" | awk '{print $2}' | head -1)
        fi
        
        if [ -n "$port_pid" ] && ps -p "$port_pid" > /dev/null 2>&1; then
            # Found a running service process on the port, update our PID file
            echo "$port_pid" > "$pid_file"
            return 0
        fi
    fi
    
    return 1
}

# Function to get service status
get_service_status() {
    local pid_file=$1
    local service_name=$2
    local port=$3
    
    if is_service_running "$pid_file" "$service_name" "$port"; then
        local pid=$(cat "$pid_file")
        local port_status=""
        
        # Check if port is actually listening
        if lsof -i :$port > /dev/null 2>&1; then
            port_status=" (Port $port active)"
        else
            port_status=" (Port $port not listening)"
        fi
        
        echo -e "${GREEN}✓ $service_name is running${NC} (PID: $pid)$port_status"
        return 0
    else
        echo -e "${RED}✗ $service_name is not running${NC}"
        return 1
    fi
}

# Function to start backend service
start_backend() {
    print_status "Starting backend service..."
    
    if is_service_running "$BACKEND_PID_FILE" "Backend" "$BACKEND_PORT"; then
        print_warning "Backend is already running"
        return 1
    fi
    
    cd "$BACKEND_DIR" || {
        print_error "Failed to change to backend directory"
        return 1
    }
    
    # Check if Python is available
    if ! command -v python &> /dev/null; then
        print_error "Python is not installed or not in PATH"
        return 1
    fi
    
    # Start backend service
    nohup python main.py > backend.log 2>&1 &
    local backend_pid=$!
    
    # Save PID to file
    echo $backend_pid > "$BACKEND_PID_FILE"
    
    # Wait a moment for service to start
    sleep 3
    
    # Check if service started successfully
    if is_service_running "$BACKEND_PID_FILE" "Backend" "$BACKEND_PORT"; then
        print_success "Backend started successfully (PID: $backend_pid)"
        print_status "Backend logs: $BACKEND_DIR/backend.log"
        return 0
    else
        print_error "Failed to start backend service"
        rm -f "$BACKEND_PID_FILE"
        return 1
    fi
}

# Function to start frontend service
start_frontend() {
    print_status "Starting frontend service..."
    
    if is_service_running "$FRONTEND_PID_FILE" "Frontend" "$FRONTEND_PORT"; then
        print_warning "Frontend is already running"
        return 1
    fi
    
    cd "$FRONTEND_DIR" || {
        print_error "Failed to change to frontend directory"
        return 1
    }
    
    # Check if Node.js is available
    if ! command -v npm &> /dev/null; then
        print_error "Node.js/npm is not installed or not in PATH"
        return 1
    fi
    
    # Check if dependencies are installed
    if [ ! -d "node_modules" ]; then
        print_status "Installing frontend dependencies..."
        npm install
        if [ $? -ne 0 ]; then
            print_error "Failed to install frontend dependencies"
            return 1
        fi
    fi
    
    # Start frontend service
    nohup npm start > frontend.log 2>&1 &
    local frontend_pid=$!
    
    # Save PID to file
    echo $frontend_pid > "$FRONTEND_PID_FILE"
    
    # Wait a moment for service to start
    sleep 5
    
    # Check if service started successfully
    if is_service_running "$FRONTEND_PID_FILE" "Frontend" "$FRONTEND_PORT"; then
        print_success "Frontend started successfully (PID: $frontend_pid)"
        print_status "Frontend logs: $FRONTEND_DIR/frontend.log"
        return 0
    else
        print_error "Failed to start frontend service"
        rm -f "$FRONTEND_PID_FILE"
        return 1
    fi
}

# Function to stop service
stop_service() {
    local pid_file=$1
    local service_name=$2
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p "$pid" > /dev/null 2>&1; then
            print_status "Stopping $service_name (PID: $pid)..."
            kill "$pid"
            
            # Wait for process to stop
            local count=0
            while ps -p "$pid" > /dev/null 2>&1 && [ $count -lt 10 ]; do
                sleep 1
                count=$((count + 1))
            done
            
            # Force kill if still running
            if ps -p "$pid" > /dev/null 2>&1; then
                print_warning "Force killing $service_name..."
                kill -9 "$pid"
            fi
            
            rm -f "$pid_file"
            print_success "$service_name stopped successfully"
            return 0
        else
            print_warning "$service_name is not running (stale PID file)"
            rm -f "$pid_file"
            return 1
        fi
    else
        print_warning "$service_name is not running"
        return 1
    fi
}

# Function to stop backend service
stop_backend() {
    stop_service "$BACKEND_PID_FILE" "Backend"
}

# Function to stop frontend service
stop_frontend() {
    stop_service "$FRONTEND_PID_FILE" "Frontend"
}

# Function to restart service
restart_service() {
    local service_name=$1
    local start_func=$2
    local stop_func=$3
    
    print_status "Restarting $service_name..."
    $stop_func
    sleep 2
    $start_func
}

# Function to show service status
show_status() {
    echo -e "\n${BLUE}=== Options Trading System Status ===${NC}\n"
    
    local backend_status=0
    local frontend_status=0
    
    echo -e "${BLUE}Backend Service:${NC}"
    if get_service_status "$BACKEND_PID_FILE" "Backend" "$BACKEND_PORT"; then
        backend_status=0
    else
        backend_status=1
    fi
    
    echo -e "\n${BLUE}Frontend Service:${NC}"
    if get_service_status "$FRONTEND_PID_FILE" "Frontend" "$FRONTEND_PORT"; then
        frontend_status=0
    else
        frontend_status=1
    fi
    
    echo -e "\n${BLUE}Service URLs:${NC}"
    if [ $backend_status -eq 0 ]; then
        echo -e "  Backend API: ${GREEN}http://localhost:$BACKEND_PORT${NC}"
        echo -e "  API Docs:    ${GREEN}http://localhost:$BACKEND_PORT/docs${NC}"
    else
        echo -e "  Backend API: ${RED}Not available${NC}"
    fi
    
    if [ $frontend_status -eq 0 ]; then
        echo -e "  Frontend:    ${GREEN}http://localhost:$FRONTEND_PORT${NC}"
    else
        echo -e "  Frontend:    ${RED}Not available${NC}"
    fi
    
    echo -e "\n${BLUE}Log Files:${NC}"
    echo -e "  Backend:  ${YELLOW}$BACKEND_DIR/backend.log${NC}"
    echo -e "  Frontend: ${YELLOW}$FRONTEND_DIR/frontend.log${NC}"
    
    # Overall status
    echo -e "\n${BLUE}Overall Status:${NC}"
    if [ $backend_status -eq 0 ] && [ $frontend_status -eq 0 ]; then
        echo -e "  ${GREEN}✓ All services are running${NC}"
    elif [ $backend_status -eq 0 ] || [ $frontend_status -eq 0 ]; then
        echo -e "  ${YELLOW}⚠ Some services are running${NC}"
    else
        echo -e "  ${RED}✗ No services are running${NC}"
    fi
}

# Function to show logs
show_logs() {
    local service=$1
    local lines=${2:-50}
    
    case $service in
        "backend"|"b")
            if [ -f "$BACKEND_DIR/backend.log" ]; then
                echo -e "\n${BLUE}=== Backend Logs (Last $lines lines) ===${NC}\n"
                tail -n "$lines" "$BACKEND_DIR/backend.log"
            else
                print_error "Backend log file not found"
            fi
            ;;
        "frontend"|"f")
            if [ -f "$FRONTEND_DIR/frontend.log" ]; then
                echo -e "\n${BLUE}=== Frontend Logs (Last $lines lines) ===${NC}\n"
                tail -n "$lines" "$FRONTEND_DIR/frontend.log"
            else
                print_error "Frontend log file not found"
            fi
            ;;
        "all")
            show_logs "backend" "$lines"
            echo
            show_logs "frontend" "$lines"
            ;;
        *)
            print_error "Invalid service. Use: backend, frontend, or all"
            ;;
    esac
}

# Function to clean up
cleanup() {
    print_status "Cleaning up..."
    rm -f "$BACKEND_PID_FILE" "$FRONTEND_PID_FILE"
    print_success "Cleanup completed"
}

# Function to show help
show_help() {
    echo -e "${BLUE}Options Trading System Service Manager${NC}\n"
    echo "Usage: $0 [COMMAND] [OPTIONS]\n"
    echo "Commands:"
    echo "  start [backend|frontend|all]  Start services (default: all)"
    echo "  stop [backend|frontend|all]   Stop services (default: all)"
    echo "  restart [backend|frontend|all] Restart services (default: all)"
    echo "  status                         Show service status"
    echo "  logs [service] [lines]        Show service logs"
    echo "  cleanup                        Clean up PID files"
    echo "  help                           Show this help message\n"
    echo "Services:"
    echo "  backend                        Backend API server (Port $BACKEND_PORT)"
    echo "  frontend                       Frontend React app (Port $FRONTEND_PORT)"
    echo "  all                           Both services (default)\n"
    echo "Examples:"
    echo "  $0 start                      Start both services"
    echo "  $0 start backend             Start only backend"
    echo "  $0 stop frontend             Stop only frontend"
    echo "  $0 restart                   Restart both services"
    echo "  $0 status                    Show service status"
    echo "  $0 logs backend 100          Show last 100 backend log lines"
    echo "  $0 logs all                  Show logs for both services"
}

# Main script logic
case "${1:-start}" in
    "start")
        case "${2:-all}" in
            "backend"|"b")
                start_backend
                ;;
            "frontend"|"f")
                start_frontend
                ;;
            "all"|"")
                start_backend
                start_frontend
                ;;
            *)
                print_error "Invalid service: $2. Use: backend, frontend, or all"
                exit 1
                ;;
        esac
        ;;
    "stop")
        case "${2:-all}" in
            "backend"|"b")
                stop_backend
                ;;
            "frontend"|"f")
                stop_frontend
                ;;
            "all"|"")
                stop_backend
                stop_frontend
                ;;
            *)
                print_error "Invalid service: $2. Use: backend, frontend, or all"
                exit 1
                ;;
        esac
        ;;
    "restart")
        case "${2:-all}" in
            "backend"|"b")
                restart_service "Backend" start_backend stop_backend
                ;;
            "frontend"|"f")
                restart_service "Frontend" start_frontend stop_frontend
                ;;
            "all"|"")
                restart_service "Backend" start_backend stop_backend
                restart_service "Frontend" start_frontend stop_frontend
                ;;
            *)
                print_error "Invalid service: $2. Use: backend, frontend, or all"
                exit 1
                ;;
        esac
        ;;
    "status")
        show_status
        ;;
    "logs")
        show_logs "${2:-all}" "${3:-50}"
        ;;
    "cleanup")
        cleanup
        ;;
    "help"|"-h"|"--help")
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        echo
        show_help
        exit 1
        ;;
esac

# Return to original directory
cd - > /dev/null 2>&1
