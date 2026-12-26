# Build and check Android bundles

Use the [Gradle build](PLAY_RELEASE.md) for Android lint and the Play project. The standalone script also builds a local Android App Bundle directly from `android/` and `web/` using AAPT2, javac, D8 and bundletool. It works without Gradle and checks bundles produced by either build.

## Local QA

Run from the project root on Linux x86-64 with Bash, JDK 17 or 21, Python 3, OpenSSL, curl, zip, unzip and GNU core utilities. In the cloud workspace, `bash setup.sh` installs the SDK files under `/workspace/daycompass-tools`. For an existing SDK set `ANDROID_HOME` and install `platforms;android-36` and `build-tools;35.0.0` through SDK Manager.

```sh
bash bundle.sh test
```

The first run downloads [Google bundletool 1.18.3](https://github.com/google/bundletool/releases/tag/1.18.3) and checks the pinned SHA-256 before use. For offline operation, set `BUNDLETOOL_JAR` to the absolute path of the same `bundletool-all-1.18.3.jar`. The script also verifies cached and supplied files.

`DayCompass-test.aab` uses a fresh disposable key. Never upload it. The script discards this key and the derived APK at exit. Test signatures and output checksums change between builds. Only use the file named in a successful run's final SHA-256 line. A failed build leaves prior outputs in place.

To check an existing bundle against this checkout, including an unsigned Gradle release candidate, run the following after building it.

```sh
bash bundle.sh verify play/build/outputs/bundle/release/*.aab
```

Pass a single file. This command checks contents only and cannot establish the signer's identity.

## What the checks cover

- `bundletool validate` checks bundle structure. The base manifest must match the shared version and permissions. Debuggable builds, test-only builds, enabled backup and cleartext traffic fail the check.
- A test-signed universal APK generated from the AAB must pass APK signature, alignment and DEX checksum checks. The script checks the application ID, launcher, minimum API 26 and target API 36.
- The AAB and derived APK must both contain an exact copy of `web/index.html`.

A successful result still requires [device and release checks](PLAY_RELEASE.md). Generating a universal APK does not exercise device-specific splits, installation, updates, permissions or WebView behavior.

## Authorized upload-key build

The release operator can provide the same four secrets as the Gradle build in a protected environment. Set `DAYCOMPASS_KEYSTORE` to an absolute path outside the repository, `DAYCOMPASS_KEY_ALIAS` to the upload key alias, and supply `DAYCOMPASS_STORE_PASSWORD` and `DAYCOMPASS_KEY_PASSWORD`. Do not commit keys, print passwords or put passwords into command history.

```sh
bash bundle.sh release
```

This produces `DayCompass.aab` only after signing with the supplied key, verifying the JAR signature against its keystore alias in strict mode and completing the package checks. There is no fallback signing key. Confirm the certificate matches the registered upload certificate before distribution. The release script only builds local files.
