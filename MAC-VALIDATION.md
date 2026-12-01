# macOS adaptation validation

Base: https://github.com/Mukul-Gahlawat/oracle, archive revision 42ae88b.
Validation performed on Linux, Python 3.12.

Passed:
- bash -n for both .command launchers.
- Python compileall for the complete source tree.
- 16 existing desktop tests, including offscreen Qt window/setup checks.
- 3 added regression tests: system/per-user Mac Chrome discovery,
  missing Chrome handling, and native Mac browser-cache path.
- ZIP integrity and executable mode checks for both Mac launchers.

Not verified here:
- Native macOS GUI rendering, Finder launch/Gatekeeper behavior.
- Dependency installation on Intel/Apple Silicon Macs.
- Actual macOS Chrome launch and live Google/Oracle workflows.

No prebuilt .app or macOS installer is included. Run setup locally on the Mac.
