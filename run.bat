@echo off
title TND Edit
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please open setup.bat first to install the development environment.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -c "import PySide6, imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (
  echo Dependencies are missing. Open setup.bat first. Internet is required for setup.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m dyeditflow
if errorlevel 1 pause
