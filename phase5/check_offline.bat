@echo off
cd /d "%~dp0"
if exist .venv-win\Scripts\python.exe (set "PY=.venv-win\Scripts\python.exe") else (set "PY=%LOCALAPPDATA%\Python\bin\python.exe")
"%PY%" worked_example.py || exit /b 1
"%PY%" -m unittest discover -s tests -v
pause
