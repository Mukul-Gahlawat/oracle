#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
finish() {
    result=$?
    if [ "$result" -ne 0 ]; then
        echo "Setup failed. See the error above, fix it, then run setup again."
    fi
    if [ -t 0 ]; then read -r -p "Press Return to close..." _ || true; fi
    exit "$result"
}
trap finish EXIT
if [ "$(uname -s)" != Darwin ]; then
    echo "This setup script is for macOS."
    exit 1
fi
# Finder's Terminal PATH may omit Homebrew.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
BOT_PYTHON=""
for candidate in python3.12 python3.13 python3.11 python3.10 python3; do
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)' >/dev/null 2>&1; then
        BOT_PYTHON="$candidate"
        break
    fi
done
if [ -z "$BOT_PYTHON" ]; then
    echo "Install Python 3.12 for macOS from https://www.python.org/downloads/macos/ and rerun setup."
    exit 1
fi
"$BOT_PYTHON" -m venv .venv-mac
.venv-mac/bin/python -m pip install --upgrade pip
.venv-mac/bin/python -m pip install -r requirements.txt
.venv-mac/bin/python -c 'import PySide6.QtWidgets, playwright.async_api, pydantic, dotenv, httpx'
mkdir -p artifacts/screenshots artifacts/chrome-debug-profile
echo "Setup complete. Double-click START-GOOGLE-MAC.command."
echo "Google Chrome must be installed to use the Open Academy button."
