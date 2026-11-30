"""Regression checks for corrective prompts, bounded retries and fresh replies."""
from unittest.mock import AsyncMock, MagicMock

import pytest

from config import Settings
from solver.google_browser import GoogleBrowserSolver, GoogleBrowserStopped, GoogleReplyUnreadable, retry_prompt
from solver.schemas import Question, AnswerOption


def question(**kwargs):
    return Question(text="Which option?", options=[AnswerOption(option_id="first", text="One"),
                    AnswerOption(option_id="second", text="Two")], **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("responses, expected_retries", [(["B"], 0), (["The answer is B", "B"], 1),
                          (["Z", "UNKNOWN", "B"], 2), (["", "B"], 1)])
async def test_format_recovery(responses, expected_retries):
    solver = GoogleBrowserSolver(Settings())
    solver._read_reply = AsyncMock(side_effect=responses)
    solver._submit_followup = AsyncMock(side_effect=[1, 2])
    answer = await solver._resolve_answer(question(), 0)
    assert answer.selected_option_id == "second"
    assert solver._submit_followup.await_count == expected_retries
    assert [call.args[0] for call in solver._read_reply.await_args_list] == list(range(expected_retries + 1))


@pytest.mark.asyncio
async def test_exhausted_retries_stop_without_answer():
    solver = GoogleBrowserSolver(Settings())
    solver._read_reply = AsyncMock(side_effect=["B because", "Z", "UNKNOWN"])
    solver._submit_followup = AsyncMock(side_effect=[1, 2])
    with pytest.raises(GoogleBrowserStopped, match="after 2 follow-ups"):
        await solver._resolve_answer(question(), 0)
    assert solver._read_reply.await_count == 3
    assert solver._submit_followup.await_count == 2


@pytest.mark.asyncio
async def test_timeout_or_verification_does_not_retry():
    solver = GoogleBrowserSolver(Settings())
    solver._read_reply = AsyncMock(side_effect=GoogleBrowserStopped("verification required"))
    solver._submit_followup = AsyncMock()
    with pytest.raises(GoogleBrowserStopped, match="verification"):
        await solver._resolve_answer(question(), 0)
    solver._submit_followup.assert_not_awaited()


@pytest.mark.asyncio
async def test_stop_before_followup_does_not_send():
    solver = GoogleBrowserSolver(Settings())
    solver._check = AsyncMock(side_effect=GoogleBrowserStopped("Stopped by user"))
    solver.google_page = MagicMock()
    with pytest.raises(GoogleBrowserStopped, match="Stopped by user"):
        await solver._submit_followup("Again")
    solver.google_page.get_by_role.assert_not_called()


@pytest.mark.asyncio
async def test_waits_for_new_reply_instead_of_reusing_old_one(monkeypatch):
    solver = GoogleBrowserSolver(Settings())
    solver._check = AsyncMock()
    solver._is_generating = AsyncMock(return_value=False)
    solver.google_page = MagicMock()
    headings = solver.google_page.get_by_role.return_value
    headings.count = AsyncMock(side_effect=[1, 2])
    reply = headings.last.locator.return_value
    reply.get_by_role.return_value.count = AsyncMock(return_value=1)
    reply.get_by_role.return_value.first.is_visible = AsyncMock(return_value=True)
    reply.locator.return_value.all_inner_texts = AsyncMock(return_value=["B"])
    pause = AsyncMock()
    monkeypatch.setattr("solver.google_browser.asyncio.sleep", pause)
    assert await solver._read_reply(1) == "B"
    assert pause.await_count == 1
    assert reply.locator.return_value.all_inner_texts.await_count == 1


def test_followup_includes_actual_choices_and_multi_answer_count():
    prompt = retry_prompt(question(multi_answer=True, required_count=2), 2)
    assert "exactly 2 distinct letters" in prompt
    assert "A: One\nB: Two" in prompt
    assert "No explanation" in prompt
    assert "UNKNOWN" in prompt


@pytest.mark.asyncio
async def test_idle_unreadable_response_triggers_followup():
    solver = GoogleBrowserSolver(Settings())
    solver._read_reply = AsyncMock(side_effect=[GoogleReplyUnreadable("idle timeout"), "B"])
    solver._submit_followup = AsyncMock(return_value=1)
    result = await solver._resolve_answer(question(), 0)
    assert result.selected_option_id == "second"
    assert solver._submit_followup.await_count == 1


@pytest.mark.asyncio
async def test_stable_answer_without_copy_button(monkeypatch):
    from types import SimpleNamespace
    solver = GoogleBrowserSolver(Settings())
    solver._check = AsyncMock()
    solver._is_generating = AsyncMock(return_value=False)
    solver.google_page = MagicMock()
    headings = solver.google_page.get_by_role.return_value
    headings.count = AsyncMock(return_value=1)
    reply = headings.last.locator.return_value
    reply.locator.return_value.all_inner_texts = AsyncMock(return_value=["Answer: B"])
    reply.get_by_role.return_value.count = AsyncMock(return_value=0)
    clock = iter([0, .1, .1, 5, 5])
    monkeypatch.setattr("solver.google_browser.time", SimpleNamespace(monotonic=lambda: next(clock)))
    monkeypatch.setattr("solver.google_browser.asyncio.sleep", AsyncMock())
    assert await solver._read_reply(0) == "Answer: B"


@pytest.mark.asyncio
@pytest.mark.parametrize("busy", [True, False])
async def test_deadline_recovers_even_when_still_generating(monkeypatch, busy):
    from types import SimpleNamespace
    solver = GoogleBrowserSolver(Settings())
    solver._check = AsyncMock()
    solver._is_generating = AsyncMock(return_value=busy)
    solver.google_page = MagicMock()
    clock = iter([0, 10])
    monkeypatch.setattr("solver.google_browser.time", SimpleNamespace(monotonic=lambda: next(clock)))
    with pytest.raises(GoogleReplyUnreadable, match="10 seconds"):
        await solver._read_reply(0)
