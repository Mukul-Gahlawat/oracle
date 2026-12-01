# Google AI Mode: text-only option

Background update:
- Text mode restores the quiz tab as soon as the Google tab is created and does
  not explicitly activate Google while sending or reading answers. Chrome may
  briefly show a newly created tab. The Google tab remains open for review.
- Replies must be only A, B, etc., or comma-separated letters for multiple answers.
- Each response has a 10-second polling deadline. If no usable reply arrives,
  a corrective message is sent, up to twice. UI operations can add latency.
- Screenshot mode keeps its existing visible-tab behavior and shares the same
  strict parser and retry loop.
- Sign-in/verification requests stop the run for you to resolve.

New default: the app reads the current question and all extracted choices from
the webpage and sends them as text to Google AI Mode. It does not capture or
upload a question image in this mode. Questions are processed one at a time.

In Setup choose:
- Provider: google-browser
- Google input: Text only — question and all choices

Save before starting a run. The same switch is in Settings > Model as
GOOGLE_INPUT_MODE: text or screenshot. Choose screenshot to restore the earlier
image-upload behavior. Windows and Mac Google launchers use the Google provider.

The prompt requests exactly one answer, the stated number of answers, or all
correct answers as the question requires. Invalid replies trigger the existing
two corrective follow-ups. An invalid or missing final answer stops the run;
the app cannot force Google to answer or guarantee correctness.

Text comes directly from the webpage, not OCR. Image-only text, diagrams, and
unlabeled image choices are not transcribed. Use screenshot mode for those.
The choice solver supports 1–26 options. Local run screenshots may still be
saved by other app features; text mode disables image uploads to Google.

## Windows
Extract the entire ZIP, install Python 3.10+ and Google Chrome.
Run SETUP-WINDOWS.bat once, then START-GOOGLE.bat.

## macOS
Extract the entire ZIP, install Python (3.12 recommended) and Google Chrome.
Run SETUP-MAC.command once, then START-GOOGLE-MAC.command.
See README-MAC.md for Terminal launch instructions if double-click is blocked.

## Updating
Extract into a new folder and run setup there. Optionally copy your old .env
and artifacts folder to retain settings/history/browser login, with both app
and dedicated browser closed. Do not copy an old .venv folder.
Open Setup and save Text only. Native Windows/macOS operation and live Google
UI compatibility have not been tested in this Linux environment.

Base: repository snapshot 42ae88b plus the macOS adaptation from this chat.
Both archives contain source, dependencies list, and launchers, not compiled apps.
