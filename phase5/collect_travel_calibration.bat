@echo off
cd /d "%~dp0"
if not exist .venv-win\Scripts\python.exe (echo Run setup_robot_windows.bat first.& exit /b 1)
set /p TARGET=Approximate D/2 target in metres: 
.venv-win\Scripts\python.exe collect_travel_calibration.py --target-m %TARGET%
pause
