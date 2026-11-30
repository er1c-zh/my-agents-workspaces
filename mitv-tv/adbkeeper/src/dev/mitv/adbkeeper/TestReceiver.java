package dev.mitv.adbkeeper;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.util.Log;

/** Dry-run hook: verifies the permission grant without touching the running adbd. */
public class TestReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        KeeperService.attach(context.getContentResolver());
        boolean ok = KeeperService.setAdbEnabled(1);
        Log.i(KeeperService.TAG, "TEST write ok=" + ok + " adb_enabled=" + KeeperService.getAdbEnabled());
    }
}
