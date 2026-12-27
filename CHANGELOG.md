# Changelog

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
