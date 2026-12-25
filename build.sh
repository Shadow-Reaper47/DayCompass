#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -x /workspace/daycompass-tools/go/bin/go ]; then
  PATH=/workspace/daycompass-tools/go/bin:$PATH
  export GOCACHE=/workspace/daycompass-cache
fi
export CGO_ENABLED=0
go build -p 4 -trimpath -o daycompass main.go
GOOS=windows GOARCH=amd64 go build -p 4 -trimpath -ldflags="-s -w" -o DayCompass.exe main.go
