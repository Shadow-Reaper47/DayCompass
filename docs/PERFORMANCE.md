# Rendering performance · 0.3.0-rc.1

At 5,000 activities, the median time to render and lay out the weekly review fell from **51.60 ms to 14.75 ms** in a paired Chromium run. At 1,200 activities it fell from 29.10 ms to 16.95 ms. The smaller Goals fixture was 0.20 ms slower. Treat changes this small as inconclusive.

## Measurements

The table shows the baseline followed by the candidate. Times are medians in milliseconds. Lower is faster.

| Screen | 1,200 entries | 5,000 entries |
| --- | ---: | ---: |
| Today | 10.25 → 6.85 | 16.90 → 6.50 |
| Week | 29.10 → 16.95 | 51.60 → 14.75 |
| Calendar | 11.80 → 8.10 | 17.10 → 7.40 |
| Goals | 1.55 → 1.75 | 2.05 → 1.50 |
| Timetable | 3.05 → 1.95 | 4.70 → 1.75 |
| Nova | 3.65 → 3.25 | 6.45 → 3.00 |

[Recorded medians](qa/render-medians.json) · [Benchmark source](../tests/integration/benchmark.py)

## What changed

- Calculate the date bounds of each week once per review. Previously each entry triggered calendar arithmetic.
- Reuse timetable training samples when switching between views. Entries, schedule changes and midnight invalidate the cache.
- Rank prior activity matches in descending date order within one render. Once five exact matches are available, earlier entries cannot displace them. A unit test compares the optimized path with the exhaustive result on shuffled and tied entries.
- Android app usage is read on a worker thread. Native reminders retain eligible delayed alarms during a refresh and avoid showing titles from an earlier profile.

## Reproduction and limits

The comparison used the planner from `c6051f9` and the packaged page from `4c0e174` in the same Linux Chromium 156 process. Each used a clean profile with a 390 × 840 viewport and reduced motion. The fixture contains ten entries per day, four repeating titles and no attachments. It cycles through six screens 12 times, discards two warm-up cycles, and measures JavaScript rendering plus forced layout with `performance.now()`. Run the two hosts on separate loopback ports, then pass their URLs in baseline-first order.

```bash
DAYCOMPASS_URL=http://127.0.0.1:17565/,http://127.0.0.1:17349/ python3 tests/integration/benchmark.py
```

This workload favors repeated titles. An earlier run on the development page measured 40.50 → 10.50 ms for the same 5,000-entry weekly view. Scheduling, browser optimizations and sample order affect these numbers. They do not establish cold-start latency, GPU paint, battery use or a sustained frame rate.

Before stable distribution, capture cold and warm starts, scroll frame times, keyboard behavior, font scaling and memory on a physical low-memory Android device and a Windows laptop. Repeat with varied titles, attachments, active reminders and the display’s native refresh rate.
