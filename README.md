<div align="center">

![DayCompass — offline daily planner](docs/images/daycompass.svg)

**Plan your day, record what happened and see what helped.**

[Downloads](#downloads) · [First steps](#your-first-day) · [Development history (PDF)](docs/DayCompass-Development-History.pdf) · [QA report](docs/QUALITY.md) · [Privacy](docs/PRIVACY.md) · [Changelog](CHANGELOG.md)

</div>

DayCompass is a personal timetable, activity journal and goal tracker for Windows and Android. Nova, the built-in assistant, uses your priorities and ratings to help you review your time. Planning and guidance work offline without ads, subscriptions or an account.

![Today with a scheduled walk, two completed activities and the daily care checklist](docs/images/today.png)

[Two-minute demo](docs/DEMO.md) · [Hear Nova 1](https://raw.githubusercontent.com/Shadow-Reaper47/DayCompass/v0.5.0/voice/sample.mp3)

## Downloads

**0.5.0** · Full build for device verification. Stable sign-off is pending. [Release notes](docs/releases/v0.5.0.md) · [SHA-256 checksums](downloads/SHA256SUMS) · [All releases](https://github.com/Shadow-Reaper47/DayCompass/releases)

| Platform | Download | Requirements |
| --- | --- | --- |
| Windows installer | [DayCompass-Setup.exe](https://github.com/Shadow-Reaper47/DayCompass/raw/v0.5.0/downloads/DayCompass-Setup.exe) | Windows 10 or 11 x64 and [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) |
| Windows portable | [DayCompass.exe](https://github.com/Shadow-Reaper47/DayCompass/raw/v0.5.0/downloads/DayCompass.exe) | Same requirements. Both versions use the same local profile. |
| Android | [DayCompass.apk](https://github.com/Shadow-Reaper47/DayCompass/raw/v0.5.0/downloads/DayCompass.apk) | Android 8 or newer with current Android System WebView |

**Windows** · Exit DayCompass from the tray before upgrading. Both downloads are unsigned and use the same local profile. For launch problems, check `%LOCALAPPDATA%\DayCompass\startup.log`.

**Android** · The test APK has a different signing certificate from RC 5. Android cannot upgrade it in place. **Export each profile before uninstalling an older APK.** Keep the backup outside app storage. Import it in **Settings → Backup & restore** after reinstalling.

<details>
<summary>Upgrading from the 0.1 browser preview</summary>

Open the original browser profile, export a JSON backup and choose it in **Settings → Backup & restore**. Restoring replaces the current profile. Save a copy of any entries you want to keep first.

</details>

## New in 0.5.0

Choose **Customize Today** to arrange cards and quick buttons. Use **Ctrl + K** or the search icon for Quick actions. Open **Week → Explore trends** for a monthly review by category. Nova now shows who is speaking and lets you stop playback.

[Layouts, themes, keyboard shortcuts and trends](docs/PERSONALIZATION.md)

## Plan a day and review it

- **Today** shows the current session or the next one coming up. Choose **Rate & log** if the planned time was right, or **Edit details** to record what changed. **Skip today** leaves future routines alone.
- **Calendar → Plan activity** adds something to the selected date. If times overlap, **Find free time** can move the start to an open slot. **Timetable** separates one-time plans from repeating routines.
- **Goals → Plan session** suggests a duration based on the minutes left and your remaining active days. Only logged activity counts toward the goal.
- **Today → Find activity** searches your journal by title, note, goal or category. Filter by date, edit a result or use **Log again**. Notes, files and ratings stay with the original.
- **Undo** is available for 15 seconds after most activity and schedule edits. Use it before saving another change or locking the profile.

<img src="docs/images/phone.png" width="30%" alt="Morning walk on Today"> <img src="docs/images/plan-session.png" width="30%" alt="A conflicting reading session with a later time available"> <img src="docs/images/find-activity.png" width="30%" alt="Search results for a reading goal with total time">

## Other useful controls

- **Find a setting** · Type a word like “animation”, “PIN” or “uninstall” in Settings. Select a matching section, or press Enter to open the first result.
- **Nova → Voice settings** · Pick a voice and preview a sample offline. Choose **Download voices** or [download the voice pack](https://raw.githubusercontent.com/Shadow-Reaper47/DayCompass/v0.5.0/voice/kitten-nano-08.bin) and use **Install from file**. Try a sentence of your own. Save settings, then choose **Read aloud** after a reply. Enable automatic speech only if you want every answer spoken.
- **Week** · Use Tab to reach the activity chart, then arrow keys to move and Enter to open a day. Narrow screens show one week per row.
- **Settings → Profiles & privacy** · Set or change the PIN to choose an inactivity limit. For discreet alerts without a PIN, enable **Hide activity names in notifications** under **Schedule & reminders**.

## Your first day

New profiles open an illustrated setup. If you already use DayCompass, go to **Settings → Guided setup** or **Settings → Replay tour**. Both work offline. Leaving an optional question blank prompts you to confirm with **Skip this step**. **Skip setup** exits the entire process without saving your choices. The tour highlights real controls, so any activities you save during it stay in your planner.

![Guided setup showing optional interests and how they inform routine suggestions](docs/images/setup.png)

1. Choose your interests, trackers and schedule. You can add a weekly goal and a PIN. Review the answers and select **Finish setup**. Use the topic menu in the tour to jump to any feature.
2. Open **Timetable** to set times and groups of weekdays. Adaptive routines use the median start time of up to nine recent entries once you have three examples. Leave adaptation off for fixed appointments.
3. Create a **Goal** and choose its period. Link entries to track minutes, quantities or activity counts, or check off individual milestones.
4. Use **Log activity**, **Stopwatch** or **Life log**. Select a past entry to change its time, ratings, notes or attachment.
5. Visit **Week** to review progress or ask **Nova** where your time went. Check tomorrow’s suggestion before adding it.

On Windows, closing the window keeps DayCompass in the system tray. Use **Exit** to quit. Sign-in launch, the floating widget, a Ctrl + Alt shortcut and foreground app tracking are optional. The app runs in its own window with an embedded rendering engine. No browser window or local server is needed.

<details>
<summary>See Nova’s voice preview and the weekly review</summary>

<img src="docs/images/nova-trial.png" width="310" alt="Try your own sentence with Nova before enabling automatic speech">

![Weekly review with example goals and time totals in the Midnight theme](docs/images/review.png)

Screenshots show the shared interface in Chromium using sample entries.
</details>

## Uninstall DayCompass

Open **Settings → App & installation → Uninstall DayCompass**. You can export the open profile or cancel. Save a backup of each profile separately if needed.

| Version | What happens next |
| --- | --- |
| Windows installer | The app exits and opens the uninstaller. Confirm to remove the program and shortcuts. Local profiles remain on the PC. |
| Windows portable | The app turns off its own sign-in launch and exits. Delete the selected EXE in Explorer. Local profiles remain on the PC. |
| Android | App info opens. Tap **Uninstall** and confirm. Android clears all profiles, recovery copies and the downloaded voice pack. |

## Settings that matter

- **Trackers** cover sleep, water, meals, exercise, hygiene, chores, mood, energy and concentration, screen time, study, hobbies, social time, prayer or meditation, and journaling. Add your own categories as needed.
- **Prayer & reflection** offers optional Hindu, Muslim, Christian, Jewish or personal routines. Set the times yourself. The examples do not calculate local religious times.
- **Reminders** support quiet hours, snoozing, skipping and rescheduling. Windows must be running. Android schedules the next seven days, up to 64 alerts, when opened or updated. Android power settings can delay delivery.
- **Nova** uses local language matching, ratings, goals and past entries. Low-rated time disconnected from your goals can prompt a review. Rest, meals and personal care are protected. It answers planning questions using built-in rules. Select **Listen** for one spoken question on supported devices. Try **Preview Nova** in setup or **Settings → Nova & voice**. Select one of eight English voices to preview it offline. Download the optional 27.6 MB pack for spoken replies. No always-on microphone.
- **Appearance** includes a system default, nine light and seven dark themes. Preview motion in setup or Settings. Device preferences for reduced motion take priority.

## Manage or delete a profile

Open **Settings → Profiles & privacy → Manage profiles**. To delete a different profile, switch to it and unlock it first. Choose **Delete profile**, then **Export backup** if you want to keep a copy. Check the profile name, enter its PIN if protected, tick the confirmation and choose **Permanently delete**. Cancel leaves the profile in place.

<img src="docs/images/manage-profiles.png" width="300" alt="Manage profiles with Switch profile and Delete profile"> <img src="docs/images/delete-profile.png" width="300" alt="Confirmation with the named profile, backup and cancel controls">

Deletion removes the open journal, attachments, preferences, PIN and local recovery copies. Exported files, other profiles and device-wide settings remain. After the last profile is removed, DayCompass opens guided setup.

## Your data

Profiles and recovery copies stay on the device. The PIN hides a profile's interface. Android also supports device authentication where available. **The PIN does not encrypt local files or exports.** Protect the device and any shared files.

- Transfer one profile as a **.daycompass** or **.json** file. Choose the downloaded file in the other app. Restoring replaces that profile. No cloud sync or automatic merging.
- Local recovery keeps a current snapshot and the prior saved day in the same app storage. Export regularly before clearing storage. Each attachment can be up to 512 KiB. Total storage depends on the embedded engine's quota.
- Windows usage tracking records today's app names and time locally across profiles. Android reads device usage totals with permission. These totals are separate from the journal. The Windows tracker samples foreground apps every 15 seconds and ignores extended idle time.
- Web search and **Generate suggestions** are optional. An external chat completions endpoint receives your priorities and goal names when you request suggestions. Check its privacy and pricing first. The app does not save API keys. On-device generative models depend on runtime support and may require a separate download.

See [build and testing instructions](docs/BUILD.md) and [third-party notices](windows/Third-Party-Notices.txt).

## Development and quality

| I want to… | Start here |
| --- | --- |
| See what changed and why | [Illustrated history (PDF)](docs/DayCompass-Development-History.pdf) · [Original through RC 5](docs/history/through-rc5.pdf) |
| Review the test results and open risks | [QA report](docs/QUALITY.md) · [Rendering benchmarks](docs/PERFORMANCE.md) · [GitHub Actions](https://github.com/Shadow-Reaper47/DayCompass/actions/workflows/quality.yml) |
| Build or test locally | [Build guide](docs/BUILD.md) · [Android bundles](docs/ANDROID_BUILD.md) · [Test runner](scripts/qa.sh) |
| Help improve DayCompass | [Contributing](CONTRIBUTING.md) · [Report a bug](https://github.com/Shadow-Reaper47/DayCompass/issues/new/choose) · [Security policy](SECURITY.md) |
| Check release readiness | [Play checklist](docs/PLAY_RELEASE.md) · [Device checks](docs/PRIVACY_COMPATIBILITY.md) · [Branch policy](docs/BRANCH_PROTECTION.md) |
