# Performance and accessibility

The release candidate reduces repeated date-format construction, bounds Nova nearest-neighbour sorting to five candidates, reuses tokenization and insight results only within one render, and avoids replacing unchanged navigation, action controls and page content. Theme styles and unchanged desktop widget status are no longer repeatedly applied. Page-entry motion is limited to view changes; backdrop blur is removed to reduce GPU work. System reduced-motion preferences remain respected.

A synthetic 1,200-entry browser regression checks navigation, unchanged DOM identity, horizontal overflow and reduced motion, and logs a diagnostic redraw duration. A separate unit test compares the optimized history selection against the previous stable sort. These checks are not a measured physical-device FPS guarantee.

Android Java files now live in a conventional package directory shared by the legacy APK and Gradle AAB builds; Android 30+ window insets explicitly include system bars, cutouts and keyboard. CI reports the full Android lint text and checks the bundle's native entry classes and shared page. Previous run 51917705534 passed Linux, Windows and four privacy tests but failed Android lint before AAB validation.

## Device sign-off still needed

Measure cold/warm startup, scrolling and navigation on a low-power Android phone and Windows laptop. Test 60/90/120 Hz where available, font scaling, keyboard, portrait/landscape, reduced motion, memory, battery, accessibility and long histories. Record device model, OS/WebView, dataset size, frame metrics and reproducible steps. Do not claim a stable release or a universal frame rate without this evidence.

## Recorded evidence

CI [51940992239](https://github.com/Shadow-Reaper47/DayCompass/actions/runs/51940992239) passed the Linux unit and browser integration steps (18 Node cases, five HTTP tests, all planner/setup/recovery/privacy cases and the large-history regression), and the Windows job. The synthetic browser unchanged redraw was 3.5 ms on that runner. A separate isolated before/after check scored 70 entries against 1,200 historical logs, repeated five times, with identical serialized results: baseline 453 ms, candidate 226 ms. This is a single synthetic measurement, not a physical-device FPS or startup guarantee.

The next Android build reached lint and reported the optional PACKAGE_USAGE_STATS declaration and an unchecked reminder broadcast. Android's documentation expressly allows user-granted usage access through Settings (https://developer.android.com/reference/android/Manifest.permission#PACKAGE_USAGE_STATS). The Play manifest now scopes the lint exception to that one permission; all other lint checks stay enabled and runtime AppOps is required. Reminder broadcasts now validate their action. Native usage history is calculated on a background thread with a short in-memory cache and UI refresh signal, avoiding synchronous event scans on the rendering path. The browser test uses synthetic bridge responses; the real native worker and permission/upgrade paths remain device checks.
