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
import java.util.UUID;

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

    private static void show(Context context, JSONObject item) throws JSONException {
        String id = item.getString("id");
        boolean sound = item.optBoolean("sound", true);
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
            .setContentTitle(item.getString("title"))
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

    // Alarm, boot and page updates all run on the main thread. Only an alarm/boot may post.
    static void update(Context context, String replacement) {
        SharedPreferences prefs = storage(context);
        AlarmManager manager = context.getSystemService(AlarmManager.class);
        JSONArray future = new JSONArray();
        long now = System.currentTimeMillis(), next = Long.MAX_VALUE;
        try {
            JSONArray list = new JSONArray(replacement == null ? prefs.getString("queue", "[]") : replacement);
            boolean allowed = enabled(context);
            for (int i = 0; i < list.length(); i++) {
                JSONObject item = list.getJSONObject(i);
                long at = item.getLong("at");
                if (at > now) {
                    next = Math.min(next, at);
                    future.put(item);
                } else if (replacement == null && allowed && at > now - 60 * 60 * 1000L) {
                    show(context, item);
                }
            }
            if (replacement != null && list.length() == 0) {
                context.getSystemService(NotificationManager.class).cancelAll();
                prefs.edit().remove("token").apply();
            }
            prefs.edit().putString("queue", future.toString()).apply();
            if (next == Long.MAX_VALUE) manager.cancel(alarm(context));
            else manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, next, alarm(context));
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
