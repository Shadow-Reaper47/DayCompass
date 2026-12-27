package org.daycompass.planner;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.KeyguardManager;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.hardware.biometrics.BiometricManager.Authenticators;
import android.hardware.biometrics.BiometricPrompt;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.SystemClock;
import android.provider.Settings;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.*;
import android.widget.FrameLayout;
import android.widget.Toast;
import org.json.JSONObject;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.ArrayDeque;
import java.util.concurrent.atomic.AtomicBoolean;

public class MainActivity extends Activity {
    private static final String HOME = "https://daycompass.invalid/";
    private static final int OPEN = 1, SAVE = 2, CREDENTIAL = 3, NOTIFICATIONS = 4;
    private WebView web;
    private NativeVoice voice;
    private byte[] pending;
    private ValueCallback<Uri[]> chooser;
    private CancellationSignal authentication;
    private boolean loaded;
    private boolean stopped;
    // Only in-memory aggregates; never make the WebView wait for UsageEvents scans.
    private final AtomicBoolean usageBusy = new AtomicBoolean(false);
    private volatile String usageCache = null;
    private volatile long usageAt = 0;
    private volatile LocalDate usageDay = null;
    private final ArrayDeque<String> callbacks = new ArrayDeque<>();

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(false);
        voice = new NativeVoice(this);
        web = new WebView(this);
        FrameLayout frame = new FrameLayout(this);
        frame.addView(web);
        frame.setOnApplyWindowInsetsListener((view, ins) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets safe = ins.getInsets(
                    android.view.WindowInsets.Type.systemBars() |
                    android.view.WindowInsets.Type.displayCutout() |
                    android.view.WindowInsets.Type.ime());
                view.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            } else {
                view.setPadding(ins.getSystemWindowInsetLeft(), ins.getSystemWindowInsetTop(),
                    ins.getSystemWindowInsetRight(), ins.getSystemWindowInsetBottom());
            }
            return ins;
        });
        setContentView(frame);
        frame.requestApplyInsets();
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (request.isForMainFrame() && HOME.equals(uri.toString())) {
                    try {
                        return new WebResourceResponse("text/html", "UTF-8", getAssets().open("index.html"));
                    } catch (IOException ex) {
                        runOnUiThread(() -> offerReload("The planner could not be opened."));
                        return new WebResourceResponse("text/plain", "UTF-8", null);
                    }
                }
                if (!request.isForMainFrame() && "GET".equals(request.getMethod())) {
                    String url = uri.toString();
                    if ((HOME + "nova-engine.bin").equals(url) || (HOME + "nova-samples.json").equals(url)
                            || (HOME + "nova-licenses.txt").equals(url)) {
                        String name = url.substring(HOME.length());
                        String mime = name.endsWith(".bin") ? "application/octet-stream"
                            : name.endsWith(".json") ? "application/json" : "text/plain";
                        try {
                            return new WebResourceResponse(mime, null, getAssets().open(name));
                        } catch (IOException ex) {
                            return new WebResourceResponse("text/plain", "UTF-8", null);
                        }
                    }
                }
                // The bundled page may fetch HTTPS data, but never load another document.
                if (request.isForMainFrame() || !"https".equals(uri.getScheme())
                    || "daycompass.invalid".equals(uri.getHost())) {
                    return new WebResourceResponse("text/plain", "UTF-8", null);
                }
                return null;
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if (request.isForMainFrame() && request.hasGesture() && "https".equals(uri.getScheme())) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                    catch (ActivityNotFoundException | SecurityException ex) { notice("No browser available."); }
                }
                return true;
            }
            @Override public void onPageStarted(WebView v, String url, android.graphics.Bitmap favicon) {
                loaded = false;
            }
            @Override public void onPageFinished(WebView v, String url) {
                if (v != web) return;
                loaded = HOME.equals(url);
                if (loaded) while (!callbacks.isEmpty()) web.evaluateJavascript(callbacks.remove(), null);
            }
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail detail) {
                // Android cannot reuse a WebView whose renderer exited (including low memory).
                if (v == web) {
                    chooser = null;
                    voice.destroy();
                    releaseWebView();
                    offerReload("The planner stopped. Unsaved edits may have been lost.");
                }
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (chooser != null || pending != null) {
                    cb.onReceiveValue(null);
                    notice("Finish choosing a file first.");
                    return true;
                }
                chooser = cb;
                String[] types = params.getAcceptTypes();
                String type = types.length == 1 && types[0].startsWith("image/") ? types[0] : "*/*";
                try {
                    startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType(type)
                        .putExtra(Intent.EXTRA_LOCAL_ONLY, true).addCategory(Intent.CATEGORY_OPENABLE), OPEN);
                } catch (ActivityNotFoundException | SecurityException ex) {
                    chooser = null;
                    cb.onReceiveValue(null);
                    notice("No file picker available.");
                }
                return true;
            }
        });
        web.addJavascriptInterface(new Bridge(), "AndroidBackup");
        web.loadUrl(HOME);
        ReminderReceiver.consume(this, getIntent());
    }

    private void offerReload(String message) {
        if (isFinishing() || isDestroyed()) return;
        new AlertDialog.Builder(this).setTitle("DayCompass").setMessage(message)
            .setPositiveButton("Reload", (dialog, which) -> recreate())
            .setNegativeButton("Close", (dialog, which) -> finish())
            .setCancelable(false).show();
    }

    private void releaseWebView() {
        if (web == null) return;
        WebView previous = web;
        web = null;
        callbacks.clear();
        if (previous.getParent() instanceof ViewGroup) ((ViewGroup)previous.getParent()).removeView(previous);
        previous.destroy();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        ReminderReceiver.consume(this, intent);
    }

    void dispatch(String action, String payload) {
        if (web == null || isDestroyed()) return;
        // Cold starts from an action can race asynchronous page initialization.
        String js = "(function deliver(n){if(typeof window.nativeAction==='function')window.nativeAction("
            + JSONObject.quote(action) + "," + JSONObject.quote(payload)
            + ");else if(n) setTimeout(deliver,100,n-1)})(100)";
        if (loaded) web.evaluateJavascript(js, null);
        else callbacks.add(js);
    }

    void notice(String msg) { Toast.makeText(this, msg, Toast.LENGTH_LONG).show(); }

    private final class Bridge {
        @JavascriptInterface public void save(String text) { saveAs(text, "DayCompass.json"); }
        @JavascriptInterface public void saveAs(String text, String filename) {
            if (text == null) return;
            byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
            runOnUiThread(() -> export(bytes, filename));
        }
        @JavascriptInterface public void saveBinary(String base64, String filename) {
            if (base64 == null) return;
            try {
                byte[] bytes = ExportFile.attachment(base64);
                runOnUiThread(() -> export(bytes, filename));
            } catch (IllegalArgumentException ex) {
                runOnUiThread(() -> notice("Invalid attachment or file exceeds 512 KiB."));
            }
        }
        @JavascriptInterface public void schedule(String list) {
            if (list != null) runOnUiThread(() -> ReminderReceiver.update(MainActivity.this, list));
        }
        @JavascriptInterface public boolean notificationsEnabled() {
            return ReminderReceiver.enabled(MainActivity.this);
        }
        @JavascriptInterface public void requestNotifications() {
            runOnUiThread(() -> {
                if (notificationsEnabled()) dispatch("notifications", "granted");
                else if (Build.VERSION.SDK_INT >= 33) {
                    requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, NOTIFICATIONS);
                } else {
                    openSettings(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                        .putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()), NOTIFICATIONS);
                }
            });
        }
        // Use Android's package-specific settings. The OS owns the final
        // confirmation and no package-deletion permission is required.
        @JavascriptInterface public void uninstall() {
            runOnUiThread(() -> {
                if (stopped || web == null || !loaded || !hasWindowFocus()) return;
                try {
                    startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.fromParts("package", getPackageName(), null)));
                } catch (ActivityNotFoundException | SecurityException ex) {
                    dispatch("removalError", "Open Android Settings → Apps → DayCompass to uninstall.");
                }
            });
        }
        @JavascriptInterface public void unlock() { runOnUiThread(MainActivity.this::authenticate); }
        @JavascriptInterface public void speak(String text) {
            runOnUiThread(() -> { if (!stopped && web != null) voice.speak(text); });
        }
        @JavascriptInterface public void stopSpeaking() { runOnUiThread(voice::stopSpeaking); }
        @JavascriptInterface public void listen() {
            runOnUiThread(() -> { if (!stopped && web != null) voice.listen(); });
        }
        @JavascriptInterface public void stopListening() { runOnUiThread(voice::cancelListening); }
        @JavascriptInterface public String usageToday() {
            try {
                if (!ScreenTime.allowed(MainActivity.this)) {
                    usageCache = null;
                    usageAt = 0;
                    usageDay = null;
                    return "null";
                }
                LocalDate today = LocalDate.now();
                long now = SystemClock.elapsedRealtime();
                String cached = today.equals(usageDay) ? usageCache : null;
                if ((cached == null || now - usageAt >= 30000L) && usageBusy.compareAndSet(false, true)) {
                    new Thread(() -> {
                        String result;
                        try { result = ScreenTime.today(MainActivity.this); }
                        catch (RuntimeException ex) { result = "null"; }
                        usageCache = result;
                        usageDay = today;
                        usageAt = SystemClock.elapsedRealtime();
                        usageBusy.set(false);
                        runOnUiThread(() -> dispatch("androidUsage", ""));
                    }, "DayCompass usage").start();
                }
                return cached == null ? "{\"loading\":true}" : cached;
            } catch (RuntimeException ex) { return "null"; }
        }
        @JavascriptInterface public void requestUsageAccess() {
            runOnUiThread(() -> openSettings(new Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS)
                .setData(Uri.parse("package:" + getPackageName())), -1));
        }
    }

    private void openSettings(Intent intent, int code) {
        try { startActivityForResult(intent, code); }
        catch (ActivityNotFoundException | SecurityException ex) {
            if (intent.getData() != null) openSettings(intent.setData(null), code);
            else notice("Please open Android settings to change this permission.");
        }
    }

    private void export(byte[] bytes, String filename) {
        if (web == null || isFinishing()) return;
        if (pending != null || chooser != null) {
            notice("Finish choosing a file first.");
            return;
        }
        pending = bytes;
        String name = ExportFile.name(filename);
        String extension = name.substring(name.lastIndexOf('.') + 1).toLowerCase(java.util.Locale.ROOT);
        String type = MimeTypeMap.getSingleton().getMimeTypeFromExtension(extension);
        if (type == null) type = "application/octet-stream";
        try {
            startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(type)
                .putExtra(Intent.EXTRA_TITLE, name).putExtra(Intent.EXTRA_LOCAL_ONLY, true)
                .addCategory(Intent.CATEGORY_OPENABLE), SAVE);
        } catch (ActivityNotFoundException | SecurityException ex) {
            pending = null;
            notice("No file picker available.");
        }
    }

    private void writeDocument(Uri uri, byte[] bytes) {
        new Thread(() -> {
            try (OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                if (out == null) throw new IOException();
                out.write(bytes);
            } catch (IOException | RuntimeException ex) {
                // Document providers can also reject the URI or write mode at runtime.
                runOnUiThread(() -> notice("Could not save file."));
                return;
            }
            runOnUiThread(() -> notice("File saved."));
        }, "DayCompass export").start();
    }

    private void authenticate() {
        if (authentication != null) return;
        KeyguardManager keyguard = getSystemService(KeyguardManager.class);
        if (!keyguard.isDeviceSecure()) {
            dispatch("unlock", "unavailable");
            return;
        }
        if (Build.VERSION.SDK_INT < 29) {
            Intent prompt = keyguard.createConfirmDeviceCredentialIntent("Unlock DayCompass", null);
            if (prompt == null) dispatch("unlock", "unavailable");
            else {
                try { startActivityForResult(prompt, CREDENTIAL); }
                catch (ActivityNotFoundException | SecurityException ex) { dispatch("unlock", "unavailable"); }
            }
            return;
        }
        BiometricPrompt.Builder prompt = new BiometricPrompt.Builder(this).setTitle("Unlock DayCompass");
        if (Build.VERSION.SDK_INT >= 30) {
            prompt.setAllowedAuthenticators(Authenticators.BIOMETRIC_STRONG | Authenticators.DEVICE_CREDENTIAL);
        } else prompt.setDeviceCredentialAllowed(true);
        authentication = new CancellationSignal();
        prompt.build().authenticate(authentication, getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
            @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                authentication = null;
                dispatch("unlock", "ok");
            }
            @Override public void onAuthenticationError(int code, CharSequence reason) {
                authentication = null;
                dispatch("unlock", "cancel");
            }
        });
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        boolean granted = results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED;
        if (code == NativeVoice.MICROPHONE) {
            voice.permissionResult(granted);
        } else if (code == NOTIFICATIONS) dispatch("notifications", granted ? "granted" : "denied");
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (uri != null && !"content".equals(uri.getScheme())) uri = null;
        if (code == OPEN) {
            ValueCallback<Uri[]> callback = chooser;
            chooser = null;
            if (callback != null) callback.onReceiveValue(uri == null ? null : new Uri[]{uri});
            if (result == RESULT_OK && (callback == null || uri == null)) notice("Please choose the file again.");
        } else if (code == SAVE) {
            if (uri != null && pending != null) writeDocument(uri, pending);
            else if (result == RESULT_OK) notice("Please export the file again.");
            pending = null;
        } else if (code == CREDENTIAL) dispatch("unlock", result == RESULT_OK ? "ok" : "cancel");
        else if (code == NOTIFICATIONS) dispatch("notifications", ReminderReceiver.enabled(this) ? "granted" : "denied");
    }

    @Override protected void onStart() {
        super.onStart();
        stopped = false;
    }

    @Override protected void onPause() {
        // Older Android releases lack setRecentsScreenshotEnabled.
        if (Build.VERSION.SDK_INT < 33) getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        super.onPause();
    }

    @Override protected void onResume() {
        super.onResume();
        if (Build.VERSION.SDK_INT < 33) getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
    }

    @Override protected void onStop() {
        stopped = true;
        voice.cancelListening();
        if (pending == null && chooser == null && authentication == null) dispatch("hide", "");
        voice.stopSpeaking();
        super.onStop();
    }

    @Override protected void onDestroy() {
        if (authentication != null) authentication.cancel();
        if (chooser != null) chooser.onReceiveValue(null);
        voice.destroy();
        releaseWebView();
        super.onDestroy();
    }
}
