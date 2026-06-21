@echo off
title Discrete Mathematics - Truth Table Generator
color 0B

echo.
echo  ============================================
echo   Discrete Mathematics Truth Table Generator
echo   Iqra University - BS Computer Science
echo  ============================================
echo.
echo  Starting Flask server...
echo.

cd /d "D:\Discrete project\discrete-math-generator\discrete-math"

:: Open browser after 2 seconds
start "" timeout /t 2 >nul
start "" "http://localhost:5000"

:: Start the app
py app.py

echo.
echo  Server stopped. Press any key to exit.
pause >nul
