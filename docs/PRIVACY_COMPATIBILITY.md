# Privacy and compatibility verification

## Current evidence

The [QA report](QUALITY.md) covers consent, one-time use of a provider, cancellation, timeouts, URL and response handling, local recovery and manual transfer. Tests use synthetic entries and simulated providers. Testing the actual system services remains a release gate.

Android disables automatic cloud and device transfer in the [backup configuration](https://developer.android.com/identity/data/autobackup). Check device-specific restore behavior separately from the app’s file export and import.

## Device matrix (pending manual evidence)
| Platform | Minimum and representative | Verify |
| --- | --- | --- |
| Android | 8 (API 26), 12 (31), 13 (33), 15 (35), 16 (36) | Cold start, keyboard/insets, offline use, file picker, notification denial/grant, backup, update, usage access, optional local voice |
| Windows | 10 and 11 x64, supported WebView2 | Install/portable, tray, startup, widgets, permissions, export/import, offline operation |
| Shared UI | 320, 360, 390, 768 and 1280 px | Navigation, overflow, keyboard, reduced motion, contrast, screen-reader labels |

## Privacy release gates
- [ ] Verify zero external requests without opt-in on actual devices (excluding local host health checks).
- [ ] Verify the optional provider flow on both native runtimes against a controlled endpoint, including CORS and timeout handling.
- [ ] Check Android backup exclusion and manual transfer.
- [ ] Complete privacy policy public hosting and truthful Play Data safety/health declarations with responsible publisher.
- [ ] Verify native permissions, app signing, signed upgrade and device compatibility.
- [ ] No stable release until tests and device evidence are reviewed.

PIN is a UI lock, not encryption. No real accounts, API credentials or sensitive entries are used in automation.
