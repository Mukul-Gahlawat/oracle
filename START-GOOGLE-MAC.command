#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
finish() {
    result=$?
    if [ "$result" -ne 0 ]; then
        echo "Launch failed. See the error above."
        if [ -t 0 ]; then read -r -p "Press Return to close..." _ || true; fi
    fi
    exit "$result"
}
trap finish EXIT
if [ "$(uname -s)" != Darwin ]; then
    echo "This launcher is for macOS."
    exit 1
fi
if [ ! -x .venv-mac/bin/python ]; then
    echo "Run SETUP-MAC.command first."
    exit 1
fi
export LLM_PROVIDER=google-browser
export MODEL_ID=browser-ai-mode
export HEADLESS=false
export BROWSER_CONNECTION_MODE=cdp
export CDP_ENDPOINT=http://localhost:9223
.venv-mac/bin/python -m app.main "$@"
