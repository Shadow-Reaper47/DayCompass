package org.daycompass.planner;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;

public class MainActivity extends Activity {
    private static final String HOME = "https://daycompass.invalid/";
    private WebView web;
    private String pending;
    private ValueCallback<Uri[]> chooser;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        android.widget.FrameLayout frame = new android.widget.FrameLayout(this);
        frame.addView(web);
        frame.setOnApplyWindowInsetsListener((view, ins) -> {
            view.setPadding(ins.getSystemWindowInsetLeft(), ins.getSystemWindowInsetTop(),
                ins.getSystemWindowInsetRight(), ins.getSystemWindowInsetBottom());
            return ins;
        });
        setContentView(frame);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                if (HOME.equals(r.getUrl().toString())) {
                    try {
                        return new WebResourceResponse("text/html","UTF-8",getAssets().open("index.html"));
                    } catch (IOException ex) { throw new IllegalStateException(ex); }
                }
                if ("daycompass.invalid".equals(r.getUrl().getHost())) {
                    return new WebResourceResponse("text/plain","UTF-8",null);
                }
                return null;
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri uri = r.getUrl();
                if (r.hasGesture() && "https".equals(uri.getScheme())) {
                    try {startActivity(new Intent(Intent.ACTION_VIEW,uri));}
                    catch (android.content.ActivityNotFoundException e) {notice("No browser installed");}
                }
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (chooser != null) chooser.onReceiveValue(null);
                chooser = cb;
                startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),1);
                return true;
            }
        });
        web.addJavascriptInterface(new Object() {
            @JavascriptInterface public void save(String json) {
                runOnUiThread(() -> {
                    pending = json;
                    startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT)
                        .setType("application/json").putExtra(Intent.EXTRA_TITLE,"DayCompass.json"),2);
                });
            }
        },"AndroidBackup");
        web.loadUrl(HOME);
    }
    private void notice(String msg) { Toast.makeText(this,msg,Toast.LENGTH_LONG).show(); }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        Uri uri = result==RESULT_OK && data!=null ? data.getData() : null;
        if (code==1 && chooser!=null) {
            chooser.onReceiveValue(uri==null ? null : new Uri[]{uri});
            chooser=null;
        } else if (code==2 && uri!=null && pending!=null) {
            try (OutputStream out=getContentResolver().openOutputStream(uri)) {
                out.write(pending.getBytes("UTF-8"));
                notice("Backup saved");
            } catch(Exception e) { notice("Backup failed"); }
            pending=null;
        }
    }
}
