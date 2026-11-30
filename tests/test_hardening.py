from unittest.mock import MagicMock
import pytest
from config import Settings
from agent.controller import Controller
from solver.schemas import PageSnapshot, ControlInfo

def test_section_loop_bounded_and_improvement_resets(tmp_path):
    c = Controller(Settings(database_path=str(tmp_path/'run.db'), max_retries=2))
    def snap(pct):
        return PageSnapshot(url='https://course/outline',
            controls=[ControlInfo(kind='link', name=f'Section 1 {pct}%')])
    assert [c._section_stalled(snap(50), 'Section 1 50%') for _ in range(4)] == [False, False, False, True]
    assert not c._section_stalled(snap(75), 'Section 1 75%')
    assert not c._section_stalled(PageSnapshot(url='https://other/outline',
        controls=[ControlInfo(kind='link', name='Section 1 50%')]), 'Section 1 50%')

@pytest.fixture(scope="session")
def qt_app():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    app.processEvents()

@pytest.fixture
def window(monkeypatch, tmp_path, qt_app):
    from app.main_window import MainWindow
    app = qt_app
    monkeypatch.setenv('LLM_PROVIDER', 'mock')
    monkeypatch.delenv('BROWSER_AGENT_FIRST_RUN', raising=False)
    monkeypatch.setattr(MainWindow, '_env_path', lambda _: tmp_path/'.env')
    w = MainWindow()
    yield w
    w._worker = None
    w.close()
    import shiboken6
    shiboken6.delete(w)

def test_close_waits_without_destroying_running_worker(window):
    event = MagicMock()
    worker = MagicMock()
    worker.isRunning.return_value = True
    window._worker = worker
    window._run_active = True
    window.closeEvent(event)
    worker.request_stop.assert_called_once()
    event.ignore.assert_called_once()
    worker.wait.assert_not_called()
    assert window._close_pending

def test_finished_thread_reenables_start(window):
    worker = MagicMock()
    worker.summary = {'final_state': 'STOPPED'}
    window._worker = worker
    window._run_active = True
    window._on_worker_finished()
    assert window._worker is None
    assert window._btn_start.isEnabled()
    assert not window._btn_stop.isEnabled()
    worker.deleteLater.assert_called_once()

def test_failed_save_does_not_change_environment(window, monkeypatch):
    import os
    from app import main_window
    monkeypatch.setenv('LLM_PROVIDER', 'original')
    monkeypatch.setattr(main_window, 'save_env', MagicMock(side_effect=OSError('disk full')))
    monkeypatch.setattr(main_window.QMessageBox, 'warning', MagicMock())
    window._save_settings_form()
    assert os.environ['LLM_PROVIDER'] == 'original'

@pytest.mark.asyncio
async def test_cdp_restart_reuses_course_tab(monkeypatch):
    from unittest.mock import AsyncMock
    from browser.session import BrowserSession
    page = MagicMock(url='https://academy.oracle.com/quiz')
    context = MagicMock(pages=[page], new_page=AsyncMock())
    page.context = context
    browser = MagicMock(contexts=[context])
    pw = MagicMock()
    pw.chromium.connect_over_cdp = AsyncMock(return_value=browser)
    manager = MagicMock(start=AsyncMock(return_value=pw))
    monkeypatch.setattr('browser.session.async_playwright', lambda: manager)
    monkeypatch.setattr('browser.session._discover_url_via_cdp', lambda *a: page.url)
    session = BrowserSession(Settings(connection_mode='cdp', target_url=''))
    assert await session.start() is page
    context.new_page.assert_not_awaited()
