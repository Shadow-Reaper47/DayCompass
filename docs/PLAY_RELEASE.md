# Google Play release checklist

**Decision for 0.3.0-rc.5** — ready for controlled testing. Production approval is open. No Play Console submission has been made.

| Property | Candidate |
| --- | --- |
| Application ID | `org.daycompass.planner` |
| Version | `0.3.0-rc.5` · code 10 |
| Android support | API 26 minimum · API 36 target and compile |
| Artifact | Android App Bundle for Play · APK for direct testing |
| Signing | Temporary test keys locally · unsigned Gradle bundle in CI |

## Build gates

Run [the automated checks](QUALITY.md), then use JDK 17, Gradle 8.13 and Android SDK 36 with build tools 35.0.0. Both build paths use the same Android sources, application ID and embedded planner.

```bash
gradle -p play --no-daemon verifySharedManifest lintDebug assembleDebug assembleDebugAndroidTest bundleRelease
bash bundle.sh verify play/build/outputs/bundle/release/*.aab
```

An unsigned Gradle build is expected when signing credentials are absent. [Standalone test and authorized signing instructions](ANDROID_BUILD.md) cover the independent bundletool workflow. Never submit a QA bundle, a debug build or the downloadable test APK.

## Evidence needed from the publisher

| Gate | Required evidence |
| --- | --- |
| Publisher | Eligible adult or organization with a verified Play developer account. Confirm the legal developer name and support contact. |
| Identity | Confirm application ID availability, choose the production version, and use a version code greater than any previously uploaded build. |
| Signing | Enroll in Play App Signing. The release operator must verify the upload certificate, maintain a protected backup of the key and store credentials outside the repository. |
| Device testing | Install the signed candidate through the internal track. Check updates without data loss, offline launch, notifications, reboot, permission denial, local speech, lock, backup and restore. Record device, WebView version, build and outcome in the [device checklist](PRIVACY_COMPATIBILITY.md). |
| Privacy | Publish the reviewed [privacy notice](PRIVACY.md) at a public URL with a real contact, and make it available in the app. Review microphone, usage access, wellness entries, reminders, external provider data flows and retention. |
| Listing and forms | Supply real app screenshots, high-resolution store icon, feature graphic, description and support details. Complete Data safety, health apps, ads, target audience, content rating, app access and any applicable AI declarations. |
| Distribution | Meet applicable closed-testing requirements, review the Play pre-launch report and address crashes, ANRs and accessibility findings before staged rollout. |

Google lists a one-time US$25 developer registration fee and a minimum age of 18 for an individual account holder. New personal accounts subject to closed testing generally need 12 testers opted in continuously for 14 days before requesting production access. The responsible publisher should verify eligibility, fees and policy in the Console before submission. Approval is Google's decision.

[Registration](https://support.google.com/googleplay/android-developer/answer/6112435) · [Testing](https://support.google.com/googleplay/android-developer/answer/14151465) · [Target API](https://support.google.com/googleplay/android-developer/answer/11926878) · [Signing](https://support.google.com/googleplay/android-developer/answer/9859455) · [Health apps](https://support.google.com/googleplay/android-developer/answer/14738291)
