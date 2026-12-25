#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -x /workspace/daycompass-tools/go/bin/go ]; then
  PATH=/workspace/daycompass-tools/go/bin:$PATH
  export GOCACHE=/workspace/daycompass-cache GOPATH=/workspace/daycompass-gopath
fi
export CGO_ENABLED=0
go build -p 4 -buildvcs=false -trimpath -o daycompass .
go run github.com/tc-hib/go-winres@v0.3.3 simply --arch amd64 --manifest gui \
  --icon windows/DayCompass.ico --file-description DayCompass --product-name DayCompass \
  --product-version 0.2.1.0 --file-version 0.2.1.0 --original-filename DayCompass.exe
trap 'rm -f rsrc_windows_amd64.syso' EXIT
GOOS=windows GOARCH=amd64 go build -p 4 -buildvcs=false -trimpath -ldflags="-H windowsgui -s -w" -o DayCompass.exe .
sh windows/installer.sh
