@echo off
setlocal enabledelayedexpansion

REM Options Trading System Service Manager for Windows
REM This script manages both backend and frontend services

REM Service configuration
set BACKEND_DIR=backend
set FRONTEND_DIR=frontend
set BACKEND_PORT=8001
set FRONTEND_PORT=3001
set BACKEND_PID_FILE=%TEMP%\options_trading_backend.pid
set FRONTEND_PID_FILE=%TEMP%\options_trading_frontend.pid

REM Colors (Windows 10+ supports ANSI colors)
set RED=[91m
set GREEN=[92m
set YELLOW=[93m
set BLUE=[94m
set NC=[0m

REM Function to print colored output
:print_status
echo %BLUE%[INFO]%NC% %~1
goto :eof

:print_success
echo %GREEN%[SUCCESS]%NC% %~1
goto :eof

:print_warning
echo %YELLOW%[WARNING]%NC% %~1
goto :eof

:print_error
echo %RED%[ERROR]%NC% %~1
goto :eof

REM Function to check if a service is running
:is_service_running
set pid_file=%~1
set service_name=%~2

if exist "%pid_file%" (
    set /p pid=<"%pid_file%"
    tasklist /FI "PID eq !pid!" 2>nul | find "!pid!" >nul
    if !errorlevel! equ 0 (
        exit /b 0
    ) else (
        REM PID file exists but process is dead, clean it up
        del "%pid_file%" 2>nul
        exit /b 1
    )
) else (
    exit /b 1
)

REM Function to get service status
:get_service_status
set pid_file=%~1
set service_name=%~2
set port=%~3

call :is_service_running "%pid_file%" "%service_name%"
if !errorlevel! equ 0 (
    set /p pid=<"%pid_file%"
    set port_status=
    
    REM Check if port is actually listening
    netstat -an | find ":%port%" >nul 2>&1
    if !errorlevel! equ 0 (
        set port_status= (Port %port% active)
    ) else (
        set port_status= (Port %port% not listening)
    )
    
    echo %GREEN%✓ %service_name% is running%NC% (PID: !pid!)!port_status!
    exit /b 0
) else (
    echo %RED%✗ %service_name% is not running%NC%
    exit /b 1
)

REM Function to start backend service
:start_backend
call :print_status "Starting backend service..."

call :is_service_running "%BACKEND_PID_FILE%" "Backend"
if !errorlevel! equ 0 (
    call :print_warning "Backend is already running"
    exit /b 1
)

if not exist "%BACKEND_DIR%" (
    call :print_error "Backend directory not found"
    exit /b 1
)

cd /d "%BACKEND_DIR%"

REM Check if Python is available
python --version >nul 2>&1
if !errorlevel! neq 0 (
    call :print_error "Python is not installed or not in PATH"
    exit /b 1
)

REM Start backend service
start /b python main.py > backend.log 2>&1
set backend_pid=!errorlevel!

REM Save PID to file (Windows doesn't have $! so we use a different approach)
for /f "tokens=2" %%a in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| find "python.exe"') do (
    set backend_pid=%%a
    goto :found_pid
)
:found_pid

echo !backend_pid! > "%BACKEND_PID_FILE%"

REM Wait a moment for service to start
timeout /t 3 /nobreak >nul

REM Check if service started successfully
call :is_service_running "%BACKEND_PID_FILE%" "Backend"
if !errorlevel! equ 0 (
    call :print_success "Backend started successfully (PID: !backend_pid!)"
    call :print_status "Backend logs: %BACKEND_DIR%\backend.log"
    exit /b 0
) else (
    call :print_error "Failed to start backend service"
    del "%BACKEND_PID_FILE%" 2>nul
    exit /b 1
)

REM Function to start frontend service
:start_frontend
call :print_status "Starting frontend service..."

call :is_service_running "%FRONTEND_PID_FILE%" "Frontend"
if !errorlevel! equ 0 (
    call :print_warning "Frontend is already running"
    exit /b 1
)

if not exist "%FRONTEND_DIR%" (
    call :print_error "Frontend directory not found"
    exit /b 1
)

cd /d "%FRONTEND_DIR%"

REM Check if Node.js is available
npm --version >nul 2>&1
if !errorlevel! neq 0 (
    call :print_error "Node.js/npm is not installed or not in PATH"
    exit /b 1
)

REM Check if dependencies are installed
if not exist "node_modules" (
    call :print_status "Installing frontend dependencies..."
    npm install
    if !errorlevel! neq 0 (
        call :print_error "Failed to install frontend dependencies"
        exit /b 1
    )
)

REM Start frontend service
start /b npm start > frontend.log 2>&1

REM Save PID to file (find the npm process)
for /f "tokens=2" %%a in ('tasklist /FI "IMAGENAME eq node.exe" /FO CSV ^| find "node.exe"') do (
    set frontend_pid=%%a
    goto :found_frontend_pid
)
:found_frontend_pid

echo !frontend_pid! > "%FRONTEND_PID_FILE%"

REM Wait a moment for service to start
timeout /t 5 /nobreak >nul

REM Check if service started successfully
call :is_service_running "%FRONTEND_PID_FILE%" "Frontend"
if !errorlevel! equ 0 (
    call :print_success "Frontend started successfully (PID: !frontend_pid!)"
    call :print_status "Frontend logs: %FRONTEND_DIR%\frontend.log"
    exit /b 0
) else (
    call :print_error "Failed to start frontend service"
    del "%FRONTEND_PID_FILE%" 2>nul
    exit /b 1
)

REM Function to stop service
:stop_service
set pid_file=%~1
set service_name=%~2

if exist "%pid_file%" (
    set /p pid=<"%pid_file%"
    tasklist /FI "PID eq !pid!" 2>nul | find "!pid!" >nul
    if !errorlevel! equ 0 (
        call :print_status "Stopping !service_name! (PID: !pid!)..."
        taskkill /PID !pid! /F >nul 2>&1
        
        REM Wait for process to stop
        set count=0
        :wait_loop
        tasklist /FI "PID eq !pid!" 2>nul | find "!pid!" >nul
        if !errorlevel! equ 0 (
            if !count! lss 10 (
                timeout /t 1 /nobreak >nul
                set /a count+=1
                goto :wait_loop
            )
        )
        
        del "%pid_file%" 2>nul
        call :print_success "!service_name! stopped successfully"
        exit /b 0
    ) else (
        call :print_warning "!service_name! is not running (stale PID file)"
        del "%pid_file%" 2>nul
        exit /b 1
    )
) else (
    call :print_warning "!service_name! is not running"
    exit /b 1
)

REM Function to stop backend service
:stop_backend
call :stop_service "%BACKEND_PID_FILE%" "Backend"

REM Function to stop frontend service
:stop_frontend
call :stop_service "%FRONTEND_PID_FILE%" "Frontend"

REM Function to restart service
:restart_service
set service_name=%~1
set start_func=%~2
set stop_func=%~3

call :print_status "Restarting !service_name!..."
call :!stop_func!
timeout /t 2 /nobreak >nul
call :!start_func!

REM Function to show service status
:show_status
echo.
echo %BLUE%=== Options Trading System Status ===%NC%
echo.

set backend_status=0
set frontend_status=0

echo %BLUE%Backend Service:%NC%
call :get_service_status "%BACKEND_PID_FILE%" "Backend" "%BACKEND_PORT%"
if !errorlevel! equ 0 (
    set backend_status=0
) else (
    set backend_status=1
)

echo.
echo %BLUE%Frontend Service:%NC%
call :get_service_status "%FRONTEND_PID_FILE%" "Frontend" "%FRONTEND_PORT%"
if !errorlevel! equ 0 (
    set frontend_status=0
) else (
    set frontend_status=1
)

echo.
echo %BLUE%Service URLs:%NC%
if !backend_status! equ 0 (
    echo   Backend API: %GREEN%http://localhost:%BACKEND_PORT%%NC%
    echo   API Docs:    %GREEN%http://localhost:%BACKEND_PORT%/docs%NC%
) else (
    echo   Backend API: %RED%Not available%NC%
)

if !frontend_status! equ 0 (
    echo   Frontend:    %GREEN%http://localhost:%FRONTEND_PORT%%NC%
) else (
    echo   Frontend:    %RED%Not available%NC%
)

echo.
echo %BLUE%Log Files:%NC%
echo   Backend:  %YELLOW%%BACKEND_DIR%\backend.log%NC%
echo   Frontend: %YELLOW%%FRONTEND_DIR%\frontend.log%NC%

REM Overall status
echo.
echo %BLUE%Overall Status:%NC%
if !backend_status! equ 0 if !frontend_status! equ 0 (
    echo   %GREEN%✓ All services are running%NC%
) else if !backend_status! equ 0 (
    echo   %YELLOW%⚠ Some services are running%NC%
) else if !frontend_status! equ 0 (
    echo   %YELLOW%⚠ Some services are running%NC%
) else (
    echo   %RED%✗ No services are running%NC%
)

REM Function to show logs
:show_logs
set service=%~1
if "%~2"=="" set lines=50
if not "%~2"=="" set lines=%~2

if /i "%service%"=="backend" (
    if exist "%BACKEND_DIR%\backend.log" (
        echo.
        echo %BLUE%=== Backend Logs (Last !lines! lines) ===%NC%
        echo.
        powershell "Get-Content '%BACKEND_DIR%\backend.log' | Select-Object -Last !lines!"
    ) else (
        call :print_error "Backend log file not found"
    )
) else if /i "%service%"=="frontend" (
    if exist "%FRONTEND_DIR%\frontend.log" (
        echo.
        echo %BLUE%=== Frontend Logs (Last !lines! lines) ===%NC%
        echo.
        powershell "Get-Content '%FRONTEND_DIR%\frontend.log' | Select-Object -Last !lines!"
    ) else (
        call :print_error "Frontend log file not found"
    )
) else if /i "%service%"=="all" (
    call :show_logs "backend" "!lines!"
    echo.
    call :show_logs "frontend" "!lines!"
) else (
    call :print_error "Invalid service. Use: backend, frontend, or all"
)

REM Function to clean up
:cleanup
call :print_status "Cleaning up..."
del "%BACKEND_PID_FILE%" 2>nul
del "%FRONTEND_PID_FILE%" 2>nul
call :print_success "Cleanup completed"

REM Function to show help
:show_help
echo %BLUE%Options Trading System Service Manager for Windows%NC%
echo.
echo Usage: %~nx0 [COMMAND] [OPTIONS]
echo.
echo Commands:
echo   start [backend^|frontend^|all]  Start services (default: all^)
echo   stop [backend^|frontend^|all]   Stop services (default: all^)
echo   restart [backend^|frontend^|all] Restart services (default: all^)
echo   status                         Show service status
echo   logs [service] [lines]        Show service logs
echo   cleanup                        Clean up PID files
echo   help                           Show this help message
echo.
echo Services:
echo   backend                        Backend API server (Port %BACKEND_PORT%^)
echo   frontend                       Frontend React app (Port %FRONTEND_PORT%^)
echo   all                           Both services (default^)
echo.
echo Examples:
echo   %~nx0 start                      Start both services
echo   %~nx0 start backend             Start only backend
echo   %~nx0 stop frontend             Stop only frontend
echo   %~nx0 restart                   Restart both services
echo   %~nx0 status                    Show service status
echo   %~nx0 logs backend 100          Show last 100 backend log lines
echo   %~nx0 logs all                  Show logs for both services

REM Main script logic
if "%~1"=="" goto :start_all
if "%~1"=="start" goto :start_services
if "%~1"=="stop" goto :stop_services
if "%~1"=="restart" goto :restart_services
if "%~1"=="status" goto :show_status
if "%~1"=="logs" goto :show_logs
if "%~1"=="cleanup" goto :cleanup
if "%~1"=="help" goto :show_help
if "%~1"=="-h" goto :show_help
if "%~1"=="--help" goto :show_help
goto :unknown_command

:start_all
call :start_backend
call :start_frontend
goto :end

:start_services
if "%~2"=="" goto :start_all
if /i "%~2"=="backend" goto :start_backend
if /i "%~2"=="b" goto :start_backend
if /i "%~2"=="frontend" goto :start_frontend
if /i "%~2"=="f" goto :start_frontend
if /i "%~2"=="all" goto :start_all
call :print_error "Invalid service: %~2. Use: backend, frontend, or all"
exit /b 1

:stop_services
if "%~2"=="" goto :stop_all
if /i "%~2"=="backend" goto :stop_backend
if /i "%~2"=="b" goto :stop_backend
if /i "%~2"=="frontend" goto :stop_frontend
if /i "%~2"=="f" goto :stop_frontend
if /i "%~2"=="all" goto :stop_all
call :print_error "Invalid service: %~2. Use: backend, frontend, or all"
exit /b 1

:stop_all
call :stop_backend
call :stop_frontend
goto :end

:restart_services
if "%~2"=="" goto :restart_all
if /i "%~2"=="backend" goto :restart_backend
if /i "%~2"=="b" goto :restart_backend
if /i "%~2"=="frontend" goto :restart_frontend
if /i "%~2"=="f" goto :restart_frontend
if /i "%~2"=="all" goto :restart_all
call :print_error "Invalid service: %~2. Use: backend, frontend, or all"
exit /b 1

:restart_all
call :restart_service "Backend" stop_backend start_backend
call :restart_service "Frontend" stop_frontend start_frontend
goto :end

:restart_backend
call :restart_service "Backend" stop_backend start_backend
goto :end

:restart_frontend
call :restart_service "Frontend" stop_frontend start_frontend
goto :end

:unknown_command
call :print_error "Unknown command: %~1"
echo.
call :show_help
exit /b 1

:end
REM Return to original directory
cd /d "%~dp0"
