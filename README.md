# DayCompass
An offline daily-life app to track activities, goals, exercise, sleep and meals, with a timetable, weekly reviews and personalized guidance on time use.

## Download version 0.1

- [Android APK](downloads/DayCompass.apk?raw=true) (temporary test signature)
- [Windows EXE](downloads/DayCompass.exe?raw=true) (unsigned, x64)
- [SHA-256 checksums](downloads/SHA256SUMS)

The shared interface passed browser tests at phone and desktop widths. The packages have not been tested on Android or Windows devices.

An offline activity journal and timetable. No account, subscription, analytics or ads. This is a test build.

## Start

- Android 8+ with an up-to-date Android System WebView. The APK uses a temporary test certificate. A later APK with a different key requires a reinstall. Export before uninstalling.
- Windows 10/11 x64. The unsigned EXE serves the bundled page on 127.0.0.1 port 17349 and opens your default browser. Keep the console window open. The launcher stops after about five minutes without a heartbeat. Reopen it if needed. Use the same browser profile each time.
- You can also open web/index.html directly in a current desktop browser. File storage behavior varies by browser. This creates a separate data store.

Select **Set priorities**, enter what matters, choose suggested routines and tracking categories, then save. Set weekly minute targets under **Goals**. Tap a planned activity to log it, or use **Log activity**. Link the entry to a goal to count its minutes. Select an entry to edit or delete it. Choose a day under **Week** for past logs. Time is credited to the start date, including overnight sleep. Overlapping entries are counted independently. The daily care list gives in-app prompts only.

## How guidance works

A small offline classifier matches words in your priorities and goals against built-in routine examples. Adaptation uses the median offset from your chosen start time for the most recent three to nine matching entries. Disable it per routine in Timetable. Guidance compares up to five similar earlier logs in the same category. A low rating (1 or 2) and either time over your threshold or repeated low ratings can flag an unaligned activity. Sleep, exercise, meals and home care are exempt. Guidance is a suggestion, not a requirement.

Online features are optional. Settings offers a search link that opens your browser with a generic planning query. Generate suggestions tries the browser's LanguageModel API where supported. Model downloads may require internet. Alternatively enter a trusted OpenAI-compatible chat completions URL, model name and any required key. This requires browser CORS support and HTTPS on Android. The provider receives your priorities and goal names only when you choose Generate. Provider terms and charges vary. Check before connecting. Keys are not stored by the app. Save settings to retain the suggestion text. The app does not import search results or execute provider instructions.

Entries stay in local browser or app storage. No automatic sync or recovery. Before clearing storage, switching profiles or uninstalling, use **Settings → Backup & restore → Export backup**. Backups are plain JSON and contain personal information. Protect them. Restoring replaces all current data.

## Build in the Linux cloud workspace

The source is independent of the README-only Git checkout. Use Bash, Python with pip, Java 21 with the compiler module and keytool, openssl, curl, zip and unzip. Run from this source directory.

    bash setup.sh
    sh build.sh
    bash android.sh
    ./daycompass

In another terminal in this directory run **python3 smoke.py** with Playwright and /usr/bin/chromium. The tests use disposable profiles, simulate the optional provider, and do not require credentials. Rebuild and restart the server after HTML changes. The Windows binary embeds the same HTML as the Linux server. Android packages the file as an app asset.

The default Android build discards the test signing key. For stable updates use an externally managed keystore and set KEYSTORE to its path and STOREPASS securely in the build environment. Keep private signing keys out of source control and cloud snapshots. No Play Store signing or Windows code signing is configured.
