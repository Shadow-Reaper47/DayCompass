# DayCompass personalization preview

This development branch builds on 0.3.0 RC 5. The files in `downloads/` and the package version still identify the current prerelease. Build the branch [from source](BUILD.md) to try the new interface.

<img src="images/home-night.png" width="23%" alt="Evening plan with the moon and a bedtime routine"> <img src="images/customize-today.png" width="23%" alt="Reorder, show or hide Today cards"> <img src="images/quick-actions.png" width="23%" alt="Keyboard shortcuts and action search"> <img src="images/trends.png" width="23%" alt="Monthly time comparison and category breakdown">

## Make Today your own

On **Today**, select **Customize Today**. Drag a handle or use the up and down buttons to arrange the cards. Hide a card by clearing its checkbox. You can also choose quick buttons, turn off daily encouragement and select a compact, comfortable or detailed view. **Save dashboard** applies the layout only to the current profile. **Restore defaults** lets you review the original layout before saving.

If you hide the day log, date controls remain available. A running stopwatch stays accessible even if its shortcut is hidden. The tour temporarily shows the standard cards and restores the saved layout on exit.

In **Settings → Appearance & motion**, try an accent, a theme (including AMOLED), text size, spacing and animation speed. Closing the form without saving discards the preview. Performance mode removes the illustration and disables motion. The device’s reduced motion preference also takes priority.

## Quick actions and shortcuts

Select the search icon in the app header or press **Ctrl + K**. Search by task, use the arrow keys to choose a result and press Enter. Escape closes the menu.

| Keys | Action |
| --- | --- |
| Ctrl + K | Open Quick actions |
| Alt + 1 through 6 | Today, Timetable, Calendar, Week, Goals, Nova |
| Alt + L | Log on the selected date, or plan on a future date |
| Alt + P | Plan an activity |
| Alt + T | Open the stopwatch |
| Ctrl + Shift + F | Search activity history |
| Ctrl + comma | Open Settings |
| Ctrl + Z | Undo while the Undo button is available |

Shortcuts operate in the active DayCompass window. They pause in form fields, dialogs, guided tours and locked profiles. The optional Windows tray shortcut remains separate. Some system shortcuts can take precedence. All commands are also available through the interface.

## Review a period

Choose **Week → Explore trends**. Switch between weekly and monthly views, browse adjacent periods and select a category. The calendar shows minutes relative to the busiest day in that selection. Select a date to open the journal or filtered history. The longest streak counts consecutive dates with entries in the selected category and period. Goal streaks retain their own rest-day rules.

An ongoing period is compared with the same number of dates in the previous period, up to its last date. Finished months compare full months. Both ranges are displayed. Category shares always use total time across all categories.

## Nova

The chat displays who wrote each message. The indicator changes when listening, preparing local speech or speaking. Use **Stop speaking** to interrupt a reply. Voice settings, the optional offline pack and the device fallback use the existing engine.

## Verification

Run `bash scripts/qa.sh`. The [personalization tests](../test_personalization.py) exercise preferences, drag and arrow controls, hidden cards, theme cancellation, performance mode, category filtering and leap days. [Keyboard tests](../test_accessibility.py) cover dialogs, focus, drafts, undo and the lock. The optional [accessibility scan](../tests/integration/scan_accessibility.py) includes Quick actions, Customize Today and Explore trends.
