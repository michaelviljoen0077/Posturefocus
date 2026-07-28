@echo off
REM PostureFocus Quick Launcher for Windows

echo ============================================
echo PostureFocus - Smart Productivity Monitor
echo ============================================
echo.

:menu
echo Please select an option:
echo.
echo 1. Start Monitoring (Infinite)
echo 2. Start Monitoring (25 min - Pomodoro)
echo 3. Open Dashboard
echo 4. View Statistics (Last 7 days)
echo 5. Export Reports
echo 6. Test Camera
echo 7. Exit
echo.

set /p choice="Enter your choice (1-7): "

if "%choice%"=="1" goto monitor_infinite
if "%choice%"=="2" goto monitor_pomodoro
if "%choice%"=="3" goto dashboard
if "%choice%"=="4" goto stats
if "%choice%"=="5" goto export
if "%choice%"=="6" goto test
if "%choice%"=="7" goto end

echo Invalid choice. Please try again.
echo.
goto menu

:monitor_infinite
echo.
echo Starting monitoring session...
echo Press Ctrl+C to stop
echo.
python main.py monitor
goto menu

:monitor_pomodoro
echo.
echo Starting 25-minute Pomodoro session...
echo.
python main.py monitor --duration 25
goto menu

:dashboard
echo.
echo Opening dashboard...
echo.
python main.py dashboard
goto menu

:stats
echo.
python main.py stats --days 7
echo.
pause
goto menu

:export
echo.
echo Exporting reports...
echo.
python main.py export --days 7
echo.
pause
goto menu

:test
echo.
echo Testing camera...
echo.
python main.py test camera
echo.
pause
goto menu

:end
echo.
echo Thank you for using PostureFocus!
pause
