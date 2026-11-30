# Reliability review — 30 November 2026

151 automated checks passed and the test process exited successfully.
Python compilation checks also passed.

Coverage includes answer parsing, Google retry limits, result navigation,
Save Progress after completed quizzes, progress-based section selection,
bounded section revisits, CDP tab reuse, state transitions, storage,
settings saves, dialog controls, worker completion and window shutdown.

The Run, History and Settings screens were rendered and visually inspected
using Qt's offscreen platform at 1060x720 and 900x650.

Fixed in this review
- Repeated section visits now stop after max(2, MAX_RETRIES + 1) attempts
  without a progress increase. Increasing progress resets this count.
- Recovery budgets are scoped to the page/question. A page change during
  recovery resumes observation without spending the old page's retry budget.
- Restarting a CDP run reuses an existing course tab instead of duplicating it.
- The UI waits for the worker thread to finish before releasing it or closing.
- Stop requests received during startup are forwarded to the controller.
- Failed settings saves do not change the process environment.
- Settings and setup changes are blocked while a run is active.
- Dialog accept/reject callbacks no longer retain dialogs through lambdas.
  This fixed a reproducible Qt crash during shutdown in the test environment.
- Delayed setup prompts are cancelled when the window closes.
- Long status and settings-path labels wrap instead of clipping.
- Connection help works with custom ports.

Limits
The full live Google/Oracle browser journey was not tested. Chromium is absent
in this environment. Windows installer execution, Windows-specific rendering
and all Python/dependency combinations remain unverified. The ZIP contains the
full Python application and Windows scripts, not a compiled Windows executable.
