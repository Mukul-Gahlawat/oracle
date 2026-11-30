from unittest.mock import AsyncMock, MagicMock
import pytest
from config import Settings
from agent.controller import Controller
from agent.state_machine import AgentState
from browser.session import BrowserSession
from solver.google_browser import GoogleBrowserSolver, REPLY_WAIT_SECONDS
from solver.schemas import PageSnapshot

@pytest.mark.asyncio
async def test_cdp_cleanup_preserves_all_tabs():
    session = BrowserSession(Settings())
    session._owned = False
    session._pw = MagicMock(stop=AsyncMock())
    pw = session._pw
    page = MagicMock(close=AsyncMock())
    session._own_pages = [page]
    await session.close()
    page.close.assert_not_awaited()
    pw.stop.assert_awaited_once()

@pytest.mark.asyncio
@pytest.mark.parametrize('state', [AgentState.CLASSIFY, AgentState.VERIFY])
async def test_result_continues_without_premature_section_completion(tmp_path, state):
    c = Controller(Settings(database_path=str(tmp_path/'runs.db'), auto_advance_lessons=True))
    c.sm.current = state
    c.outline_url = 'https://academy.oracle.com/course'
    c.current_section = 'Module 1'
    c.store = MagicMock()
    await c._after_quiz(MagicMock(), PageSnapshot(url='https://academy.oracle.com/result'))
    assert c.sm.current == AgentState.RETURNING
    assert c._return_to == c.outline_url
    assert c.quizzes_done == 1
    assert c.current_section is None
    c.store.record_finished_section.assert_not_called()

@pytest.mark.asyncio
async def test_no_return_stops_without_clicking_unknown_controls(tmp_path):
    c = Controller(Settings(database_path=str(tmp_path/'runs.db'), auto_advance_lessons=True))
    c.sm.current = AgentState.CLASSIFY
    page = MagicMock()
    page.get_by_role.return_value.all = AsyncMock(return_value=[])
    await c._after_quiz(page, PageSnapshot(url='https://academy.oracle.com/result'))
    assert c.sm.current == AgentState.COMPLETED

@pytest.mark.asyncio
async def test_followup_cancels_stalled_generation_before_send():
    assert REPLY_WAIT_SECONDS == 10
    solver = GoogleBrowserSolver(Settings())
    solver._check = AsyncMock()
    page = MagicMock()
    solver.google_page = page
    stop = MagicMock(is_visible=AsyncMock(return_value=True), click=AsyncMock())
    stops = MagicMock(all=AsyncMock(return_value=[stop]))
    textbox = MagicMock(fill=AsyncMock())
    headings = MagicMock(count=AsyncMock(return_value=3))
    send = MagicMock(click=AsyncMock())
    events = []
    stop.click.side_effect = lambda **kw: events.append('stop')
    send.click.side_effect = lambda **kw: events.append('send')
    def role(kind, name, **kw):
        if kind == 'textbox': return textbox
        if kind == 'heading': return headings
        return send if name == 'Send' else stops
    page.get_by_role.side_effect = role
    assert await solver._submit_followup('Again') == 3
    assert events == ['stop', 'send']
    textbox.fill.assert_awaited_once_with('Again')

@pytest.mark.asyncio
@pytest.mark.parametrize('approve', [True, False])
async def test_direct_quiz_course_return_respects_approval(tmp_path, monkeypatch, approve):
    from solver.schemas import PageState
    c = Controller(Settings(database_path=str(tmp_path/'runs.db'), auto_advance_lessons=True,
                            require_approval=True), nav_approval_callback=lambda _: approve)
    c.sm.current = AgentState.CLASSIFY
    control = MagicMock(is_visible=AsyncMock(return_value=True), is_enabled=AsyncMock(return_value=True), click=AsyncMock())
    page = MagicMock(wait_for_load_state=AsyncMock())
    page.get_by_role.return_value.all = AsyncMock(return_value=[control])
    monkeypatch.setattr('agent.controller.observe', AsyncMock(return_value=PageSnapshot(url='https://academy.oracle.com/course')))
    monkeypatch.setattr('agent.controller.page_classifier.classify', lambda _: PageState.OUTLINE)
    await c._after_quiz(page, PageSnapshot(url='https://academy.oracle.com/results'))
    assert c.sm.current == (AgentState.OBSERVE if approve else AgentState.STOPPED)
    assert control.click.await_count == int(approve)

@pytest.mark.asyncio
@pytest.mark.parametrize("label", ["View Results", "Return to Course Lessons"])
async def test_result_buttons_before_saved_outline(tmp_path, label):
    from solver.schemas import ControlInfo, PageState
    from perception.page_classifier import classify
    c = Controller(Settings(database_path=str(tmp_path/'runs.db'), auto_advance_lessons=True))
    c.sm.current = AgentState.CLASSIFY
    c.outline_url = 'https://academy.oracle.com/outline'
    snap = PageSnapshot(url='https://academy.oracle.com/score',
                        controls=[ControlInfo(kind='button', name=label)])
    assert classify(snap) == PageState.COMPLETION
    button = MagicMock(is_visible=AsyncMock(return_value=True), click=AsyncMock(),
                       wait_for=AsyncMock())
    page = MagicMock(wait_for_load_state=AsyncMock())
    page.get_by_role.return_value.all = AsyncMock(return_value=[button])
    await c._after_quiz(page, snap)
    button.click.assert_awaited_once()
    assert c.sm.current == AgentState.OBSERVE
    assert c._return_to == ""

def test_incomplete_percentage_overrides_saved_completion():
    from agent.action_planner import plan_navigation
    from solver.schemas import ControlInfo, PageState
    snap = PageSnapshot(controls=[ControlInfo(kind='link', name='Section 1 50%')])
    result = plan_navigation(snap, PageState.OUTLINE, Settings(), finished=frozenset({'Section 1'}))
    assert not result.blocked


@pytest.mark.asyncio
async def test_return_to_changed_lobby_url_saves_progress(tmp_path):
    from solver.schemas import ControlInfo, PageState
    c = Controller(Settings(database_path=str(tmp_path/'runs.db'), auto_advance_lessons=True))
    c.sm.current = AgentState.CLASSIFY
    button = MagicMock(is_visible=AsyncMock(return_value=True), click=AsyncMock(),
                       wait_for=AsyncMock())
    page = MagicMock(wait_for_load_state=AsyncMock())
    page.get_by_role.return_value.all = AsyncMock(return_value=[button])
    await c._after_quiz(page, PageSnapshot(controls=[
        ControlInfo(kind='button', name='Return to Course Lessons')]))
    lobby = PageSnapshot(url='https://academy.oracle.com/new-session-lobby',
                         controls=[ControlInfo(kind='link', name='Take an Assessment'),
                                   ControlInfo(kind='button', name='Save Progress')])
    assert c._leaving_completed_quiz
    assert lobby.url not in c.visited_urls
    plan = c._plan_forward_walk(lobby, PageState.LOBBY, c.settings, False)
    assert [a.button_name for a in plan.actions] == ['Save Progress']
    # Preserve the exit intent through retries until the outline is reached.
    assert c._leaving_completed_quiz
    c._leaving_completed_quiz = False
    plan = c._plan_forward_walk(lobby, PageState.LOBBY, c.settings, False)
    assert [a.button_name for a in plan.actions] == ['Take an Assessment', 'Start']
