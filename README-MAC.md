# Oracle for macOS

Source-based macOS package, adapted from Mukul-Gahlawat/oracle revision 42ae88b.
Includes the original Windows scripts too. This is not a prebuilt or signed .app.

## First run

1. Extract the entire ZIP into a writable folder, for example Documents/oracle-mac.
2. Install Python 3.12 for macOS from https://www.python.org/downloads/macos/
   and Google Chrome from https://www.google.com/chrome/.
   Use Python matching your Mac's architecture (Apple Silicon or Intel).
3. Double-click SETUP-MAC.command. It downloads dependencies into .venv-mac.
   Internet access is required. Wait for “Setup complete”.
4. Double-click START-GOOGLE-MAC.command.
5. Complete the app's setup, click Open Academy, and log in to the dedicated
   Chrome window it opens. Keep using that window, then press Start in the app.

Chrome is detected in /Applications or ~/Applications. The dedicated browser
profile is created under artifacts/chrome-debug-profile; it is separate from
your everyday Chrome profile. Logs, database, and screenshots stay in artifacts.
Settings are stored in .env. Setup can be rerun without deleting these files.

## If double-click does not work

Open Terminal, type cd followed by a space, drag the extracted oracle-mac folder
into Terminal, then press Return. Run:

    bash SETUP-MAC.command
    bash START-GOOGLE-MAC.command

If macOS blocks a downloaded launcher, use the system's Open/Open Anyway
option only after reviewing and trusting the source. Do not disable Gatekeeper.

If pip reports an unsupported wheel or macOS version, use Python 3.12 and check
that your macOS version supports the installed PySide6/Qt release. Dependency
versions follow the original project's requirements.txt.

This package uses installed Chrome in CDP mode, so setup does not download
Playwright Chromium. For the separate launch mode, install Chromium with:

    .venv-mac/bin/python -m playwright install chromium

Moving the folder after setup can break its virtual environment. Rerun setup
in the new location; if necessary remove only .venv-mac and rerun setup.

## Changes and validation

Added executable Mac setup/launch scripts, Mac Chrome/Chromium detection,
and the native Mac cache location for downloaded browsers.
See MAC-VALIDATION.md for checks and native-testing limitations.
Windows installer/build scripts remain Windows-only.
