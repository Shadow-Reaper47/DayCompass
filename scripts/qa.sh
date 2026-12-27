#!/usr/bin/env bash
# Local verification with synthetic profiles only. No signing key or network AI required.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x /workspace/daycompass-tools/go/bin/go ]]; then
  export PATH=/workspace/daycompass-tools/go/bin:$PATH
  export GOCACHE=/workspace/daycompass-cache GOPATH=/workspace/daycompass-gopath
fi
mkdir -p test-results
python3 scripts/script_policy.py
export DAYCOMPASS_URL=http://127.0.0.1:17349/
if curl -fsS --max-time 2 "${DAYCOMPASS_URL}alive" >/dev/null 2>&1; then
  echo "Stop the existing test host on port 17349 before running QA." >&2
  exit 1
fi
go mod verify
go vet ./...
GOOS=windows GOARCH=amd64 go vet ./...
go test -v -count=1 -coverprofile=test-results/go.out ./... | tee test-results/linux-go.log
go tool cover -func=test-results/go.out | tee test-results/go-coverage.txt
node --test tests/unit/planner.test.cjs | tee test-results/planner.tap
bash tests/android/run.sh | tee test-results/android.log
go build -o test-results/daycompass .
test-results/daycompass >test-results/host.log 2>&1 &
host=$!
trap 'kill "$host" 2>/dev/null || true' EXIT
curl -fsS --retry 10 --retry-connrefused --retry-delay 1 "${DAYCOMPASS_URL}alive"
kill -0 "$host"
failed=0
for suite in tests/integration/test_{http,transfer}.py smoke.py test_{v02,routines,planner,daily_flow,personalization,setup,profiles,accessibility,natural_voice,recovery,privacy,performance}.py; do
  echo "=== $suite"
  if ! python3 -u "$suite" 2>&1 | tee "test-results/$(basename "$suite").log"; then
    failed=1
  fi
done
python3 tests/integration/benchmark.py | tee test-results/benchmark.jsonl
(cd downloads && sha256sum -c SHA256SUMS)
exit "$failed"
