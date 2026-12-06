@echo off
cd /d "%~dp0"
if not exist .venv-win\Scripts\python.exe (call setup_windows.bat || exit /b 1)
echo Installing DJI SDK dependencies. Microsoft C++ Build Tools may be required for netifaces.
.venv-win\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Robot SDK setup incomplete. Use Ubuntu setup_ubuntu.sh or install Microsoft C++ Build Tools.& exit /b 1)
echo Windows robot SDK setup complete.
