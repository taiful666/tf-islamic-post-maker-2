package com.taiful666.prosantirbarta;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;

/* Runs only while a video is being made: shows "ভিডিও তৈরি হচ্ছে…" and keeps the processor awake,
   so the export goes on even when the screen is turned off. */
public class ExportService extends Service {
    // a new channel without the dot on the app icon (a channel's badge setting cannot be changed once made, so the old one is removed)
    private static final String CH = "export_v2";
    private static final int ID = 7;
    static volatile boolean running = false;
    private static long lastPost = 0;
    private PowerManager.WakeLock lock;

    /* takes the "ভিডিও তৈরি হচ্ছে…" notification away for sure (also one left behind by an older version) */
    static void clear(Context c) {
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.cancel(ID);
        } catch (Exception ignored) { }
    }

    private static Notification build(Context c, int pct) {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null && nm.getNotificationChannel(CH) == null) {
                NotificationChannel ch = new NotificationChannel(CH, "ভিডিও তৈরি", NotificationManager.IMPORTANCE_LOW);
                ch.setShowBadge(false);
                nm.createNotificationChannel(ch);
                try { nm.deleteNotificationChannel("export"); } catch (Exception ignored) { }
            }
        }
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, CH) : new Notification.Builder(c);
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(c, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        b.setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle("ভিডিও তৈরি হচ্ছে…")
                .setContentText(pct > 0 ? pct + "% · স্ক্রিন বন্ধ করলেও চলবে" : "স্ক্রিন বন্ধ করলেও চলবে")
                .setProgress(100, Math.max(0, pct), pct <= 0)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setContentIntent(pi);
        return b.build();
    }

    // only while the video is really being made, and not faster than the phone accepts (else updates are dropped and a stale % stays)
    static void progress(Context c, int pct) {
        if (!running) return;
        long now = System.currentTimeMillis();
        if (pct < 100 && now - lastPost < 900) return;
        lastPost = now;
        try {
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.notify(ID, build(c, pct));
        } catch (Exception ignored) { }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        running = true;
        Notification n = build(this, 0);
        try {
            if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
            else startForeground(ID, n);
        } catch (Exception e) { running = false; clear(this); stopSelf(); return START_NOT_STICKY; }
        if (lock == null) {
            PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
            if (pm != null) {
                lock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "prosantirbarta:export");
                lock.acquire(60 * 60 * 1000L);
            }
        }
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        running = false;
        if (lock != null && lock.isHeld()) lock.release();
        lock = null;
        stopForeground(true);
        clear(this);
        super.onDestroy();
    }

    // the app was swiped away from recent apps: nothing is being made any more
    @Override
    public void onTaskRemoved(Intent rootIntent) {
        running = false;
        clear(this);
        stopSelf();
        super.onTaskRemoved(rootIntent);
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }
}
