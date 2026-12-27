# Build and verify DayCompass

Run commands from the project root on Linux x86-64. The shared page is **web/index.html**. Android serves it as an app asset. Windows embeds it in a Win32 window using WebView2. Both use local app storage. The Linux test host serves the embedded planner and voice assets on loopback.

## Continue on your own computer

The app and source are independent of the cloud workspace. On Windows, install the published EXE to use DayCompass. For development, clone the project into a Linux x86-64 environment such as WSL 2. Use a folder under your Linux home directory. Keep real profiles, backup files and signing credentials out of the checkout.

Use Git, Python 3 with pip and venv, Node.js 22+, Chromium, JDK 17 or 21, curl, Bash, zip, unzip, OpenSSL and dpkg-deb. The build uses NSIS if available or verifies Debian packages in a local cache. The first run needs internet access to download dependencies.

```bash
git clone https://github.com/Shadow-Reaper47/DayCompass.git
cd DayCompass
export TOOLS="$HOME/.local/share/daycompass-tools"
python3 -m venv "$HOME/.venvs/daycompass"
source "$HOME/.venvs/daycompass/bin/activate"
python3 -m pip install -r requirements-test.txt
bash setup.sh
export PATH="$TOOLS/go/bin:$PATH"
sh build.sh
bash android.sh
bash bundle.sh test
bash scripts/qa.sh
```

The browser tests expect Chromium at `/usr/bin/chromium`. GitHub also runs tests automatically on pull requests, or from **Actions → Quality checks → Run workflow**. On later shells, set `TOOLS` and `PATH` again and reactivate the virtual environment. The tools folder is separate from the repository.

**After editing the embedded JavaScript**, review the change, run `python3 scripts/script_policy.py --update` and commit the updated HTML. Verify with `python3 scripts/script_policy.py`. A stale policy prevents the app from loading. The normal Windows and Android builds use the checked-in voice runtime. See [voice build instructions](../voice/README.md) only if changing it.

## Cloud tools

The provided cloud workspace includes Python with pip, Playwright, Chromium at /usr/bin/chromium, Java 21 with the compiler module and keytool, Bash, OpenSSL, zip, unzip, curl, sha256sum and dpkg-deb. The setup script defaults to /workspace/daycompass-tools when TOOLS is unset. It installs Go 1.26.6 and verifies Android API 36 and build tools 35 archives. The Windows build uses Go modules, go-winres and NSIS. It can unpack checksum-verified Debian NSIS packages into the build cache if makensis is unavailable.

```bash
bash setup.sh
export PATH="/workspace/daycompass-tools/go/bin:$PATH"
export GOCACHE=/workspace/daycompass-cache GOPATH=/workspace/daycompass-gopath
sh build.sh
go mod verify
go test -count=1 ./...
GOOS=windows GOARCH=amd64 go vet ./...
bash android.sh
bash bundle.sh test
```

Build outputs appear in the project root. The downloads directory holds the published preview binaries. Each default Android build generates a temporary test key that is discarded. See [Android bundle builds](ANDROID_BUILD.md) for release signing requirements. Never commit signing materials.

## Run the tests

Use Node.js 22 or later and an isolated Python environment with `python3 -m pip install -r requirements-test.txt`. Run `bash scripts/qa.sh` on Linux for the complete local unit, host and browser suite. The script starts its own host and saves individual logs in `test-results/`. Native Windows tests and Android bundle validation run separately.

### Individual browser checks

Start the Linux host with `./daycompass`. In another shell in the project root run the following commands. Rebuild and restart after editing the embedded page.

```bash
set -o pipefail
curl -fsS http://127.0.0.1:17349/ | cmp - web/index.html
python3 tests/integration/test_http.py
python3 tests/integration/test_transfer.py
python3 smoke.py
python3 test_v02.py
python3 test_routines.py
python3 test_planner.py
python3 test_daily_flow.py
python3 test_personalization.py
python3 test_setup.py
python3 test_profiles.py
python3 test_accessibility.py
python3 test_natural_voice.py
python3 test_recovery.py
python3 test_privacy.py
python3 test_performance.py
(cd downloads && sha256sum -c SHA256SUMS)
```

The Python tests use disposable browser profiles. They exercise offline tracking and use simulated bridge and provider responses. The Android build checks its launcher, signature, alignment, DEX checksums, JavaScript bridge and bundled page.

Run `go test -count=1 ./...` on Windows x64 as well. This runs the Win64 callback test and catches crashes during package initialization. From Linux with Wine installed, use `GOOS=windows GOARCH=amd64 go test -c -o /tmp/daycompass.test.exe .` followed by `wine /tmp/daycompass.test.exe -test.v`. The callback test uses a mock WebView2 object. Check the real runtime separately.

### Optional accessibility scan

With the Linux host running, install the pinned scanner in a temporary folder. Tests use fresh profiles.

```bash
scanner=$(mktemp -d)
npm install --prefix "$scanner" --ignore-scripts --no-audit --no-fund axe-core@4.10.3
python3 tests/integration/scan_accessibility.py "$scanner/node_modules/axe-core/axe.min.js"
```

## Device checks before a stable release

- On both platforms, create a new profile, finish guided setup offline, try a highlighted action, and relaunch. Confirm the tour can be replayed in Settings and that updating a saved profile bypasses setup.
- On a clean Windows x64 account, launch each build and confirm the planner appears and `%LOCALAPPDATA%\DayCompass\startup.log` reaches `Planner ready`. Check tray exit and restoration, widget, sign-in launch, hotkey conflict handling, notification clicks, local speech, optional usage tracking and uninstall. Confirm data survives a restart.
- On Android, test installation, file picker, permission denial and approval, device authentication, quiet hours, notification actions, reboot, local speech and app usage. Try a device without a local recognition service.
- Transfer a test profile with a small attachment between Windows and Android. Restore a 0.1 JSON file. The destination profile is replaced, so keep backups.
- Measure scrolling and navigation on low-power and high-refresh displays. Animation speed depends on the device, OS and rendering engine.

## Package checks

For Windows, compare the SHA-256 hash of the download with the release checksums using `Get-FileHash .\DayCompass.exe -Algorithm SHA256`. Use the matching installer filename if applicable. Windows uses local System.Speech through built-in Windows PowerShell for optional one-shot voice requests. Device policy may disable this feature.
