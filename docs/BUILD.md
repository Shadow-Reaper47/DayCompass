# Build and verify DayCompass

Run commands from the project root on Linux x86-64. The shared page is **web/index.html**. Android serves it as an app asset. Windows embeds it in a Win32 window using WebView2. Both use local app storage. The Linux host serves only the test page on loopback.

## Tools

The provided cloud workspace includes Python with pip, Playwright, Chromium at /usr/bin/chromium, Java 21 with the compiler module and keytool, Bash, OpenSSL, zip, unzip, curl, sha256sum and dpkg-deb. The setup script needs a writable /workspace directory. It installs Go 1.26.6 and verifies Android API 36 and build tools 35 archives. The Windows build uses Go modules, go-winres and NSIS. It can unpack checksum-verified Debian NSIS packages into the build cache if makensis is unavailable.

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
python3 test_setup.py
python3 test_profiles.py
python3 test_recovery.py
python3 test_privacy.py
python3 test_performance.py
(cd downloads && sha256sum -c SHA256SUMS)
```

The Python tests use disposable browser profiles. They exercise offline tracking and use simulated bridge and provider responses. The Android build checks its launcher, signature, alignment, DEX checksums, JavaScript bridge and bundled page.

Run `go test -count=1 ./...` on Windows x64 as well. This runs the Win64 callback test and catches crashes during package initialization. From Linux with Wine installed, use `GOOS=windows GOARCH=amd64 go test -c -o /tmp/daycompass.test.exe .` followed by `wine /tmp/daycompass.test.exe -test.v`. The callback test uses a mock WebView2 object. Check the real runtime separately.

## Device checks before a stable release

- On both platforms, create a new profile, finish guided setup offline, try a highlighted action, and relaunch. Confirm the tour can be replayed in Settings and that updating a saved profile bypasses setup.
- On a clean Windows x64 account, launch each build and confirm the planner appears and `%LOCALAPPDATA%\DayCompass\startup.log` reaches `Planner ready`. Check tray exit and restoration, widget, sign-in launch, hotkey conflict handling, notification clicks, local speech, optional usage tracking and uninstall. Confirm data survives a restart.
- On Android, test installation, file picker, permission denial and approval, device authentication, quiet hours, notification actions, reboot, local speech and app usage. Try a device without a local recognition service.
- Transfer a test profile with a small attachment between Windows and Android. Restore a 0.1 JSON file. The destination profile is replaced, so keep backups.
- Measure scrolling and navigation on low-power and high-refresh displays. Animation speed depends on the device, OS and rendering engine.

## Package checks

For Windows, compare the SHA-256 hash of the download with the release checksums using `Get-FileHash .\DayCompass.exe -Algorithm SHA256`. Use the matching installer filename if applicable. Windows uses local System.Speech through built-in Windows PowerShell for optional one-shot voice requests. Device policy may disable this feature.
