# Text-mode validation

Validated on Linux with Python 3.12.
- 64 targeted non-browser tests passed.
- Tested the entire text submit path with mocked browser controls: navigates to
  Google AI Mode, sends full prompt, never captures/uploads an image.
- Tested one-answer, exact-count, and select-all prompts, long prompt contents,
  saved UI selection, strict parsing, bounded retries, and Mac discovery.
- Python compilation and both Mac shell syntax checks passed.
- Browser integration tests are included, but 8 could not run successfully:
  the environment's Chromium binary is missing and browser download returned
  HTTP 403. These are environment failures, not successful integration checks.
- Native Windows/macOS launch and real Google UI flow remain unverified.
- Archive integrity and Mac launcher executable modes checked.

Background update: mocked tests verify quiz focus restoration without Google
activation, and a simulated 10-second deadline followed by an option-only
corrective response for both text and screenshot settings. Browser integration
tests were not rerun; native focus behavior and live Google remain unverified.
