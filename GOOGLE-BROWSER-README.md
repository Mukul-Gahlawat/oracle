# Google screenshot edition — personal source version

This modification uses Google Search **AI Mode in Chrome**, not an API or a local model.
It takes a screenshot of the course page, uploads it, sends a letter-only prompt,
reads Google's answer, maps the letter to the extracted option ID, then uses the
original app's selection/submission workflow. No API key is needed in this mode.

## Windows setup

1. Install Python **3.10 or newer with compatible dependency releases** from python.org and Google Chrome from Google's official site.
2. Extract this entire ZIP to a folder. Run `SETUP-WINDOWS.bat` once.
3. Run `START-GOOGLE.bat`. In first-time setup select `google-browser`; leave API keys blank.
4. Click **Open Oracle Academy**. Log in yourself in the Chrome window it opens,
   then navigate to My Classes for automatic continuation across modules and courses. This is a separate browser profile, so
   your usual Chrome sign-in may not be present.
5. Start with **Dry run** checked: the app uploads the image and gets an answer,
   then stops before selecting/submitting. Dry run still sends the screenshot to Google.
6. To apply answers, clear **Dry run** and press **Start**. Enable **Require approval**
   if you want to review each submission. Otherwise the inherited workflow submits
   automatically and can advance through courses. **Stop** cancels the run; an active
   UI operation may take up to its timeout to return.

If Google needs sign-in, verification, consent, or a layout differs, the run stops.
Resolve the prompt yourself in that same Chrome window, return to the Oracle tab,
and press Start again. The app does not solve verification challenges or retry them.
Use Google in English: this adapter uses the English control labels inspected during development.

## Answer handling

- Single answer: requests and accepts `B` (one letter).
- Multiple answers: requests and accepts `A,C`; validates the required count when known.
- Typed answers, more than 26 options, unclear extraction, unsupported UI, missing answer
  markup, out-of-range letters, prose, or contradictory responses stop without guessing.
- The prompt includes an explicit letter-to-option-text mapping. It does not assume
  that the page's internal IDs are A/B/C/D.
- It reads only the observed AI answer subtree, after the response Copy button appears or idle text stabilizes for four seconds.
  Google's separate follow-up suggestion is excluded. A Google layout change can break this.
- It checks that the question/options haven't changed while waiting for Google's reply.

## Data and limitations

Each full course-page screenshot and the extracted question/options are sent to Google.
Keep unrelated or private information off that page. Uploaded screenshot bytes are held
in memory, but the original app can independently retain diagnostic screenshots and run
history locally. Google's own retention rules also apply.

This is an experimental browser adapter, not an official Oracle or Google integration.
It cannot guarantee answer correctness, Google availability, or compatibility with every
Oracle layout. A clean answer letter is a format check, not proof that the answer is correct.
No Google keys, paid API credits, local AI installation, or anti-bot bypass are used.

## Provenance

Original project: https://github.com/Ronitdoes/oracle-course-automation
Base commit: b817525b1fc68d448faa0595389cc405585b4bd3
The original authors retain ownership of their code. No upstream LICENSE file was
present at inspection; this archive does not grant a new license to their code.
Modifications: `solver/google_browser.py`, solver/controller integration, desktop provider
selection and defaults, Windows launchers, tests, and this guide. No remote repo was modified.

See `VALIDATION.md` for the checks actually performed and their limits.

## V3 update

No usable reply within 10 seconds triggers a corrective prompt, with at most two follow-ups. A visible Stop control is clicked first if generation is stalled. Connected Chrome tabs remain open after the run. See UPDATE-INSTRUCTIONS.txt for installation and course-continuation details.
