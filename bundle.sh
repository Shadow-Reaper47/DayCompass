#!/usr/bin/env bash
# Assemble and check a Play bundle locally, or check a Gradle-built bundle.
set +x
set -euo pipefail
umask 077
die() { echo "$*" >&2; exit 1; }

# Only the JDK signing commands should receive upload credentials.
export -n DAYCOMPASS_KEYSTORE DAYCOMPASS_KEY_ALIAS DAYCOMPASS_STORE_PASSWORD DAYCOMPASS_KEY_PASSWORD
mode=${1:-}
case "$mode:$#" in
  test:1) output=DayCompass-test.aab ;;
  release:1)
    : "${DAYCOMPASS_KEYSTORE:?Required for release}" "${DAYCOMPASS_KEY_ALIAS:?Required for release}"
    : "${DAYCOMPASS_STORE_PASSWORD:?Required for release}" "${DAYCOMPASS_KEY_PASSWORD:?Required for release}"
    [[ $DAYCOMPASS_KEYSTORE = /* && -f $DAYCOMPASS_KEYSTORE ]] || die 'Expected absolute upload keystore path'
    output=DayCompass.aab ;;
  verify:2) bundle=$(realpath -- "$2"); [[ -f $bundle ]] || die 'Missing input bundle' ;;
  *) die 'Usage: bash bundle.sh test | release | verify FILE.aab' ;;
esac
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

tools=${TOOLS:-/workspace/daycompass-tools}
sdk=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
if [[ -n $sdk ]]; then
  bt="$sdk/build-tools/35.0.0"
  api="$sdk/platforms/android-36/android.jar"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/daycompass"
else
  bt="$tools/android-15"
  api="$tools/android-36/android.jar"
  cache=$tools
fi
[[ -x $bt/aapt2 && -f $api ]] || die 'Install Android build-tools 35.0.0 and platform 36 (docs/ANDROID_BUILD.md)'

# Digest published by google/bundletool for the standalone release asset.
version=1.18.3
jar=bundletool-all-$version.jar
sha=a099cfa1543f55593bc2ed16a70a7c67fe54b1747bb7301f37fdfd6d91028e29
tool=${BUNDLETOOL_JAR:-$cache/$jar}
check_jar() { echo "$sha  $1" | sha256sum -c -; }
if [[ ! -f $tool && -z ${BUNDLETOOL_JAR:-} ]]; then
  mkdir -p "$cache"
  curl -fsSL --proto '=https' --retry 2 "https://github.com/google/bundletool/releases/download/$version/$jar" -o "$work/$jar"
  check_jar "$work/$jar"
  mv "$work/$jar" "$tool"
fi
check_jar "$tool"
bundletool() { java -jar "$tool" "$@"; }

# The universal APK for local verification always uses a disposable QA key.
openssl rand -hex 24 > "$work/test.pass"
keytool -genkeypair -alias qa -keyalg RSA -keysize 2048 -validity 365 \
  -keystore "$work/test.p12" -storepass:file "$work/test.pass" -dname 'CN=DayCompass Test'

if [[ $mode != verify ]]; then
  mkdir -p "$work/classes" "$work/src" "$work/base/"{manifest,dex}
  "$bt/aapt2" compile --dir android/res -o "$work/res.zip"
  "$bt/aapt2" link --proto-format --manifest android/AndroidManifest.xml -I "$api" \
    -A web --java "$work/src" -o "$work/resources.zip" "$work/res.zip"
  unzip -q "$work/resources.zip" -d "$work/base"
  mv "$work/base/AndroidManifest.xml" "$work/base/manifest/"
  pkg=org/daycompass/planner
  java -m jdk.compiler/com.sun.tools.javac.Main -encoding UTF-8 -source 8 -target 8 \
    -bootclasspath "$api:$bt/core-lambda-stubs.jar" -d "$work/classes" \
    android/java/"$pkg"/*.java "$work/src/$pkg/R.java"
  "$bt/d8" --release --min-api 26 --lib "$api" --output "$work/base/dex" "$work/classes/$pkg/"*.class
  (cd "$work/base" && zip -Xqr ../base.zip .)
  bundletool build-bundle --modules="$work/base.zip" --output="$work/unsigned.aab"

  if [[ $mode == test ]]; then
    keystore=$work/test.p12
    alias_name=qa
    store_password=$(<"$work/test.pass")
    key_password=$store_password
  else
    keystore=$DAYCOMPASS_KEYSTORE
    alias_name=$DAYCOMPASS_KEY_ALIAS
    store_password=$DAYCOMPASS_STORE_PASSWORD
    key_password=$DAYCOMPASS_KEY_PASSWORD
    STORE_PASSWORD=$store_password keytool -list -v -alias "$alias_name" -keystore "$keystore" \
      -storepass:env STORE_PASSWORD > "$work/cert"
    if grep -Ei 'CN=(Android Debug|DayCompass Test)' "$work/cert" >/dev/null; then
      die 'A debug or test certificate cannot sign a release'
    fi
  fi
  bundle=$work/signed.aab
  jarsigner() {
    STORE_PASSWORD=$store_password KEY_PASSWORD=$key_password \
      java -m jdk.jartool/sun.security.tools.jarsigner.Main -keystore "$keystore" \
      -storepass:env STORE_PASSWORD "$@"
  }
  jarsigner -keypass:env KEY_PASSWORD -signedjar "$bundle" "$work/unsigned.aab" "$alias_name"
  jarsigner -verify -strict "$bundle" "$alias_name"
else
  echo 'Checking bundle contents only. This mode accepts unsigned Gradle artifacts.'
fi

bundletool validate --bundle="$bundle"
bundletool dump manifest --bundle="$bundle" | python3 scripts/verify_bundle_manifest.py
unzip -p "$bundle" base/assets/index.html | cmp - web/index.html
bundletool build-apks --bundle="$bundle" --mode=universal --output="$work/check.apks" \
  --ks="$work/test.p12" --ks-key-alias=qa --ks-pass="file:$work/test.pass" --aapt2="$bt/aapt2"
apk=$work/universal.apk
unzip -p "$work/check.apks" universal.apk > "$apk"
"$bt/apksigner" verify --verbose "$apk"
"$bt/zipalign" -c 4 "$apk"
"$bt/dexdump" -c "$apk"
unzip -p "$apk" assets/index.html | cmp - web/index.html
"$bt/aapt" dump badging "$apk" > "$work/badging"
grep -F "package: name='org.daycompass.planner' " "$work/badging"
grep -Fx "sdkVersion:'26'" "$work/badging"
grep -Fx "targetSdkVersion:'36'" "$work/badging"
grep -F "launchable-activity: name='org.daycompass.planner.MainActivity'" "$work/badging"

if [[ $mode != verify ]]; then
  mv "$bundle" "$output"
  bundle=$output
fi
sha256sum "$bundle"
