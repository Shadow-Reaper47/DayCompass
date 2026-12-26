package org.daycompass.planner;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Decisions shared by inexact alarms, reboot and planner refreshes. */
final class ReminderQueue {
    static final class Item {
        final String id, title;
        final long at;
        final boolean sound;

        Item(String id, long at, String title, boolean sound) {
            this.id = id;
            this.at = at;
            this.title = title;
            this.sound = sound;
        }
    }

    final List<Item> future = new ArrayList<>();
    final List<Item> due = new ArrayList<>();
    long next = Long.MAX_VALUE;

    static ReminderQueue alarm(long now, List<Item> queued, boolean hideTitles) {
        ReminderQueue result = new ReminderQueue();
        for (Item item : queued) result.add(now, item, hideTitles);
        return result;
    }

    static ReminderQueue refresh(long now, List<Item> queued, List<Item> upcoming,
                                 List<Item> recent, boolean hideTitles) {
        ReminderQueue result = alarm(now, upcoming, hideTitles);
        // A save can race a delayed alarm. Only deliver occurrences still in both
        // the old queue and the planner's current, uncompleted recent activities.
        Map<String, Long> waiting = new HashMap<>();
        for (Item old : queued) if (old.at <= now) waiting.put(old.id, old.at);
        for (Item item : recent) {
            if (Long.valueOf(item.at).equals(waiting.remove(item.id))) result.add(now, item, hideTitles);
        }
        return result;
    }

    private void add(long now, Item item, boolean hideTitles) {
        if (hideTitles) item = new Item(item.id, item.at, "Planned activity", item.sound);
        if (item.at > now) {
            next = Math.min(next, item.at);
            future.add(item);
        } else if (item.at > now - 60 * 60 * 1000L) due.add(item);
    }
}
