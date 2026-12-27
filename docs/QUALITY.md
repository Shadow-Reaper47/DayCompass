# DayCompass quality report · 0.5.0

[Release notes](releases/v0.5.0.md) · [Run locally](BUILD.md) · [GitHub checks](https://github.com/Shadow-Reaper47/DayCompass/actions/workflows/quality.yml?query=branch%3Arelease%2F0.5.0) · [Illustrated history](DayCompass-Development-History.pdf)

**Scope** · Shared planner, Windows x64 installer and portable executable, Android APK (code 11, minimum API 26, target API 36) and an independently assembled test bundle. Only synthetic journals were used. The published builds are for device verification. Stable distribution and Google Play approval remain open.

## Upgrade risks

- **Android signing** · The RC 5 and 0.5.0 APK certificates differ. Android rejects an in-place update. Export each profile outside app storage before uninstalling, retain the original files, then restore into separate profiles. Each import replaces the selected profile. Uninstalling removes local profiles.
- **Profile continuity** · [The upgrade test](../test_setup.py) extracts the old planner from the tagged RC 5 APK, creates a synthetic journal and reloads 0.5.0 on the same origin. After customizing Today and reloading, the journal, plans, goal credit and running timer remain intact. A second clean browser profile imports the original RC 5 file and resumes the timer. This covers the data format. Native file pickers need separate device testing.
- **Windows** · Exit from the tray before replacing either copy. Both use the same local data folder. Neither binary carries an Authenticode signature.

## Local results

| Area | Result |
| --- | --- |
| Runtime and unit tests | Go module verification, Linux and Windows vet, 2 Linux Go tests (37.5% statement coverage for this host), 33 Node planner tests and 2 Android Java suites passed. |
| Integration | 80 Python unittest cases passed across HTTP, transfer, planning, daily flows, personalization, setup, profiles, accessibility, speech, recovery, privacy and performance. Additional smoke scripts exercised routines and simulated Android and Windows bridges. |
| Transfer | The [two-way file test](../tests/integration/test_transfer.py) preserves profile layout, theme, goals, Unicode notes and an attachment while keeping device permissions local. |
| Privacy | Fixed an intermittent browser-test failure by checking the actual request abort event. The script policy stays in force. Consent, timeout, cancellation and private-field exclusion use a simulated provider. |
| Accessibility | [axe-core](../tests/integration/scan_accessibility.py) reported zero violations in 16 states at each of 360 px dark and 1280 px light. A separate layout check covered 12 screens at five widths and two text sizes without horizontal page overflow. Screen reader behavior remains a manual check. |
| Distribution | Extracted installer payload equals the portable binary. The EXE, APK and test AAB contain identical HTML, voice runtime, samples and notices. APK v2/v3 signature, alignment, DEX bridge, bundletool and [SHA-256 checks](../downloads/SHA256SUMS) passed. |

## Native checks and limits

The [workflow](../.github/workflows/quality.yml) runs Windows unit tests, WebView2 startup from source, portable and installed launches, version checks and removal on a disposable runner. The Android job covers Gradle lint and bundle construction, a clean offline APK launch on Android 16, then an instrumented build that saves an activity and dashboard layout, loads voice assets and verifies a same-key reinstall. Results are reported separately by GitHub for each commit.

Remaining sign-off includes physical Windows and Android devices, assistive technology, native file selection, notification delivery after reboot, platform speech and permission prompts. The [device checklist](PRIVACY_COMPATIBILITY.md) and [publisher checklist](PLAY_RELEASE.md) track those decisions. No production key or store submission is included.

## Performance on this runner

Median synchronous render and layout time in milliseconds on a 390 px Chromium viewport with reduced motion. These are synthetic measurements, excluding startup and painting. The first run includes warm-up effects. They cannot establish a device refresh rate.

| Entries | Today | Week | Calendar | Goals | Timetable | Nova | Filter |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1,200 | 9.05 | 22.95 | 11.70 | 2.65 | 3.20 | 4.00 | 5.25 |
| 5,000 | 5.95 | 13.65 | 7.65 | 1.75 | 1.90 | 2.55 | 3.20 |

## RC 5 baseline

**27 December 2026 · Planning and activity history**

[Release notes](releases/v0.3.0-rc.5.md) · [Reproduce the checks](BUILD.md) · [GitHub Actions](https://github.com/Shadow-Reaper47/DayCompass/actions/workflows/quality.yml)

## What changed during testing

A future date could silently revert to today when adding an activity. Choosing a future day now opens a plan for that date. An early revision also let a manually logged morning activity complete an evening repeat when the morning routine had been skipped. The planner now matches each entry to its nearest occurrence before hiding skipped items. The [duplicate routine regression](../test_planner.py) passed after this correction.

## Local verification

| Area | Evidence |
| --- | --- |
| Planner | [33 unit tests](../tests/unit/planner.test.cjs) cover rating advice, routine matching, overnight blocks, adjacent sessions, the current activity and goal pacing across rest days. |
| Daily use | [10 offline workflow tests](../test_daily_flow.py) exercise the real controls at 360 px with a fixed clock. They cover planning, moving a date, undo and restore, reopening, archive visibility, overlap warnings, tracker units, goal credit and searching or repeating entries without duplicating private notes or files. |
| Host and integration | 2 Go tests, module verification and Go vet for Linux and Windows. 71 Python unittest cases across the HTTP and browser suites, including the 10 daily workflows. Additional smoke runs covered 390 and 1280 px, simulated Android and Windows bridges, and routine adaptation. Both Java test groups passed. |
| Accessibility | [axe-core](../tests/integration/scan_accessibility.py) found zero violations across 13 states at each of 360 px dark and 1280 px light, including the new planning, search, rating and rescheduling dialogs. Automated checks alone cannot establish WCAG conformance. |
| Local dates | At 320 px in Chromium, adding an activity for tomorrow kept the selected day near local midnight in Kolkata and on the US spring and autumn clock change weekends in New York. These were additional test scenarios using simulated local clocks. |
| Packages | The installer payload matched the portable EXE. All four shared web assets matched byte for byte in the EXE, APK and test App Bundle. Android version code 10, API 26 minimum and API 36 target. [Checksums](../downloads/SHA256SUMS) |

## Performance

| Entries | Today | Week | Calendar | Goals | Timetable | Nova | Search filter |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1,200 | 4.95 ms | 13.00 ms | 6.10 ms | 1.10 ms | 1.70 ms | 2.20 ms | 2.10 ms |
| 5,000 | 4.35 ms | 9.95 ms | 4.65 ms | 1.25 ms | 1.60 ms | 1.90 ms | 2.05 ms |

The [benchmark](../tests/integration/benchmark.py) uses synthetic history and a 390 px Chromium viewport with reduced motion. Page figures are median synchronous render and layout times over ten measured runs. Filtering alternates two queries twenty times in an already open search dialog. Only the first 20 results render initially. These timings exclude application startup, keyboard input latency and screen painting. Device performance will vary.

## Remaining checks

Use a disposable profile to verify touch and keyboard input, screen readers, speech output, notifications after sleep, native installation and removal on physical hardware. Exit the Windows tray app before updating. Windows downloads are unsigned. Back up each Android profile outside app storage before removing an earlier test build. Production Android signing and Play review remain open.

## RC 4 baseline

**27 December 2026 · Accessibility, privacy, Nova and app removal**

[Release notes](releases/v0.3.0-rc.4.md) · [Run the checks](BUILD.md) · [GitHub Actions](https://github.com/Shadow-Reaper47/DayCompass/actions/workflows/quality.yml)

| Area | Evidence from local testing |
| --- | --- |
| Keyboard and layout | [Regression suite](../test_accessibility.py) covers skip navigation, dialog names, restoring focus, preserving a typed question and moving through the weekly chart by keyboard after resizing. Chart widths checked at 320, 390, 700, 880, 1000, 1280 and 1600 px. |
| Automated accessibility | [axe-core 4.10.3](../tests/integration/scan_accessibility.py) reported zero violations across nine states at 360 px dark and 1280 px light. The initial scan flagged five missing page headings and 84 undersized chart buttons on the phone. A visual review caught overlapping weekday labels. Narrow cards now use one row per week. |
| Lock and reminders | Simulated inactivity shows a warning, resets on input and eventually locks. An activity draft is available after PIN entry. Cancelling a pending PIN change leaves the lock unchanged. Notification titles can be hidden without a PIN. |
| Optional AI | [Privacy tests](../test_privacy.py) cover consent, cancellation, response size, timeout, untrusted URL rejection and the contents of a mock request. A script digest check runs in local QA and CI. |
| Nova | [Voice tests](../test_natural_voice.py) check pack integrity, offline trial text, automatic and manual playback, completion and stop controls, removal and fallback. Real local synthesis produced non-silent 24 kHz audio. An additional live check downloaded the GitHub model and verified its digest. |
| Removal | The [Windows tests](../uninstall_windows_test.go) check installed, portable and missing-helper cases without executing a removal. Simulated Windows and Android bridges verify confirmation, cancellation, backup and preservation of the open journal through the handoff. |
| Packaging | Extracted the Windows installer payload and compared it to the portable executable. Verified identical HTML, audio samples, engine and license files in the EXE, signed test APK and test bundle. Verified APK signature, alignment, DEX and bridge allowlist. |

The automated scan covers setup, Today, Timetable, Calendar, Week, Goals, Nova, Log activity and expanded Settings. Passing it does not establish WCAG conformance. Check with Narrator and TalkBack, real speakers, Android permissions and hardware keyboards. Test the final OS uninstall confirmations on disposable installations with verified backups. Windows builds are unsigned. Android publishing requires a separate production signing and Play review process.

## RC 3 baseline


Local QA passed, including [voice tests](../test_natural_voice.py) for offline preview, corrupt data rejection, local install, 24 kHz speech, restart, stop, removal and device fallback. The installer payload matched the EXE. The EXE, APK and test bundle contain identical voice assets. Physical speaker testing remains open.

## RC 2 baseline

**26 December 2026 · Profile deletion**

[Release notes](releases/v0.3.0-rc.2.md) · [Test source](../test_profiles.py) · [GitHub Actions](https://github.com/Shadow-Reaper47/DayCompass/actions/workflows/quality.yml)

### Changes since RC 1

Six new Chromium regression tests passed using disposable profiles. The tester used the same exported functions and controls as the packaged app. The Android bridge was simulated for the file and reminder checks. Run the full local suite with `bash scripts/qa.sh` or a focused check with `python3 test_profiles.py -v` against the running test host.

| Scenario | Observed result |
| --- | --- |
| Back up, cancel and remove the last profile | Exported a valid .daycompass file. The unchecked form and Cancel retained data. Confirming removed the journal, setup marker, damaged and recovery copies. Guided setup reopened. |
| Delete a PIN-protected Personal profile | A wrong PIN left the journal and snapshots intact. A correct PIN removed the lock and journal. Personal stayed absent after reload. |
| Delete a secondary profile | The surviving profile kept its PIN. Android scheduling switched to that profile. |
| Lock during PIN verification | Verification completed after locking. The pending operation did not remove the data. |
| Cancel with Escape and exercise similar IDs | Two profiles with identical labels and overlapping numeric IDs remained isolated. |
| Fail to open recovery storage | The app displayed an error and retained the journal and directory. |

Visual checks covered narrow phone and desktop layouts, including light and dark themes. The Windows installer payload and embedded planner in both platforms matched the build sources. Hardware checks still need real file pickers, lock and notification behavior. Recovery snapshots and the journal use different storage engines. Cleanup removes the recovery copies first, so an interruption can leave a journal without its snapshots. Export a backup before confirming.

## RC 1 baseline and release gates

**26 December 2026 · Release candidate for device testing**

[Pull request #6](https://github.com/Shadow-Reaper47/DayCompass/pull/6) · [Passing CI run](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51978188297) · [Performance results](PERFORMANCE.md) · [0.2.3 baseline](qa/0.2.3-baseline.md)

The code and downloads at `4c0e174` passed the Linux, Windows and Android jobs. The same embedded planner was verified inside the Windows executable and Android APK. **Production approval remains open** pending physical device testing, release signing, the privacy review and publisher checks.

## Test results

All fixtures used synthetic profiles. Test counts in different environments overlap. Repeating a test does not add to its count.

| Layer | Result | Evidence and scope |
| --- | --- | --- |
| Planner logic | 28 passed, 0 skipped | [Node tests](../tests/unit/planner.test.cjs) for scoring, matching, calendar boundaries, recovery, goals and quiet hours |
| Native Go | 2 passed on Linux, 13 passed on Windows x64 | [Linux CI](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51978188297/job/160708302844) · [Windows CI](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51978188297/job/160708302467) runs native tests three times and starts a freshly built app with real WebView2 |
| Android logic | 2 Java suites passed | [Reminder queue and export files](../tests/android) on a host JVM |
| Host and transfers | 5 HTTP tests and 2 transfer tests passed | [Integration tests](../tests/integration) for routing, offline backups, linked goals, attachments, midnight and scheduling with simulated bridges |
| Shared planner | 12 planner, 6 setup, 6 recovery, 7 privacy and 2 performance tests passed | Chromium, disposable profiles, simulated speech and provider responses |
| End-to-end scenarios | Passed | [Phone and desktop smoke tests](../smoke.py), [native bridge simulations](../test_v02.py) and [routine edits](../test_routines.py) |
| Android runtime | Passed | [API 36 job](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51978188297/job/160708302824) installed a debug APK, turned off Wi-Fi and mobile data, saved an entry, backgrounded the app, stopped it, reinstalled the same build with data retained and checked the restored entry in Today |
| Packaging | Passed | Go module verification, Linux and Windows vet, NSIS payload comparison, APK alignment, signature, bridge allowlist, DEX checks, Gradle lint, app bundle validation and [download checksums](../downloads/SHA256SUMS) |

Local Go statement coverage was **42.9%** on Linux and **27.9%** in the Windows test binary under Wine. These figures describe different build targets and exclude the JavaScript, Java, installer and device integration paths. The real Windows runner separately confirmed the embedded page reached `Planner ready`.

## Setup acceptance checks

| User action | Verified behavior |
| --- | --- |
| Continue with an empty answer | A blank optional step explains the consequence and offers **Skip this step**. Required categories, days for selected routines and matching PINs still block invalid input. |
| Leave the weekly goal empty | The title says **optional**. Minutes are required only with a title. No empty goal is created. |
| Choose prayer times | The selector says **Religion (optional)**. Example times are editable. Daily care uses clearer names and retains existing completion keys. |
| Try Nova | The example uses the selected tone without enabling speech or asking for microphone input. Changing tone or leaving the step stops playback. A simulated voice failure shows inline guidance. |
| Customize appearance | Setup and Settings group System, Light and Dark separately. Animation replay respects disabled and reduced motion. |
| Review choices | At 320 × 568, 844 × 390 and 1280 × 800 only the question area scrolls. The footer stays accessible. Back after an invalid PIN edit cannot save that edit. |
| Keep using an existing profile | Existing data bypasses first-run setup. Cancelling guided setup preserves the saved profile. The tour can be replayed. |

See [the six setup scenarios](../test_setup.py). The voice assertions check the messages sent to the native bridges. Listening to output on supported hardware remains a manual check.

## Findings and disposition

| ID | Finding | Disposition |
| --- | --- | --- |
| QA-001 | Malformed local data could prevent startup | Fixed and regression tested. Preserve the source, keep a damaged PIN locked and offer explicit recovery. Test low-storage recovery on devices. |
| QA-002 | Disposable Android certificate and unsigned Windows downloads | Open for production. Export before uninstalling. Test upgrades with the actual release key. |
| QA-003 | Branch checks lacked server enforcement | Three CI jobs now run on pull requests. GitHub denied administrative writes. An administrator must [activate the rules](BRANCH_PROTECTION.md). |
| QA-004 | Pending provider requests could return after input changes | Fixed. Tests cover consent, payload limits, edits, close, timeout and rejected responses. Real provider compatibility and cost vary. |
| QA-005 | PIN and recovery files | The PIN restricts the interface. Journal data and backup files remain unencrypted. See [privacy](PRIVACY.md). |
| QA-006 | Distribution license | A root license has not been selected. The owner decides which reuse rights to grant. |
| QA-007 | Shared UI and logic in one file | Regression tests cover the embedded page. Isolating more logic remains a maintainability improvement. |
| QA-008 | Windows startup and reminder reliability | Tested launch requests during startup, usage opt-out, voice cancellation, overdue reminders and profile isolation. Physical tray, audio and notification delivery remain open. |
| QA-009 | Slow weekly rendering | Paired 5,000-entry median fell from 51.60 to 14.75 ms. [Method and limitations](PERFORMANCE.md) include a small regression in one Goals sample. |

### Investigated failures

- Earlier runs surfaced [a Linux failure](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51947208800) and [a Windows test failure](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51947564953). The original logs were unavailable. Added diagnostic annotations and repeated the Windows tests. No definitive cause is assigned to those two failures.
- The Android SDK tools initially used different virtual device directories. After setting a shared directory, [the next run](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51977550722) saved an entry but could not verify it after immediate instrumentation shutdown and reinstall. The test now backgrounds the activity and allows five seconds for asynchronous WebView writes before ending instrumentation. The check still requires the saved profile, entry and visible text. **An abrupt process kill immediately after a save remains a data durability risk to investigate.**

## Reproduce and release

Run the [build instructions](BUILD.md), then `bash scripts/qa.sh` from the repository root. The script writes logs under `test-results/`. Use the [workflow](../.github/workflows/quality.yml) for real Windows startup and Android instrumentation. Run `bash bundle.sh test` to validate a disposable test bundle. Keep passwords, personal journals and signing keys out of test evidence.

Before promoting a build, complete the [device matrix](PRIVACY_COMPATIBILITY.md) and [Play checklist](PLAY_RELEASE.md). Record the version, hardware, OS, WebView, steps and observed outcome. If a release shows a startup or data regression, suspend distribution, preserve a profile export and reproduce with a synthetic case before attempting rollback. Avoid uninstalling an Android build with the only copy of the data.
