@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-auto\Scripts\python.exe" (
  echo Run SETUP-WINDOWS.bat first.
  pause
  exit /b 1
)
set LLM_PROVIDER=google-browser
set MODEL_ID=browser-ai-mode
set HEADLESS=false
set BROWSER_CONNECTION_MODE=cdp
set "CDP_ENDPOINT=http://localhost:9223"
".venv-auto\Scripts\python.exe" -m app.main
if errorlevel 1 pause
