from pathlib import Path
from app import main_window, env_store


def test_mac_chrome_system_and_user(monkeypatch):
    monkeypatch.setattr(main_window.shutil, "which", lambda _: None)
    for expected in (
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ):
        monkeypatch.setattr(Path, "exists", lambda self: self == expected)
        assert main_window._find_chrome() == str(expected)


def test_missing_chrome(monkeypatch):
    monkeypatch.setattr(main_window.shutil, "which", lambda _: None)
    monkeypatch.setattr(Path, "exists", lambda self: False)
    assert main_window._find_chrome() == ""


def test_mac_cache(monkeypatch):
    import sys
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setenv("LOCALAPPDATA", "ignored-on-mac")
    assert env_store.default_browsers_path() == (
        Path.home() / "Library/Caches/BrowserAgent/ms-playwright"
    )
