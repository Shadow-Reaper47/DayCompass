# DayCompass — quality assurance baseline

**Assessment date:** 2026-12-26 | **Version:** 0.2.3 preview  
**Audited revision:** `ba9fa05afa7b50d404e7325c26cd4a31470711c0`  
**Release gate:** Not approved for stable distribution; preview testing only.

## Executive summary

Reviewed the repository structure, release/build documentation, existing automated suites, and selected core source paths. The project already has a substantial offline planner, Go native tests and Chromium regression scripts. The baseline main branch had no protected status checks, no workflow files, and no recorded Actions runs. Existing release notes report passing tests, but are not independent execution logs for this audit.

### Independent execution evidence

Fourteen isolated checks were executed against the exact retrieved JavaScript function bodies with synthetic in-memory state and dependencies. **13 passed, 1 failed.** These were unit-level checks, not browser or native device runs.

| Area | Passed | Failed |
| --- | ---: | ---: |
| Nova scoring: goal alignment, rating, duration boundary, historical ratings, essential care and Unicode matching | 7 | 0 |
| Routine matching: nearest, explicit link, category, tie and single assignment | 5 | 0 |
| Storage loading: valid profile and malformed JSON | 1 | 1 |
| Total | 13 | 1 |

Correction: the earlier isolated Go/HTTP fixture results were not backed by independently verified execution logs and are withdrawn. Subsequent GitHub Actions run 51915644380 independently verified Go tests on Linux and Windows and Windows compilation/vet, along with all three published package checksums and the embedded APK page. Browser prerequisites failed because the runner moved to Ubuntu 26.04 (unsupported by the pinned Playwright). Artifact uploads failed because the repository account reached its storage quota. Full browser and HTTP checks were skipped in that run.

The failing storage check supplied malformed JSON to `readData()`; the unhandled parse exception prevents initialization. The new Node suite reproduces these cases; the known failure is marked TODO, not represented as a pass. Do not treat a green CI status as resolution of this finding.

### Automated test matrix

| Suite | Scope | Evidence at baseline |
| --- | --- | --- |
| Go unit tests | Desktop settings, usage data and midnight rollover | Passed on Linux and Windows (run 51915644380) |
| Win64 callback test | COM callbacks and navigation denial with mock object | Source reviewed; Windows runner required |
| Node planner unit tests | Exact pure planner logic with isolated synthetic state | 13 pass / 1 known fail in direct checks; new runner pending |
| HTTP integration | Real loopback host, embedded page, status and security headers | Pending: baseline browser setup failed before HTTP integration |
| smoke.py | Offline logging, goals, adaptation, backup, mock provider | Source reviewed; pending independent run |
| test_v02.py | Mock Windows/Android bridges, reminders, calendar, profiles, voice | Source reviewed; pending independent run |
| test_routines.py | Duplicate matching, skips and adaptation | Source reviewed; pending independent run |
| test_planner.py | Planner regression, timer, lock, restore and overnight intervals | Source reviewed; pending independent run |
| test_setup.py | Guided setup, offline configuration, upgrade and tour | Source reviewed; pending independent run |
| APK and download integrity | Published files, hash and embedded page | CI checks added; pending execution |
| Real Windows and Android devices | Native integrations, install/update, accessibility and battery | Not tested in this audit |

## Findings and corrective actions

| ID | Severity | Finding | Required action |
| --- | --- | --- | --- |
| QA-001 | High | Invalid JSON in active local storage causes uncaught startup error (reproduced). | Preserve original data; offer recovery from valid snapshots or export; add browser reload regression. |
| QA-002 | High for stable release | Android preview uses a new test signing certificate; updates may require uninstalling, which deletes local data. Windows builds unsigned. | Establish secure persistent Android signing and a documented upgrade test; keep Windows preview warnings, evaluate signing before stable release. |
| QA-003 | Medium | No CI history or required checks at audited revision. | Review proposed workflow, obtain successful runs, then enable required checks if account/repository plan supports them. |
| QA-004 | Medium | Provider integration supports a chat-completions-shaped endpoint and runtime-dependent browser AI, not every AI; real provider compatibility and free access are unverified. | Publish supported adapters and test failure, timeout, CORS, explicit data consent and offline fallback. Never require paid API access. |
| QA-005 | Medium | PIN is a UI lock, not encryption. Corrupted storage and snapshot recovery need real-device testing. | Retain plain-language privacy warnings; verify isolation, recovery and export on devices. |
| QA-006 | Medium | No root license file at baseline; repository is private. | Owner must choose a license before public open-source distribution. Do not silently select one or change repository visibility. |
| QA-007 | Medium | Large shared HTML/JS file couples UI and business logic. | Gradually extract pure logic without breaking the embedded offline bundle; expand unit and accessibility tests. |

## Requirements traceability

- Offline planning and Nova: implemented using deterministic local rules; browser tests exist. A general-purpose offline LLM is not claimed.
- Calibration: guided setup is offline; optional external provider/search requires internet. Fully automatic free AI orchestration is not verified.
- No ads, subscription or compulsory account: documented product policy. Confirm package behavior and dependency/network traffic before stable release.
- Time value: protect sleep, meals, recovery and essential care; suggestions are advisory, not a judgment of a person's worth.
- Android APK and Windows EXE: preview files are in the repo; integrity checks do not establish native runtime correctness.
- Privacy: no live provider credentials or real user data should enter tests.

## Release criteria

- [ ] All required CI jobs green at the release commit, with logs and test artifacts.
- [ ] Resolve QA-001 and verify non-destructive recovery from malformed data.
- [ ] Verify Windows 10/11 x64 real WebView2 launch, tray, restart, hotkey, widget and uninstall.
- [ ] Verify Android 8+ installation, permissions, reminder behavior, restart, backup and upgrade with consistent signing.
- [ ] Verify cross-platform backup transfer and data preservation.
- [ ] Test offline operation, provider error paths, keyboard navigation, screen reader basics, contrast and reduced motion.
- [ ] Confirm checksums, build provenance, known limitations and release notes.

## Repeatability and evidence

Run the commands in CONTRIBUTING.md. The proposed CI runs on pull requests and manual dispatch, records Go coverage and test logs in Actions job summaries, and performs Windows compile/tests and packaged APK checks. Actual workflow results are authoritative; this document does not assign an invented coverage percentage or claim unexecuted tests passed. Real device sign-off remains manual.

## Stabilization increment (QA-001)

Added a non-destructive recovery screen for corrupt active profiles. The planner cannot write defaults over a damaged profile; recovery requires an explicit valid snapshot/file and confirmation, and preserves the original in a separate local key before replacing the active profile. PIN-protected profiles must unlock first. Recovery tests now include malformed JSON, malformed structure, export, import and PIN gating. CI is pinned to Ubuntu 24.04 and uses job summaries rather than quota-limited artifact uploads. Published preview APK verification compares against the tagged source, not unreleased changes. New results remain pending until the latest workflow completes.
