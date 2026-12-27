package org.daycompass.planner;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebView;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.TimeUnit;

/** Debug instrumentation only. Operates on a fresh, disposable emulator. */
public final class PlannerSmoke extends Instrumentation {
    private String stage;
    private Activity activity;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        stage = args.getString("stage", "");
        start();
    }

    private WebView findWebView(View view) {
        if (view instanceof WebView) return (WebView) view;
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) {
                WebView web = findWebView(group.getChildAt(i));
                if (web != null) return web;
            }
        }
        return null;
    }

    private boolean eval(String expression) throws Exception {
        ArrayBlockingQueue<String> result = new ArrayBlockingQueue<>(1);
        runOnMainSync(() -> {
            WebView web = findWebView(activity.getWindow().getDecorView());
            if (web == null) result.offer("false");
            else web.evaluateJavascript(expression, value -> result.offer(String.valueOf(value)));
        });
        return "true".equals(result.poll(5, TimeUnit.SECONDS));
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        try {
            Intent start = getTargetContext().getPackageManager()
                .getLaunchIntentForPackage(getTargetContext().getPackageName());
            if (start == null) throw new AssertionError("No launcher");
            activity = startActivitySync(start.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            long deadline = SystemClock.elapsedRealtime() + 45000;
            while (!eval("typeof window.nativeAction === 'function' && !!document.querySelector('nav button')"
                    + " && typeof AndroidBackup.schedule === 'function'")) {
                if (SystemClock.elapsedRealtime() > deadline) throw new AssertionError("Planner did not load");
                SystemClock.sleep(400);
            }
            if ("create".equals(stage)) {
                if (!eval("!!document.querySelector('#skipSetup') && localStorage.getItem(key)===null"))
                    throw new AssertionError("Requires a fresh profile");
                if (!eval("(() => {document.querySelector('#skipSetup').click();"
                        + "document.querySelector('.hero [data-act=log]').click();"
                        + "form.elements.title.value='Emulator check'; form.requestSubmit();"
                        + "return db.logs.length===1 && !modal.open && localStorage.getItem(key)!==null})()"))
                    throw new AssertionError("Offline entry was not saved");
                if (!eval("(() => {editDashboard(); form.elements.layout.value='compact';"
                        + "form.requestSubmit(); return !modal.open && db.dashboard.layout==='compact'})()"))
                    throw new AssertionError("Dashboard preference was not saved");
                // Exercise the same secure, offline asset URLs used for preview and synthesis.
                eval("Promise.all([fetch('/nova-samples.json').then(r=>r.json()),"
                    + "fetch('/nova-engine.bin').then(r=>r.arrayBuffer())])"
                    + ".then(([clips,engine])=>window.voicesReady=Object.keys(clips).length===24"
                    + " && engine.byteLength>1000000); true");
                deadline = SystemClock.elapsedRealtime() + 20000;
                while (!eval("window.voicesReady===true")) {
                    if (SystemClock.elapsedRealtime() > deadline) throw new AssertionError("Voice assets missing");
                    SystemClock.sleep(250);
                }
                // finish() kills the instrumented process immediately. Background the
                // activity first and allow WebView to commit asynchronous storage.
                runOnMainSync(() -> activity.moveTaskToBack(true));
                waitForIdleSync();
                SystemClock.sleep(5000);
            } else if ("verify".equals(stage)) {
                if (!eval("localStorage.getItem(key)!==null"))
                    throw new AssertionError("WebView profile storage absent after package reinstall");
                if (!eval("db.logs.length===1 && db.logs[0].title==='Emulator check'"))
                    throw new AssertionError("Saved profile did not restore the entry");
                if (!eval("document.querySelector('.dashboard').dataset.layout==='compact'"))
                    throw new AssertionError("Dashboard preference lost on reinstall");
                if (!eval("!modal.open && document.querySelector('main').innerText.includes('Emulator check')"))
                    throw new AssertionError("Restored entry not visible in Today");
            } else throw new AssertionError("Unknown stage");
            result.putString("result", "PASS-" + stage);
            finish(Activity.RESULT_OK, result);
        } catch (Throwable failure) {
            result.putString("failure", failure.toString());
            finish(Activity.RESULT_CANCELED, result);
        }
    }
}
