<div align="center">

# DayCompass

**Plan your day, record what happened and see what helped.**

[Download 0.2.3](https://github.com/Shadow-Reaper47/DayCompass/releases/tag/v0.2.3) · [Getting started](#your-first-day) · [Privacy](#your-data) · [Build guide](docs/BUILD.md) · [Changelog](CHANGELOG.md)

</div>

![DayCompass Today view with example activities, daily care and Nova's feedback](docs/images/today.png)

DayCompass is an offline planner for Windows and Android. The two apps share one interface, with desktop and phone layouts. No ads, subscription or account required.

## Get the preview

| Platform | Download | Requirements |
| --- | --- | --- |
| Windows installer | [DayCompass-Setup.exe](https://github.com/Shadow-Reaper47/DayCompass/raw/v0.2.3/downloads/DayCompass-Setup.exe) | Windows 10 or 11 x64 and [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) |
| Windows portable | [DayCompass.exe](https://github.com/Shadow-Reaper47/DayCompass/raw/v0.2.3/downloads/DayCompass.exe) | Same requirements. Both versions use the same local profile. |
| Android | [DayCompass.apk](https://github.com/Shadow-Reaper47/DayCompass/raw/v0.2.3/downloads/DayCompass.apk) | Android 8 or newer with current Android System WebView |

**Preview builds.** The Windows files are unsigned. The APK uses a temporary test certificate. [Verify file checksums](downloads/SHA256SUMS) and read the [release notes](docs/releases/v0.2.3.md) for testing limits. If Android requires reinstalling, export your data **before** uninstalling.

**If Windows would not open 0.2 or 0.2.1**, download 0.2.3 above. You can run the portable EXE without uninstalling. If startup still fails, check `%LOCALAPPDATA%\DayCompass\startup.log` for the last step and any error message.

**Coming from 0.1?** Open your old app in its original browser profile and export a JSON backup. Start 0.2 and use **Settings → Backup & restore → Choose backup**. Confirm replacement only after saving any existing data in the destination profile.

## Your first day

New profiles open an illustrated setup. If you already use DayCompass, go to **Settings → Guided setup** or **Settings → Replay tour**. Both work offline. The tour highlights real controls, so any activities you save during it stay in your planner.

![Guided setup showing optional interests and how they inform routine suggestions](docs/images/setup.png)

1. Choose your interests, trackers and schedule. You can add a weekly goal and a PIN. Review the answers and select **Finish setup**. Use the topic menu in the tour to jump to any feature.
2. Open **Timetable** to set times and groups of weekdays. Adaptive routines use the median start time of up to nine recent entries once you have three examples. Leave adaptation off for fixed appointments.
3. Create a **Goal** and choose its period. Link entries to track minutes, quantities or activity counts, or check off individual milestones.
4. Use **Log activity**, **Stopwatch** or **Life log**. Select a past entry to change its time, ratings, notes or attachment.
5. Visit **Week** to review progress or ask **Nova** where your time went. Check tomorrow’s suggestion before adding it.

On Windows, closing the window keeps DayCompass in the system tray. Use **Exit** to quit. Sign-in launch, the floating widget, a Ctrl + Alt shortcut and foreground app tracking are optional. The app runs in its own window with an embedded rendering engine. No browser window or local server is needed.

<details>
<summary>See the weekly review and phone layout</summary>

![Weekly review with example goals and time totals in the Midnight theme](docs/images/review.png)

<img src="docs/images/phone.png" width="310" alt="DayCompass phone layout using example activities">

Screenshots show the shared interface in Chromium using sample entries.
</details>

## Settings that matter

- **Trackers** cover sleep, water, meals, exercise, hygiene, chores, mood, energy and concentration, screen time, study, hobbies, social time, prayer or meditation, and journaling. Add your own categories as needed.
- **Prayer & reflection** offers optional Hindu, Muslim, Christian, Jewish or personal routines. Set the times yourself. The examples do not calculate local religious times.
- **Reminders** support quiet hours, snoozing, skipping and rescheduling. Windows must be running. Android schedules the next seven days, up to 64 alerts, when opened or updated. Android power settings can delay delivery.
- **Nova** uses local language matching, ratings, goals and past entries. Low-rated time disconnected from your goals can prompt a review. Rest, meals and personal care are protected. It answers planning questions using built-in rules. Select **Listen** for one spoken question on supported devices. Spoken replies are optional. No always-on microphone.
- **Appearance** includes 12 palettes, system theme, custom accents, reduced motion and more expressive transitions.

## Your data

Profiles and recovery copies stay on the device. The PIN hides a profile's interface. Android also supports device authentication where available. **The PIN does not encrypt local files or exports.** Protect the device and any shared files.

- Transfer one profile as a **.daycompass** or **.json** file. Choose the downloaded file in the other app. Restoring replaces that profile. No cloud sync or automatic merging.
- Local recovery keeps a current snapshot and the prior saved day in the same app storage. Export regularly before clearing storage. Each attachment can be up to 512 KiB. Total storage depends on the embedded engine's quota.
- Windows usage tracking records today's app names and time locally across profiles. Android reads device usage totals with permission. These totals are separate from the journal. The Windows tracker samples foreground apps every 15 seconds and ignores extended idle time.
- Web search and **Generate suggestions** are optional. An external chat completions endpoint receives your priorities and goal names when you request suggestions. Check its privacy and pricing first. The app does not save API keys. On-device generative models depend on runtime support and may require a separate download.

See [build and testing instructions](docs/BUILD.md) and [third-party notices](windows/Third-Party-Notices.txt).

## Development & quality

DayCompass is a preview, not a stable release. See the [quality baseline](docs/QUALITY.md) for test evidence and known limitations, [contributing guide](CONTRIBUTING.md) for the verification procedure, and [security policy](SECURITY.md) for private vulnerability reporting. Automated check results are available in [Actions](https://github.com/Shadow-Reaper47/DayCompass/actions); a green browser test does not replace native device testing.
