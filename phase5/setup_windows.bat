@echo off
cd /d "%~dp0"
if exist "%LOCALAPPDATA%\Python\bin\python.exe" (
  "%LOCALAPPDATA%\Python\bin\python.exe" -m venv .venv-win || exit /b 1
) else (
  py -3 -m venv .venv-win || exit /b 1
)
call .venv-win\Scripts\activate.bat
python -m pip install --upgrade pip || exit /b 1
python -m pip install -r requirements_offline.txt || exit /b 1
echo Windows offline setup complete. Use Ubuntu for SDK robot capture.
