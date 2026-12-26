# Privacy and compatibility verification

## Current evidence
- Run [51917097965](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51917097965): Linux and Windows passed, including the original consent smoke tests. Android failed before compilation because sdkmanager was absent from the runner.
- This increment provisions Android command-line tools explicitly and introduces privacy regression checks for no-consent, changed endpoint, one-time consent, minimized payload, key non-persistence, invalid provider response and rejected unsafe URL schemes/credentials. All new checks require a fresh CI result.
- Android backup configuration disables automatic cloud and device transfer (see https://developer.android.com/identity/data/autobackup). Manual user exports remain supported; test real devices for OEM behavior.

## Device matrix (pending manual evidence)
| Platform | Minimum and representative | Verify |
| --- | --- | --- |
| Android | 8 (API 26), 12 (31), 13 (33), 15 (35), 16 (36) | Cold start, keyboard/insets, offline use, file picker, notification denial/grant, backup, update, usage access, optional local voice |
| Windows | 10 and 11 x64, supported WebView2 | Install/portable, tray, startup, widgets, permissions, export/import, offline operation |
| Shared UI | 320, 360, 390, 768 and 1280 px | Navigation, overflow, keyboard, reduced motion, contrast, screen-reader labels |

## Privacy release gates
- [ ] Verify zero external requests without opt-in on actual devices (excluding local host health checks).
- [ ] Verify optional provider CORS, timeout, cancel/failure, no credential persistence and consent reset.
- [ ] Check Android backup exclusion and manual transfer.
- [ ] Complete privacy policy public hosting and truthful Play Data safety/health declarations with responsible publisher.
- [ ] Verify native permissions, app signing, signed upgrade and device compatibility.
- [ ] No stable release until tests and device evidence are reviewed.

PIN is a UI lock, not encryption. No real accounts, API credentials or sensitive entries are used in automation.
