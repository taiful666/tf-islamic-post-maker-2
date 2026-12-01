package com.taiful666.prosantirbarta;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.media.MediaScannerConnection;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.Toast;

import androidx.webkit.WebViewAssetLoader;
import androidx.webkit.WebViewClientCompat;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.Map;

/**
 * প্রশান্তির বার্তা: the web app (index.html and its data files) is packed inside the APK and shown in a WebView.
 * It works fully offline; internet is only needed for the Cartesia voice and the update check.
 */
public class MainActivity extends Activity {
    private static final String REPO = "taiful666/tf-islamic-post-maker-2";
    private static final String APK_URL = "https://github.com/" + REPO + "/releases/latest/download/prosantir-barta.apk";
    private static final int PICK_FILES = 41;

    private WebView web;
    private ValueCallback<Uri[]> pickCallback;
    private volatile boolean exporting = false;

    // files being saved in pieces
    private final Map<String, OutputStream> saving = new HashMap<>();
    private final Map<String, Uri> savingUri = new HashMap<>();
    private final Map<String, File> savingFile = new HashMap<>();
    private final Map<String, String> savingMime = new HashMap<>();
    private volatile Uri lastSaved;
    private volatile String lastMime;
    private volatile Uri lastVideo;
    private int idSeq = 0;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        web = new WebView(this);
        web.setBackgroundColor(0xFF000000);
        web.setLayerType(View.LAYER_TYPE_HARDWARE, null);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setTextZoom(100);   // phone font-size setting must not break the layout

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();
        web.setWebViewClient(new WebViewClientCompat() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return loader.shouldInterceptRequest(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if ("appassets.androidplatform.net".equals(u.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (pickCallback != null) pickCallback.onReceiveValue(null);
                pickCallback = callback;
                try {
                    Intent i = params.createIntent();
                    if (params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    startActivityForResult(i, PICK_FILES);
                } catch (Exception e) {
                    pickCallback = null;
                    return false;
                }
                return true;
            }
        });
        web.addJavascriptInterface(new Bridge(), "TFAndroid");
        web.loadUrl("https://appassets.androidplatform.net/assets/www/index.html");

        if (Build.VERSION.SDK_INT < 29 && checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.WRITE_EXTERNAL_STORAGE}, 7);
        }
        checkForUpdate();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == PICK_FILES && pickCallback != null) {
            Uri[] result = null;
            if (resultCode == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    int n = data.getClipData().getItemCount();
                    result = new Uri[n];
                    for (int k = 0; k < n; k++) result[k] = data.getClipData().getItemAt(k).getUri();
                } else if (data.getData() != null) {
                    result = new Uri[]{data.getData()};
                }
            }
            pickCallback.onReceiveValue(result);
            pickCallback = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    // while a video is being made, the page keeps running even if the app is briefly left
    @Override
    protected void onPause() {
        super.onPause();
        if (!exporting) web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    public void onBackPressed() {
        new AlertDialog.Builder(this)
                .setMessage("অ্যাপ বন্ধ করবেন?")
                .setPositiveButton("বন্ধ করুন", (d, w) -> finish())
                .setNegativeButton("না", null)
                .show();
    }

    @Override
    protected void onDestroy() {
        if (web != null) { web.destroy(); web = null; }
        super.onDestroy();
    }

    /* ---------- update check: a newer build on GitHub → offer to download it ---------- */
    private void checkForUpdate() {
        new Thread(() -> {
            try {
                HttpURLConnection c = (HttpURLConnection) new URL("https://api.github.com/repos/" + REPO + "/releases/latest").openConnection();
                c.setConnectTimeout(8000);
                c.setReadTimeout(8000);
                c.setRequestProperty("Accept", "application/vnd.github+json");
                if (c.getResponseCode() != 200) return;
                InputStream in = c.getInputStream();
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                int r;
                while ((r = in.read(buf)) > 0) bo.write(buf, 0, r);
                in.close();
                JSONObject j = new JSONObject(bo.toString("UTF-8"));
                String tag = j.optString("tag_name", "");          // v1.0.<build>
                int latest = Integer.parseInt(tag.substring(tag.lastIndexOf('.') + 1));
                if (latest <= BuildConfig.VERSION_CODE) return;
                String url = APK_URL;
                JSONArray assets = j.optJSONArray("assets");
                if (assets != null) for (int k = 0; k < assets.length(); k++) {
                    JSONObject a = assets.getJSONObject(k);
                    if (a.optString("name").endsWith(".apk")) url = a.optString("browser_download_url", url);
                }
                final String dl = url, ver = tag.replaceFirst("^v", "");
                runOnUiThread(() -> {
                    if (isFinishing()) return;
                    new AlertDialog.Builder(this)
                            .setTitle("নতুন ভার্সন এসেছে")
                            .setMessage("ভার্সন " + ver + " এসেছে। আপনার ফোনে আছে " + BuildConfig.VERSION_NAME + "।\n\nনামানোর পর ফাইলটা খুলে \"আপডেট\" চাপুন। আপনার কাজ, গান আর ব্যাকগ্রাউন্ড যেমন আছে তেমনই থাকবে।")
                            .setPositiveButton("নামাও", (d, w) -> {
                                try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(dl))); } catch (Exception ignored) { }
                            })
                            .setNegativeButton("পরে", null)
                            .show();
                });
            } catch (Exception ignored) { }
        }).start();
    }

    /* ---------- saving into the phone's gallery / downloads ---------- */
    private String folderFor(String mime) {
        if (mime.startsWith("video/")) return Environment.DIRECTORY_MOVIES;
        if (mime.startsWith("image/")) return Environment.DIRECTORY_PICTURES;
        return Environment.DIRECTORY_DOWNLOADS;
    }

    private synchronized String begin(String name, String mime) throws Exception {
        String id = "s" + (++idSeq);
        String dir = folderFor(mime);
        if (Build.VERSION.SDK_INT >= 29) {
            ContentValues v = new ContentValues();
            v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
            v.put(MediaStore.MediaColumns.MIME_TYPE, mime);
            v.put(MediaStore.MediaColumns.RELATIVE_PATH, dir + "/ProsantirBarta");
            v.put(MediaStore.MediaColumns.IS_PENDING, 1);
            Uri coll = mime.startsWith("video/") ? MediaStore.Video.Media.EXTERNAL_CONTENT_URI
                    : mime.startsWith("image/") ? MediaStore.Images.Media.EXTERNAL_CONTENT_URI
                    : MediaStore.Downloads.EXTERNAL_CONTENT_URI;
            Uri u = getContentResolver().insert(coll, v);
            if (u == null) throw new Exception("insert failed");
            saving.put(id, getContentResolver().openOutputStream(u));
            savingUri.put(id, u);
        } else {
            File d = new File(Environment.getExternalStoragePublicDirectory(dir), "ProsantirBarta");
            if (!d.exists() && !d.mkdirs()) d = getExternalFilesDir(null);
            File f = new File(d, name);
            saving.put(id, new FileOutputStream(f));
            savingFile.put(id, f);
        }
        savingMime.put(id, mime);
        return id;
    }

    private synchronized boolean finishSave(String id) {
        OutputStream o = saving.remove(id);
        if (o == null) return false;
        try { o.close(); } catch (Exception e) { return false; }
        String mime = savingMime.remove(id);
        Uri u = savingUri.remove(id);
        if (u != null) {
            ContentValues v = new ContentValues();
            v.put(MediaStore.MediaColumns.IS_PENDING, 0);
            getContentResolver().update(u, v, null, null);
            lastSaved = u;
            lastMime = mime;
            if (mime != null && mime.startsWith("video/")) lastVideo = u;
        }
        File f = savingFile.remove(id);
        if (f != null) {
            lastMime = mime;
            MediaScannerConnection.scanFile(this, new String[]{f.getAbsolutePath()}, new String[]{mime}, (path, uri) -> { lastSaved = uri; if (mime != null && mime.startsWith("video/")) lastVideo = uri; });
        }
        return true;
    }

    private class Bridge {
        @JavascriptInterface
        public String appVersion() { return BuildConfig.VERSION_NAME; }

        @JavascriptInterface
        public int versionCode() { return BuildConfig.VERSION_CODE; }

        @JavascriptInterface
        public void keepAwake(boolean on) {
            exporting = on;
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        @JavascriptInterface
        public String saveBegin(String name, String mime) {
            try { return begin(name, mime == null || mime.isEmpty() ? "application/octet-stream" : mime); } catch (Exception e) { return ""; }
        }

        @JavascriptInterface
        public boolean saveChunk(String id, String b64) {
            OutputStream o;
            synchronized (MainActivity.this) { o = saving.get(id); }
            if (o == null) return false;
            try { o.write(Base64.decode(b64, Base64.DEFAULT)); return true; } catch (Exception e) { return false; }
        }

        @JavascriptInterface
        public boolean saveEnd(String id) { return MainActivity.this.finishSave(id); }

        // older pages send the whole file at once
        @JavascriptInterface
        public void saveFile(String name, String mime, String b64) {
            String id = saveBegin(name, mime);
            boolean ok = !id.isEmpty() && saveChunk(id, b64) && saveEnd(id);
            runOnUiThread(() -> Toast.makeText(MainActivity.this, ok ? "সেভ হয়েছে: " + name : "সেভ করা যায়নি", Toast.LENGTH_SHORT).show());
        }

        @JavascriptInterface
        public void shareLast() {
            final Uri u = lastSaved;
            if (u == null) return;
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType(lastMime == null ? "video/mp4" : lastMime);
                i.putExtra(Intent.EXTRA_STREAM, u);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try { startActivity(Intent.createChooser(i, "শেয়ার করুন")); } catch (Exception ignored) { }
            });
        }

        // the post caption goes to the clipboard (Facebook ignores text sent with a video, so it is pasted by hand)
        @JavascriptInterface
        public boolean copyText(String text) {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm == null) return false;
                cm.setPrimaryClip(ClipData.newPlainText("ক্যাপশন", text == null ? "" : text));
                return true;
            } catch (Exception e) { return false; }
        }

        // share the last saved video together with its caption (also copied, ready to paste)
        @JavascriptInterface
        public void shareVideo(String text) {
            final Uri u = lastVideo != null ? lastVideo : lastSaved;
            if (u == null) return;
            copyText(text);
            runOnUiThread(() -> {
                Toast.makeText(MainActivity.this, "ক্যাপশন কপি হয়েছে, পোস্টে পেস্ট করুন", Toast.LENGTH_LONG).show();
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType("video/mp4");
                i.putExtra(Intent.EXTRA_STREAM, u);
                if (text != null && !text.isEmpty()) i.putExtra(Intent.EXTRA_TEXT, text);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try { startActivity(Intent.createChooser(i, "শেয়ার করুন")); } catch (Exception ignored) { }
            });
        }
    }
}
