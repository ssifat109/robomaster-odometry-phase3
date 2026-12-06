@echo off
cd /d "%~dp0"
if not exist .venv-win\Scripts\python.exe (echo Run setup_robot_windows.bat first.& exit /b 1)
.venv-win\Scripts\python.exe preflight.py
pause
