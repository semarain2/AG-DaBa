@echo off
title Production Dashboard Server
cd /d "%~dp0"
echo.
echo ========================================
echo    Production Dashboard Server
echo ========================================
echo.
echo Starting server on http://localhost:8080
echo.
echo Press Ctrl+C to stop the server
echo.
start "" "http://localhost:8080"
py -m http.server 8080
