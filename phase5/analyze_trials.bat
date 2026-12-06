@echo off
cd /d "%~dp0"
if exist .venv-win\Scripts\python.exe (set "PY=.venv-win\Scripts\python.exe") else (set "PY=%LOCALAPPDATA%\Python\bin\python.exe")
"%PY%" analyze.py
if errorlevel 1 (pause& exit /b 1)
for %%F in (results\trial_*_estimate.json) do "%PY%" plot.py "%%F"
"%PY%" build_report.py
pause
