#!/bin/sh
# Run from the project root. Prefer an installed NSIS compiler.
set -eu
if ! command -v makensis >/dev/null 2>&1; then
  # Unpack the Debian x86-64 packages in the build cache without root.
  tools="$(go env GOCACHE)/nsis-3.11"
  mkdir -p "$tools"
  install_nsis() {
    file="$tools/$1.deb"
    if [ ! -f "$file" ] || ! echo "$2  $file" | sha256sum -c --status; then
      curl -fsSL --retry 2 "https://deb.debian.org/debian/pool/main/n/nsis/$1.deb" -o "$file"
    fi
    echo "$2  $file" | sha256sum -c -
    dpkg-deb -x "$file" "$tools"
  }
  install_nsis nsis-common_3.11-1_all 103a3284c1a5356efa0aba90fdfc391c3cde8e7df8726377cef0f98471584047
  install_nsis nsis_3.11-1_amd64 e6eb6ffb70f0df09e95dedb2d2cf55ad3c2679f7c2ae357d0c00cc4c83178690
  PATH="$tools/usr/bin:$PATH"
  export NSISDIR="$tools/usr/share/nsis"
fi
makensis -V2 windows/installer.nsi
