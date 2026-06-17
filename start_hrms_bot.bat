@echo off
title HRMS Salary Bot
cd /d "%~dp0"

echo ========================================
echo   HRMS Salary Slip Bot - Starting...
echo ========================================
echo.

:: Check Node.js
where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found. Please install Node.js 22+ from https://nodejs.org
    pause
    exit /b 1
)

:: Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

:: Install Python deps if needed
echo [1/4] Checking Python dependencies...
pip install -r bot\requirements.txt --quiet 2>nul

:: Install Node deps if needed
echo [2/4] Checking Node dependencies...
cd openwa-server
if not exist node_modules (
    call npm install --quiet
)
if not exist dist (
    echo    Building OpenWA server...
    call npm run build --quiet
)
cd ..

:: Start OpenWA server (minimized)
echo [3/4] Starting OpenWA WhatsApp server...
start "" /min "node" openwa-server\dist\main.js

:: Wait for OpenWA to be ready
timeout /t 8 /nobreak >nul

:: Start Flask GUI
echo [4/4] Starting Web Dashboard...
set PYTHONPATH=%~dp0
start "" /min python -m bot.gui.app

:: Wait for Flask
timeout /t 4 /nobreak >nul

:: Open browser
echo.
echo Opening dashboard at http://127.0.0.1:5050
start http://127.0.0.1:5050

echo.
echo ========================================
echo   Both servers running!
echo   Close this window to shut everything down.
echo ========================================

:: Keep window open so user can Ctrl+C to stop
echo.
echo Press Ctrl+C to stop all servers and close.
pause >nul
taskkill /f /im node.exe >nul 2>&1
taskkill /f /im python.exe >nul 2>&1
exit
