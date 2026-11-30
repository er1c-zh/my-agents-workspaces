package dev.mitv.adbkeeper;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.ContentResolver;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;
import android.provider.Settings;
import android.util.Log;

/**
 * Keeps adb_enabled set to 1 for a few minutes after boot, so the Xiaomi
 * settings receiver (which clears it on BOOT_COMPLETED) loses the race.
 */
public class KeeperService extends Service {
    static final String TAG = "AdbKeeper";
    private static final String CHANNEL = "keeper";
    private static final long DURATION_MS = 180000L;
    private static final long STEP_MS = 10000L;

    private static ContentResolver sResolver;

    static void attach(ContentResolver resolver) {
        sResolver = resolver;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        attach(getApplicationContext().getContentResolver());
        startForegroundSafely();
        new Thread(new Runnable() {
            @Override
            public void run() {
                long end = System.currentTimeMillis() + DURATION_MS;
                while (System.currentTimeMillis() < end) {
                    boolean ok = setAdbEnabled(1);
                    Log.i(TAG, "adb_enabled=1 ok=" + ok + " now=" + getAdbEnabled());
                    try {
                        Thread.sleep(STEP_MS);
                    } catch (InterruptedException ignored) {
                        // keep going until the window closes
                    }
                }
                stopSelf();
            }
        }).start();
        return START_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private void startForegroundSafely() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationManager nm = getSystemService(NotificationManager.class);
            if (nm != null) {
                nm.createNotificationChannel(new NotificationChannel(
                        CHANNEL, "ADB keeper", NotificationManager.IMPORTANCE_MIN));
            }
            Notification n = new Notification.Builder(this, CHANNEL)
                    .setSmallIcon(android.R.drawable.stat_sys_download_done)
                    .setContentTitle("ADB Keeper")
                    .setContentText("keeping adb enabled after boot")
                    .build();
            startForeground(1, n);
        }
    }

    /** Needs WRITE_SECURE_SETTINGS, granted with: adb shell pm grant dev.mitv.adbkeeper android.permission.WRITE_SECURE_SETTINGS */
    static boolean setAdbEnabled(int value) {
        try {
            return Settings.Global.putInt(sResolver, Settings.Global.ADB_ENABLED, value);
        } catch (Throwable t) {
            Log.e(TAG, "write failed", t);
            return false;
        }
    }

    static int getAdbEnabled() {
        try {
            return Settings.Global.getInt(sResolver, Settings.Global.ADB_ENABLED, -1);
        } catch (Throwable t) {
            return -1;
        }
    }
}
