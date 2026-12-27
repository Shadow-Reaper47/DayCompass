#!/bin/bash
set -euo pipefail
tools=${TOOLS:-/workspace/daycompass-tools}
mkdir -p "$tools"
cd "$tools"
if ! ./go/bin/go version 2>/dev/null | grep -q 'go1.26.6 '; then
  python3 -m pip install --no-cache-dir --target "$PWD" --upgrade go-bin==1.26.6
fi
./go/bin/go version
sdk() {
  local file="$1" sha="$2"
  if ! echo "$sha  $file" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL --retry 2 "https://dl.google.com/android/repository/$file" -o "$file"
  fi
  echo "$sha  $file" | sha256sum -c -
  unzip -qo "$file"
}
sdk platform-36_r02.zip 37607369a28c5b640b3a7998868d45898ebcb777565a0e85f9acf36f29631d2e
sdk build-tools_r35_linux.zip bd3a4966912eb8b30ed0d00b0cda6b6543b949d5ffe00bea54c04c81e1561d88
java -m jdk.compiler/com.sun.tools.javac.Main -version
test -x android-15/d8 && test -f android-36/android.jar
