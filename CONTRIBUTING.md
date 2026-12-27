# Contributing to DayCompass

DayCompass is a free, offline-first planner. Keep the core usable without an account, ads or paid APIs. Use synthetic data in issues and tests; never share private journal entries, PINs, API keys or signing materials.

## Development workflow

1. Create a branch from main. Keep changes focused and explain the user-facing behavior.
2. Add a regression test for fixes or new behavior. Update the illustrated history for every app change.
3. Run the relevant checks locally; open a pull request with evidence and limitations.
4. Review the CI results and resolve failures before merging. Do not present preview builds as stable.

## Keep the development history current

For every app update, including fixes, edit [CHANGELOG.md](CHANGELOG.md) and commit the regenerated [PDF](docs/DayCompass-Development-History.pdf) in the same pull request. Keep the [original six pages](docs/history/through-rc5.pdf) unchanged.

1. Add the newest entry at the top or expand the current preview. Use `## [version](link) · Title` with a pull request or release link. Label previews clearly. When shipping, use the version from `VERSION` without the leading `v` and update the release status.
2. Explain what changed, what was removed or fixed, how to use it, and what testing remains. Each `### Heading` starts a page. Use one line per paragraph or bullet and optionally include up to three Markdown images on a single line. Save PNGs with sample data under `docs/history/`.
3. Run the following from the repository root with Python 3.12. Check the new pages visually, then commit the changelog, assets and PDF together.

```sh
python3 -m pip install -r scripts/requirements-history.txt
python3 scripts/history.py
python3 scripts/history.py --check
```

GitHub Actions checks that the PDF matches the changelog and flags app updates missing either file on pull requests and pushes to main. The check verifies the files. Contributors write and verify the release notes.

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
