package me.fixture.statelab;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Dialog;
import android.os.Bundle;
import android.os.Handler;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** State-discovery fixture: a standard dialog, a bottom sheet, two changing counters and a stable scrollable list. No I/O of any kind. */
public class MainActivity extends Activity {
    private int ticks = 0, seconds = 0;
    private TextView ticksView, secondsView;
    private final Handler handler = new Handler();
    private final Runnable clock = new Runnable() {
        @Override public void run() {
            seconds++;
            secondsView.setText("Seconds: " + seconds);
            handler.postDelayed(this, 1000);
        }
    };

    private TextView text(int id, String s, int sp) {
        TextView t = new TextView(this);
        t.setId(id);
        t.setText(s);
        t.setTextSize(sp);
        t.setPadding(24, 12, 24, 12);
        return t;
    }

    private Button button(int id, String s, View.OnClickListener l) {
        Button b = new Button(this);
        b.setId(id);
        b.setText(s);
        b.setAllCaps(false);
        b.setOnClickListener(l);
        return b;
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.addView(text(R.id.title, "ME State Fixture", 22));
        ticksView = text(R.id.counter_ticks, "Ticks: 0", 18);
        secondsView = text(R.id.counter_seconds, "Seconds: 0", 18);
        root.addView(ticksView);
        root.addView(secondsView);
        root.addView(button(R.id.btn_tick, "Tick", new View.OnClickListener() {
            @Override public void onClick(View v) { ticks++; ticksView.setText("Ticks: " + ticks); }
        }));
        root.addView(button(R.id.btn_dialog, "Show dialog", new View.OnClickListener() {
            @Override public void onClick(View v) {
                new AlertDialog.Builder(MainActivity.this).setTitle("Fixture dialog").setMessage("A standard dialog.")
                        .setPositiveButton("OK", null).setNegativeButton("Cancel", null).show();
            }
        }));
        root.addView(button(R.id.btn_sheet, "Show bottom sheet", new View.OnClickListener() {
            @Override public void onClick(View v) { showSheet(); }
        }));
        ScrollView scroll = new ScrollView(this);
        scroll.setId(R.id.list);
        LinearLayout items = new LinearLayout(this);
        items.setOrientation(LinearLayout.VERTICAL);
        for (int i = 1; i <= 30; i++) {
            items.addView(text(0, String.format("Item %02d", i), 18));
        }
        scroll.addView(items);
        root.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
    }

    /** A bottom sheet: a window anchored at the bottom edge, full width. Framework only (no Material library). */
    private void showSheet() {
        final Dialog d = new Dialog(this, android.R.style.Theme_DeviceDefault_Light_Dialog_NoActionBar);
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.addView(text(R.id.sheet_title, "Fixture bottom sheet", 18));
        box.addView(button(R.id.sheet_close, "Close sheet", new View.OnClickListener() {
            @Override public void onClick(View v) { d.dismiss(); }
        }));
        d.requestWindowFeature(Window.FEATURE_NO_TITLE);
        d.setContentView(box);
        Window w = d.getWindow();
        w.setGravity(Gravity.BOTTOM);
        w.setLayout(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        d.show();
    }

    @Override protected void onResume() { super.onResume(); handler.postDelayed(clock, 1000); }
    @Override protected void onPause() { super.onPause(); handler.removeCallbacks(clock); }
}
