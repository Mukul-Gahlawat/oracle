from pathlib import Path
from unittest.mock import AsyncMock
import pytest
from playwright.async_api import async_playwright
from config import Settings
from solver.google_browser import GoogleBrowserSolver, GoogleBrowserStopped, answer_prompt
from solver.schemas import Question, AnswerOption
from browser.observer import observe
from perception.question_extractor import extract, is_multi_answer
from tests.test_google_browser import GOOGLE_FIXTURE


@pytest.mark.asyncio
@pytest.mark.parametrize("changed", [False, True])
async def test_text_flow_never_uploads_or_captures(monkeypatch, changed):
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.goto((Path(__file__).parent / "fixture/quiz.html").as_uri())
            q = extract(await observe(page))
            screenshot = AsyncMock(side_effect=AssertionError("No screenshot in text mode"))
            monkeypatch.setattr(page, "screenshot", screenshot)
            # Upload controls are absent: only text entry and Send are available.
            html = GOOGLE_FIXTURE.replace("ANSWER", "B")
            html = html[html.index('<textarea'):]
            html = html.replace('<button id="send" disabled', '<button id="send"')
            await page.context.route("https://www.google.com/**", lambda route: route.fulfill(body=html, content_type="text/html"))
            solver = GoogleBrowserSolver(Settings(google_input_mode="text"))
            solver.bind(page, lambda: False)
            if changed:
                q.text = "Outdated question"
                with pytest.raises(GoogleBrowserStopped, match="Question changed"):
                    await solver.solve(q)
            else:
                answer = await solver.solve(q)
                assert answer.selected_option_id == "b"
                sent = await solver.google_page.get_by_role("textbox").input_value()
                assert q.text in sent
                assert all(o.text in sent for o in q.options)
                assert "No image is attached" in sent
                assert await solver.google_page.locator('input[type=file]').count() == 0
            screenshot.assert_not_awaited()
        finally:
            await browser.close()


@pytest.mark.parametrize("multi,count,expected", [
    (False, None, "exactly ONE"), (True, 2, "exactly 2"),
    (True, None, "all correct letters"),
])
def test_prompt_cardinality(multi, count, expected):
    q = Question(text="Long SQL question " * 300, options=[
        AnswerOption(option_id="x", text="Choice " * 200),
        AnswerOption(option_id="y", text="Other")],
        context="SELECT * FROM example", multi_answer=multi, required_count=count)
    prompt = answer_prompt(q, include_image=False)
    assert q.text in prompt and q.options[0].text in prompt and q.context in prompt
    assert expected in prompt
    assert "attached screenshot" not in prompt


@pytest.mark.asyncio
async def test_long_question_and_choices_survive_extraction():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            text = "SQL statement details " * 200
            option = "SELECT long_column FROM example " * 100
            await page.set_content('<div data-question-id="q"><p data-question-text></p><label data-option-id="a"></label><label data-option-id="b">Other</label></div>')
            await page.locator('[data-question-text]').evaluate("(el,t)=>el.textContent=t", text)
            await page.locator('[data-option-id=a]').evaluate("(el,t)=>el.textContent=t", option)
            q = extract(await observe(page))
            assert q.text == text.strip()
            assert q.options[0].text == option.strip()
        finally:
            await browser.close()


def test_select_all_recognized():
    assert is_multi_answer("Select all correct statements.")
    assert is_multi_answer("Choose all correct statements.")


def test_setup_persists_mode(tmp_path):
    from PySide6.QtWidgets import QApplication
    from app.dialogs import SetupWizard
    from app.env_store import load_env
    app = QApplication.instance() or QApplication([])
    dialog = SetupWizard(tmp_path / ".env", {"LLM_PROVIDER": "google-browser"})
    assert dialog.values()["GOOGLE_INPUT_MODE"] == "text"
    dialog._google_input.setCurrentIndex(1)
    dialog.save()
    assert load_env(tmp_path / ".env")["GOOGLE_INPUT_MODE"] == "screenshot"
    dialog.close()


@pytest.mark.asyncio
async def test_text_submission_without_browser_binary(monkeypatch):
    from unittest.mock import MagicMock
    from solver.schemas import AnswerCandidate
    page, google = MagicMock(), MagicMock()
    page.screenshot = AsyncMock(side_effect=AssertionError("Image capture forbidden"))
    page.bring_to_front = AsyncMock()
    google.is_closed.return_value = False
    google.goto = AsyncMock()
    google.bring_to_front = AsyncMock()
    textbox = MagicMock(fill=AsyncMock())
    send = MagicMock(is_enabled=AsyncMock(return_value=True), click=AsyncMock())
    headings = MagicMock(count=AsyncMock(return_value=0))
    def control(role, **kwargs):
        if role == "textbox":
            return textbox
        if role == "heading":
            return headings
        if role == "button" and kwargs.get("name") == "Send":
            return send
        raise AssertionError("Unexpected image upload control")
    google.get_by_role.side_effect = control
    q = Question(text="Which?", options=[AnswerOption(option_id="one", text="First")])
    monkeypatch.setattr("browser.observer.observe", AsyncMock(return_value=object()))
    monkeypatch.setattr("perception.question_extractor.extract", lambda _: q)
    solver = GoogleBrowserSolver(Settings(google_input_mode="text"))
    solver.bind(page, lambda: False)
    solver.google_page = google
    solver._check = AsyncMock()
    solver._resolve_answer = AsyncMock(return_value=AnswerCandidate(selected_option_id="one"))
    assert (await solver.solve(q)).selected_option_id == "one"
    page.screenshot.assert_not_awaited()
    google.bring_to_front.assert_not_awaited()
    page.bring_to_front.assert_awaited_once()
    google.expect_file_chooser.assert_not_called()
    textbox.fill.assert_awaited_once_with(answer_prompt(q, include_image=False))
    send.click.assert_awaited_once()
    assert google.goto.await_args.args[0] == "https://www.google.com/aimode?hl=en"


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["text", "screenshot"])
async def test_both_modes_share_ten_second_recovery(monkeypatch, mode):
    from unittest.mock import MagicMock
    from solver.google_browser import REPLY_WAIT_SECONDS
    assert REPLY_WAIT_SECONDS == 10
    q = Question(text="Select two.", multi_answer=True, required_count=2,
                 options=[AnswerOption(option_id="one", text="First"),
                          AnswerOption(option_id="two", text="Second")])
    solver = GoogleBrowserSolver(Settings(google_input_mode=mode))
    solver._check = AsyncMock()
    solver._is_generating = AsyncMock(return_value=False)
    solver.google_page = MagicMock()
    # First reply never appears. The second reply is complete.
    headings = solver.google_page.get_by_role.return_value
    headings.count = AsyncMock(return_value=2)
    reply = headings.last.locator.return_value
    reply.locator.return_value.all_inner_texts = AsyncMock(return_value=["A,B"])
    reply.get_by_role.return_value.count = AsyncMock(return_value=1)
    reply.get_by_role.return_value.first.is_visible = AsyncMock(return_value=True)
    solver._submit_followup = AsyncMock(return_value=1)
    # Deadline expires at ten seconds, then the corrective response is read.
    from types import SimpleNamespace
    clock = iter([0, 10, 10, 10.1, 10.2])
    monkeypatch.setattr("solver.google_browser.time", SimpleNamespace(monotonic=lambda: next(clock)))
    answer = await solver._resolve_answer(q, 0)
    assert answer.selected_option_ids == ["one", "two"]
    solver._submit_followup.assert_awaited_once()
    prompt = solver._submit_followup.await_args.args[0]
    assert "exactly 2 distinct letters" in prompt
    assert "No explanation" in prompt
    assert q.text in prompt
