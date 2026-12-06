@echo off
cd /d "%~dp0"
if not exist .venv-win\Scripts\python.exe (echo Run setup_robot_windows.bat first.& exit /b 1)
echo 1 - Bearing frames at halfway position
echo 2 - Range samples at a tape-measured distance
set /p MODE=Choose 1 or 2: 
if "%MODE%"=="1" goto bearing
if "%MODE%"=="2" goto range
echo Invalid choice.
goto done
:bearing
.venv-win\Scripts\python.exe collect_calibration.py bearing
goto done
:range
set /p DIST=Tape distance in metres: 
.venv-win\Scripts\python.exe collect_calibration.py range --tape-m %DIST%
:done
pause
