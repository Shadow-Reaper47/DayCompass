package org.daycompass.planner;

import android.app.AppOpsManager;
import android.app.usage.UsageEvents;
import android.app.usage.UsageStatsManager;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Process;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;

/** Estimate foreground time since local midnight. Never persist the event stream. */
final class ScreenTime {
    static boolean allowed(Context context) {
        AppOpsManager ops = context.getSystemService(AppOpsManager.class);
        return ops != null && ops.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(),
            context.getPackageName()) == AppOpsManager.MODE_ALLOWED;
    }

    static String today(Context context) {
        if (!allowed(context)) return "null";

        long midnight = LocalDate.now().atStartOfDay(ZoneId.systemDefault()).toInstant().toEpochMilli();
        long now = System.currentTimeMillis();
        UsageStatsManager manager = context.getSystemService(UsageStatsManager.class);
        // Include events before midnight to account for apps already open at midnight.
        UsageEvents events = manager.queryEvents(midnight - 86400000L, now);
        if (events == null) return "null";
        UsageEvents.Event event = new UsageEvents.Event();
        Map<String, Long> totals = new HashMap<>();
        String active = null;
        long start = midnight;
        while (events.getNextEvent(event)) {
            int kind = event.getEventType();
            String app = event.getPackageName();
            boolean opened = kind == UsageEvents.Event.MOVE_TO_FOREGROUND;
            boolean closed = kind == UsageEvents.Event.MOVE_TO_BACKGROUND && app != null && app.equals(active);
            if (!opened && !closed && kind != UsageEvents.Event.SCREEN_NON_INTERACTIVE
                && kind != UsageEvents.Event.DEVICE_SHUTDOWN) continue;
            long at = Math.max(event.getTimeStamp(), midnight);
            if (active != null && at > start) totals.merge(active, at - start, Long::sum);
            active = opened ? app : null;
            start = at;
        }
        if (active != null) totals.merge(active, now - start, Long::sum);
        totals.remove(context.getPackageName());
        ArrayList<String> packages = new ArrayList<>(totals.keySet());
        packages.sort((a, b) -> totals.get(b).compareTo(totals.get(a)));
        PackageManager pm = context.getPackageManager();
        JSONArray result = new JSONArray();
        for (String name : packages) {
            long minutes = totals.get(name) / 60000;
            if (minutes < 1) break;
            String label = name;
            try {
                label = pm.getApplicationLabel(pm.getApplicationInfo(name, 0)).toString();
            } catch (PackageManager.NameNotFoundException ignored) { }
            try {
                result.put(new JSONObject().put("name", label).put("minutes", minutes));
            } catch (JSONException ignored) { }
        }
        return result.toString();
    }
}
