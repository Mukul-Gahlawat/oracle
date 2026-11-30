@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import sys; print(sys.version)" >nul 2>&1
if not errorlevel 1 goto use_py
python -c "import sys; print(sys.version)" >nul 2>&1
if not errorlevel 1 goto use_python
echo No usable Python was found through py or python.
echo Install Python, reopen this window, then run setup again.
goto failed
:use_py
set "BOT_PYTHON=py -3"
goto check_version
:use_python
set "BOT_PYTHON=python"
:check_version
%BOT_PYTHON% -c "import sys; print('Using Python', sys.version); sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo This bot needs Python 3.10 or newer because of its code and libraries.
  goto failed
)
%BOT_PYTHON% -m venv .venv-auto
if errorlevel 1 goto failed
".venv-auto\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv-auto\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. See the pip error above.
  echo Your Python version, architecture, or network may not be supported by a required library.
  goto failed
)
".venv-auto\Scripts\python.exe" -c "import PySide6.QtWidgets, playwright.async_api, pydantic, dotenv, httpx"
if errorlevel 1 goto failed
echo Setup complete. Run START-GOOGLE.bat.
pause
exit /b 0
:failed
echo Setup did not complete. Fix the error above and run setup again.
pause
exit /b 1
