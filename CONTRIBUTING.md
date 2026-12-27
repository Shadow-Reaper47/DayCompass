# Contributing to DayCompass

DayCompass is a free, offline-first planner. Keep the core usable without an account, ads or paid APIs. Use synthetic data in issues and tests; never share private journal entries, PINs, API keys or signing materials.

## Development workflow

1. Create a branch from main. Keep changes focused and explain the user-facing behavior.
2. Add a regression test for fixes or new behavior. Update documentation and the changelog when appropriate.
3. Run the relevant checks locally; open a pull request with evidence and limitations.
4. Review the CI results and resolve failures before merging. Do not present preview builds as stable.

## Local checks

When changing the inline planner script, review the diff, run `python3 scripts/script_policy.py --update` and include the updated policy. See [Build and verify](docs/BUILD.md) for local setup without a cloud workspace.

Run `bash scripts/qa.sh` for a full local pass. For individual suites use the commands below.

See [build guide](docs/BUILD.md) for Go 1.26.6, Chromium, Windows and Android prerequisites. Linux commands (with Node.js 22+ and Python installed):

```sh
python3 -m pip install -r requirements-test.txt
go mod verify
go test -count=1 -coverprofile=coverage.out ./...
node --test tests/unit/planner.test.cjs
go build -o daycompass .
./daycompass
```

In a separate terminal (Chromium at /usr/bin/chromium):

```sh
python3 tests/integration/test_http.py
python3 smoke.py
python3 test_v02.py
python3 test_routines.py
python3 test_planner.py
python3 test_setup.py
python3 test_recovery.py
python3 test_privacy.py
python3 test_performance.py
python3 tests/integration/test_transfer.py
(cd downloads && sha256sum -c SHA256SUMS)
```

Run Go tests on Windows x64; validate Android with the build guide and a physical device or emulator. The browser suites simulate native bridges and do not substitute for actual platform checks. Keep known failures visible. The [quality baseline](docs/QUALITY.md) describes release gates.
