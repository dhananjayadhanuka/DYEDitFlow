@echo off
cd /d "%~dp0"
echo DYEDitFlow development setup - Internet required for dependencies.
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Open run.bat to start the prototype.
pause
exit /b 0
:failed
echo Setup did not complete. See the error above.
pause
exit /b 1
