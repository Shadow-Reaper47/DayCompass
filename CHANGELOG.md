# Changelog

## [0.5.0](docs/releases/v0.5.0.md) · Personalization and upgrade checks

### Moving to DayCompass 0.5.0

The dashboard, Quick actions, monthly trends and Nova conversation from the 0.4 preview are together in the Windows and Android downloads. Pages 7 and 8 show where to find them.

![Arrange Today](docs/history/customize-today.png) ![Review a month](docs/history/trends.png) ![Talk with Nova](docs/history/nova.png)

- **Back up first** Export each profile in Settings > Backup & restore. Give each file its own name, keep it outside app storage and check it before removing an older copy. Backups contain plain-text notes.
- **Install or restore** On Windows, exit from the tray before updating. Android cannot update over RC 5 because the signing certificates differ. Removing an APK erases local profiles. Import each backup into a separate profile on the new installation.
- **Quality checks** New tests cover RC 5 upgrades, dashboard settings and request cancellation under the existing security policy. Windows builds are unsigned. Android uses a test certificate. Physical device checks and permanent Android signing remain open.

[Quality report](docs/QUALITY.md) · [Shortcuts and layouts](docs/PERSONALIZATION.md)

## [0.4 preview](https://github.com/Shadow-Reaper47/DayCompass/pull/11) · Personalization and trends

### Make Today your own

Pull request #11 introduced these features after RC 5. The 0.5.0 downloads include the controls shown here.

![Today after dark](docs/history/home-night.png) ![Card order and visibility](docs/history/customize-today.png) ![Quick actions](docs/history/quick-actions.png)

- **Arrange your day** Select Customize Today. Drag a handle or use the arrows, hide cards and choose quick buttons. Save a compact, comfortable or detailed layout for each profile. Restore defaults lets you start again.
- **Set the pace** Settings now previews themes, including AMOLED, accent colors, text sizes, spacing and animation speed. Performance mode turns off the scenery and motion. You can also hide the daily encouragement.
- **Use the keyboard** Ctrl + K opens Quick actions. Alt + 1 through 6 switches pages. Alt + L opens a log, Alt + P plans a session and Ctrl + Shift + F searches history. Ctrl + Z works while Undo is visible. Shortcuts pause in text fields and dialogs.

### Review a month and talk to Nova

Choose Week, then Explore trends. Compare weekly or monthly totals, filter by category and select any day to see the entries behind the chart.

![Monthly activity](docs/history/trends.png) ![Goal progress](docs/history/goals.png) ![Offline conversation](docs/history/nova.png)

- **Read the numbers** Compare a partial month with the same number of days in the previous month, where available. See the longest streak in the selected period. Goal rings show progress against each target.
- **Hear Nova** Chat bubbles identify each speaker. A voice indicator shows when Nova is listening, preparing audio or speaking. Stop speaking interrupts the reply. The existing offline voice engine stays in place.
- **Fixes and verification** The preview fixes an Escape-key issue, low contrast during page transitions and a shortcut naming conflict caught by uninstall tests. All 79 Python tests, 33 planner tests, 32 accessibility scans and three GitHub jobs passed. Physical device testing remains open.

[Preview test results](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/52102310814) · [Keyboard guide](https://github.com/Shadow-Reaper47/DayCompass/blob/15603b0ad9c8134cefb6b1b873c49593601e4c97/docs/PERSONALIZATION.md)

## [0.3.0-rc.5](docs/releases/v0.3.0-rc.5.md) · Planning and activity history

- Today shows progress, the current or next session, rating shortcuts, rescheduling and skip controls. Restore skipped items and undo recent edits.
- Calendar and Timetable support one-time plans, overlap checks and suggestions for free time. Future dates keep the day you selected.
- Goals show the pace needed to finish. Plan a linked session or log progress from the same card.
- Search entries across dates and repeat an activity without copying personal notes, files or ratings.
- Added weekday presets, category-specific units, updated tour guidance and ten offline workflow tests.

## [0.3.0-rc.4](docs/releases/v0.3.0-rc.4.md) · Accessibility, privacy and Nova

- Added settings search, keyboard chart navigation, named dialogs and stronger focus and accent contrast.
- Added optional idle locking, private notifications and checks for cancelled PIN operations. Limited provider responses and restricted script execution.
- Added local speech trials with custom text, manual reply playback and device voice completion events.
- Added a backup and confirmation step before starting the platform uninstall flow.

## 0.3.0-rc.3 · Natural voices

- Added eight optional English voices, offline previews, speaking pace controls and local reply synthesis. [Demo guide](docs/DEMO.md)

## [0.3.0-rc.2](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.3.0-rc.2) · Profile deletion

- Added **Delete profile** in **Settings → Profiles & privacy → Manage profiles** on Windows and Android.
- Offer a backup before removal, require the current PIN on protected profiles and ask for explicit confirmation.
- Remove the selected open journal and its local recovery copies. Preserve other profiles and start guided setup after the last deletion.
- Added six regression scenarios to [local testing and CI](docs/QUALITY.md). See [upgrade instructions](docs/releases/v0.3.0-rc.2.md) before installing.

## [0.3.0-rc.1](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.3.0-rc.1) · Guided setup and reliability

- Added explicit skips for blank answers, clearer daily care names, an optional goal label and an optional religion selector. The review page has a single scrolling region.
- Added a local Nova speech preview, grouped themes and motion samples. Setup now offers fixed or adaptive schedules, reminder sounds, missed routine handling and gap prompts.
- Protected unreadable profiles from replacement. Added recovery from local copies or a backup. Cancelling a provider request now prevents stale results from being saved.
- Reduced repeated weekly date calculations and routine matching. Added tests for large histories, cross-device backups and reminder timing.
- Improved Windows startup and tray handling. Updated Android to target API 36 and added automated startup and bundle checks.
- See the [release notes](docs/releases/v0.3.0-rc.1.md) and [test report](docs/QUALITY.md) for installation requirements and remaining device checks.

## [0.2.3](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.2.3) · Guided setup and interactive tour

- Added an illustrated, one-time introduction for new profiles, with a review screen and an optional local PIN.
- Turned interests into selectable routine suggestions and added setup for trackers, care, weekday schedules, a weekly goal, reflection, reminders, Nova and themes.
- Added 15 tutorial topics with highlights on the real planner and a menu for jumping between topics.
- Added **Guided setup** and **Replay tour** in Settings. Existing profiles open as usual.

## [0.2.2](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.2.2) · Windows startup and planner fixes

- Fixed a crash before the Windows app could display its first window. Added startup diagnostics and a timeout for WebView2.
- Preserved applicable routine skips and rescheduled times after edits. Corrected matching for repeated activities and scheduling across midnight.
- Added a discard warning for activity drafts, including attachments, and kept drafts through a PIN lock.
- Fixed long stopwatch entries, added a timer choice during restore, and prevented future care checkmarks and duplicate Nova plans.

## [0.2.1](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.2.1) · Routine matching

- Fixed manual entries completing multiple same-name routines and influencing unrelated start times.

## [0.2](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.2) · Desktop & daily life

- Added a standalone Windows tray app, quick logging, a portable EXE and a per-user installer.
- Added Android background reminders, device authentication and optional local speech.
- Introduced life trackers, a stopwatch, recurring weekday groups, calendar views, missed-task options and file attachments.
- Expanded goals with date ranges, quantities, checkable milestones, rest days and rewards. Weekly reports include a 12-week activity heatmap.
- Added local Nova chat and approved suggestions for tomorrow, profiles, themes and local file transfer.

[Upgrade guide and known limitations](docs/releases/v0.2.md) · [Compare with 0.1](https://github.com/Shadow-Reaper47/DayCompass/compare/v0.1...v0.2)

## [0.1](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.1) · First preview

- Introduced the daily journal, weekly goals, adaptive routines, daily care and JSON backups.
- Included the first Android test package and Windows browser launcher.
