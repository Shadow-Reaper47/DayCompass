#!/bin/bash
set -eu
cd "$(dirname "$0")"
tools=${TOOLS:-/workspace/daycompass-tools}
bt="$tools/android-15"
api="$tools/android-35/android.jar"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mkdir "$out/classes"
java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -bootclasspath "$api:$bt/core-lambda-stubs.jar" -d "$out/classes" android/MainActivity.java
"$bt/d8" --min-api 26 --lib "$api" --output "$out" "$out"/classes/org/daycompass/planner/*.class
"$bt/aapt" package -f -M android/AndroidManifest.xml -S android/res -A web -I "$api" -F "$out/raw.apk"
(cd "$out" && zip -q raw.apk classes.dex)
"$bt/zipalign" -f 4 "$out/raw.apk" "$out/app.apk"
if [ -z "${KEYSTORE:-}" ]; then
  KEYSTORE="$out/debug.p12"
  export STOREPASS=$(openssl rand -hex 24)
  keytool -genkeypair -alias debug -keyalg RSA -keysize 2048 -validity 3650 -keystore "$KEYSTORE" -storepass:env STOREPASS -dname 'CN=DayCompass Test'
fi
"$bt/apksigner" sign --ks "$KEYSTORE" --ks-pass env:STOREPASS --out DayCompass.apk "$out/app.apk"
"$bt/apksigner" verify --verbose DayCompass.apk
"$bt/aapt" dump badging DayCompass.apk | grep -E '^(package:|launchable-activity:|targetSdkVersion:)'
unzip -p DayCompass.apk assets/index.html | cmp - web/index.html
