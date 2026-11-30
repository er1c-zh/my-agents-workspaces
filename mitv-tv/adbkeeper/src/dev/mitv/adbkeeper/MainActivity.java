package dev.mitv.adbkeeper;

import android.app.Activity;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.TextView;

/**
 * Launcher entry. Opening it once also takes the package out of the stopped
 * state, without which Android never delivers BOOT_COMPLETED to it.
 */
public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        KeeperService.attach(getContentResolver());
        boolean ok = KeeperService.setAdbEnabled(1);
        TextView tv = new TextView(this);
        tv.setGravity(Gravity.CENTER);
        tv.setTextSize(22);
        tv.setText("ADB Keeper\n\nadb_enabled = " + KeeperService.getAdbEnabled()
                + "  (write " + ok + ")\n\napt-get plant: \u5f00\u673a\u540e\u81ea\u52a8\u628a ADB \u6253\u5f00");
        setContentView(tv);
    }
}
