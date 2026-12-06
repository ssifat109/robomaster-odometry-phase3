@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  echo Usage: make_collage.bat "results\video\your_phone_video.mp4"
  exit /b 2
)
if not exist ".venv-win\Scripts\python.exe" (
  echo Missing Windows Python environment. Run setup_windows.bat first.
  exit /b 2
)
".venv-win\Scripts\python.exe" make_collage.py --phone "%~1"
exit /b %errorlevel%
