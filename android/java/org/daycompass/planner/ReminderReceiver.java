package org.daycompass.planner;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;
import org.daycompass.planner.ReminderQueue.Item;

/** One inexact alarm for the earliest reminder, even for a large timetable. */
public final class ReminderReceiver extends BroadcastReceiver {
    private static final String ALARM = "org.daycompass.planner.REMINDER_ALARM";
    private static final String SOUND = "reminders", SILENT = "quiet_reminders";
    private static final int FLAGS = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;

    private static SharedPreferences storage(Context context) {
        return context.getSharedPreferences("reminders", Context.MODE_PRIVATE);
    }

    static boolean enabled(Context context) {
        return context.getSystemService(NotificationManager.class).areNotificationsEnabled();
    }

    private static PendingIntent alarm(Context context) {
        return PendingIntent.getBroadcast(context, 0, new Intent(context, ReminderReceiver.class).setAction(ALARM), FLAGS);
    }

    // The launcher activity is exported. Accept actions only from our own pending intents.
    private static PendingIntent action(Context context, String id, String command) {
        SharedPreferences prefs = storage(context);
        String token = prefs.getString("token", null);
        if (token == null) {
            token = UUID.randomUUID().toString();
            prefs.edit().putString("token", token).apply();
        }
        Uri uri = new Uri.Builder().scheme("daycompass").authority(command).appendPath(id).build();
        Intent intent = new Intent(context, MainActivity.class).setData(uri)
            .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP)
            .putExtra("token", token);
        return PendingIntent.getActivity(context, 0, intent, FLAGS);
    }

    static void consume(MainActivity activity, Intent intent) {
        Uri uri = intent.getData();
        if (uri == null || !"daycompass".equals(uri.getScheme())) return;
        String token = storage(activity).getString("token", null);
        if (token == null || !token.equals(intent.getStringExtra("token"))) return;
        String command = uri.getAuthority(), id = uri.getLastPathSegment();
        if (id == null || !("done".equals(command) || "skip".equals(command)
            || "snooze".equals(command) || "reschedule".equals(command))) return;
        intent.removeExtra("token");
        activity.getSystemService(NotificationManager.class).cancel(id, 1);
        activity.dispatch(command, id);
    }

    private static void show(Context context, Item item) {
        String id = item.id;
        boolean sound = item.sound;
        String channelId = sound ? SOUND : SILENT;
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        NotificationChannel channel = new NotificationChannel(channelId,
            sound ? "Reminders" : "Quiet reminders",
            sound ? NotificationManager.IMPORTANCE_DEFAULT : NotificationManager.IMPORTANCE_LOW);
        if (!sound) channel.setSound(null, null);
        manager.createNotificationChannel(channel);
        // Android displays at most three buttons. Tapping the card opens rescheduling.
        Notification.Builder builder = new Notification.Builder(context, channelId)
            .setSmallIcon(R.drawable.notification)
            .setVisibility(Notification.VISIBILITY_PRIVATE)
            .setCategory(Notification.CATEGORY_REMINDER)
            .setContentTitle(item.title)
            .setContentText("Tap to reschedule")
            .setContentIntent(action(context, id, "reschedule"))
            .setAutoCancel(true)
            .setTimeoutAfter(6 * 60 * 60 * 1000L);
        for (String label : new String[]{"Done", "Snooze", "Skip"}) {
            builder.addAction(new Notification.Action.Builder(null, label,
                action(context, id, label.toLowerCase(java.util.Locale.ROOT))).build());
        }
        manager.notify(id, 1, builder.build());
    }

    private static List<Item> read(JSONArray list) throws JSONException {
        List<Item> result = new ArrayList<>();
        for (int i = 0; i < list.length(); i++) {
            JSONObject item = list.getJSONObject(i);
            result.add(new Item(item.getString("id"), item.getLong("at"),
                item.getString("title"), item.optBoolean("sound", true)));
        }
        return result;
    }

    // Alarm, boot and page updates all run on the main thread.
    static void update(Context context, String replacement) {
        SharedPreferences prefs = storage(context);
        AlarmManager manager = context.getSystemService(AlarmManager.class);
        NotificationManager notifications = context.getSystemService(NotificationManager.class);
        long now = System.currentTimeMillis();
        try {
            // A profile switch sends [] before reloading. An empty upcoming list
            // within an enabled profile still allows actions on visible cards.
            boolean reset = "[]".equals(replacement);
            JSONObject page = reset || replacement == null ? null : new JSONObject(replacement);
            if (reset || (page != null && !page.getBoolean("enabled")) || !enabled(context)) {
                prefs.edit().clear().apply();
                notifications.cancelAll();
                manager.cancel(alarm(context));
                return;
            }
            boolean wasPrivate = prefs.getBoolean("private", false);
            String previous = prefs.getString("profile", null);
            String profile = page == null ? previous : page.getString("profile");
            boolean switched = page != null && !profile.equals(previous);
            boolean hideTitles = page == null ? wasPrivate : page.getBoolean("private");
            List<Item> queued = switched ? Collections.emptyList()
                : read(new JSONArray(prefs.getString("queue", "[]")));
            ReminderQueue queue = page == null ? ReminderQueue.alarm(now, queued, hideTitles)
                : ReminderQueue.refresh(now, queued, read(page.getJSONArray("reminders")),
                    read(page.getJSONArray("recent")), hideTitles);
            JSONArray future = new JSONArray();
            for (Item item : queue.future) {
                future.put(new JSONObject().put("id", item.id).put("at", item.at)
                    .put("title", item.title).put("sound", item.sound));
            }
            SharedPreferences.Editor edit = prefs.edit().putString("queue", future.toString())
                .putString("profile", profile).putBoolean("private", hideTitles);
            if (switched || (hideTitles && !wasPrivate)) {
                notifications.cancelAll();
                edit.remove("token");
            }
            edit.apply();
            if (queue.next == Long.MAX_VALUE) manager.cancel(alarm(context));
            else manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, queue.next, alarm(context));
            for (Item item : queue.due) show(context, item);
        } catch (JSONException | SecurityException ex) {
            if (context instanceof MainActivity) ((MainActivity)context).notice("Could not schedule reminders.");
        }
    }

    @Override public void onReceive(Context context, Intent intent) {
        String action = intent == null ? null : intent.getAction();
        if (ALARM.equals(action) || Intent.ACTION_BOOT_COMPLETED.equals(action)
            || Intent.ACTION_MY_PACKAGE_REPLACED.equals(action) || Intent.ACTION_TIME_CHANGED.equals(action)) {
            update(context, null);
        }
    }
}
