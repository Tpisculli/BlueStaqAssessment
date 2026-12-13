@echo off
setlocal

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install Python and ensure it is on PATH.
    pause
    exit /b 1
)

netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul
if errorlevel 1 (
    start "Notes API - port 8000" cmd /k "python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000"
) else (
    echo Port 8000 is already in use; leaving the existing service running.
)

netstat -ano | findstr /R /C:":5500 .*LISTENING" >nul
if errorlevel 1 (
    start "Notes UI - port 5500" cmd /k "python -m http.server 5500 --bind 127.0.0.1"
) else (
    echo Port 5500 is already in use; leaving the existing service running.
)

echo Notes API: http://localhost:8000
echo Notes UI:  http://localhost:5500/note-taker.html

timeout /t 2 /nobreak >nul
start "" "http://localhost:5500/note-taker.html"
