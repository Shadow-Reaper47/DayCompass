package org.daycompass.planner;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.daycompass.planner.ReminderQueue.Item;

/** Runs without the Android SDK. See tests/android/run.sh. */
public final class ReminderQueueTest {
    private static final long NOW = 10000000L;
    private static final List<Item> NONE = Collections.emptyList();

    private static Item item(String id, long offset) {
        return new Item(id, NOW + offset, "Private appointment", false);
    }

    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    public static void main(String[] args) {
        Item later = item("later", 5000);
        Item first = item("first", 1500);
        Item late = item("late", -2000);
        Item removed = item("removed", -5000);
        Item expired = item("expired", -3600000);
        List<Item> saved = Arrays.asList(later, late, removed, expired, first);
        List<Item> upcoming = Arrays.asList(later, first);
        List<Item> recent = Arrays.asList(late, expired, item("never-queued", -1000));

        ReminderQueue alarm = ReminderQueue.alarm(NOW, saved, false);
        check(alarm.next == first.at && alarm.future.size() == 2, "Schedule the earliest future item");
        check(alarm.due.size() == 2, "Ignore expired alarms after reboot");
        ReminderQueue refresh = ReminderQueue.refresh(NOW, saved, upcoming, recent, true);
        check(refresh.due.size() == 1 && refresh.due.get(0).id.equals("late"),
            "Only still-relevant, previously queued alarms should catch up");
        check(refresh.due.get(0).title.equals("Planned activity") && !refresh.due.get(0).sound,
            "Redact a delayed reminder after setting a PIN and respect sound preferences");
        check(refresh.future.get(0).title.equals("Planned activity"), "Redact titles before storage");
        check(ReminderQueue.refresh(NOW, refresh.future, upcoming, recent, true).due.isEmpty(),
            "Refresh must not deliver the same alarm twice");
        check(ReminderQueue.refresh(NOW, NONE, upcoming, recent, false).due.isEmpty(),
            "New profiles must not pick up another profile's late reminders");
        check(ReminderQueue.refresh(NOW, saved, NONE, Arrays.asList(item("late", -1000)), false).due.isEmpty(),
            "Never revive an instance that changed time");
        ReminderQueue boundary = ReminderQueue.refresh(NOW, NONE, Arrays.asList(item("now", 0)), NONE, false);
        check(boundary.due.size() == 1 && boundary.next == Long.MAX_VALUE,
            "An item due while crossing the bridge must fire instead of disappearing");
        System.out.println("Android reminder queue tests passed");
    }
}
