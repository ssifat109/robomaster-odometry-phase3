@echo off
cd /d "%~dp0"
if not exist .venv-win\Scripts\python.exe (echo Run setup_robot_windows.bat first.& exit /b 1)
set /p TRIAL=Trial number 1-5: 
set /p OFFSET=Sensor ahead of camera in metres (signed): 
if not exist data\trials mkdir data\trials
.venv-win\Scripts\python.exe capture.py --output "data\trials\trial_%TRIAL%.json" --sensor-ahead-camera-m %OFFSET% --video
pause
