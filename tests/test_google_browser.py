"""No Google traffic: parser cases and a local imitation of the observed UI."""
import os
from pathlib import Path

import pytest
from playwright.async_api import async_playwright

from config import Settings
from solver.google_browser import GoogleBrowserSolver, GoogleBrowserStopped, parse_answer
from solver.schemas import Question, AnswerOption
from browser.observer import observe
from perception.question_extractor import extract
from browser.executor import execute, Action, ActionType


def question(**kw):
    return Question(text="Which?", options=[AnswerOption(option_id="id_71", text="First"),
                    AnswerOption(option_id="id_94", text="Second")], **kw)


def test_maps_position_to_actual_id():
    assert parse_answer("B", question()).selected_option_id == "id_94"


@pytest.mark.parametrize("answer", ["B because it is correct", "UNKNOWN", "C", "A,B", "B,B", "", "Answer: B", "b"])
def test_rejects_ambiguous_or_invalid_answers(answer):
    with pytest.raises(GoogleBrowserStopped):
        parse_answer(answer, question())


def test_multi_answer_and_count():
    q = question(multi_answer=True, required_count=2)
    assert parse_answer("A,B", q).selected_option_ids == ["id_71", "id_94"]
    with pytest.raises(GoogleBrowserStopped):
        parse_answer("A", q)


GOOGLE_FIXTURE = '''<!doctype html><html><body>
<button aria-label="Add files, tools, and select a model" onclick="document.querySelector('#add').hidden=false">+</button>
<button id="add" hidden onclick="document.querySelector('input').click()">Add images</button>
<input type="file" hidden onchange="document.querySelector('#send').disabled=false">
<textarea aria-label="Ask anything"></textarea>
<button id="send" disabled onclick="document.body.insertAdjacentHTML('beforeend', document.querySelector('#reply-template').innerHTML)">Send</button>
<template id="reply-template"><div><h3>AI Mode reply for image</h3><span data-subtree="aimfl">ANSWER</span>
<p>Would you like more questions?</p><button>Copy text</button></div></template>
</body></html>'''


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["valid", "ambiguous", "changed", "cancelled", "blocked"])
async def test_upload_read_and_select_locally(mode):
    async with async_playwright() as pw:
        chromium = os.getenv("TEST_CHROMIUM_EXECUTABLE")
        browser = await pw.chromium.launch(headless=True, **({"executable_path": chromium} if chromium else {}))
        try:
            page = await browser.new_page()
            await page.goto((Path(__file__).parent / "fixture/quiz.html").as_uri())
            q = extract(await observe(page))
            assert q is not None
            answer = "B" if mode != "ambiguous" else "B or A"
            html = GOOGLE_FIXTURE.replace("ANSWER", answer)
            if mode == "blocked":
                html = '<body>Our systems have detected unusual traffic</body>'
            await page.context.route("https://www.google.com/**", lambda route: route.fulfill(body=html, content_type="text/html"))
            solver = GoogleBrowserSolver(Settings(google_input_mode="screenshot"))
            solver.bind(page, lambda: mode == "cancelled")
            if mode == "changed":
                q.text = "A different question"
            if mode != "valid":
                with pytest.raises(GoogleBrowserStopped):
                    await solver.solve(q)
                assert await page.locator('input:checked').count() == 0
            else:
                candidate = await solver.solve(q)
                assert candidate.selected_option_id == "b"
                upload = solver.google_page.locator('input[type="file"]')
                assert await upload.evaluate('(e) => e.files[0].type') == "image/png"
                assert await upload.evaluate('(e) => e.files[0].size') > 100
                result = await execute(page, Action(type=ActionType.SELECT_OPTION, option_id=candidate.selected_option_id))
                assert result.ok
                assert await page.locator('input:checked').count() == 1
        finally:
            await browser.close()


def test_excludes_google_answer_tabs_on_restart():
    from browser.session import _is_answer_tab, _pick_existing_page
    from types import SimpleNamespace
    google = SimpleNamespace(url="https://www.google.com/search?udm=50&q=hello")
    oracle = SimpleNamespace(url="https://academy.oracle.com/course")
    assert _is_answer_tab(google.url)
    assert _pick_existing_page([google, oracle], []) is oracle
    assert not _is_answer_tab("https://academy.oracle.com/?q=google.com")
