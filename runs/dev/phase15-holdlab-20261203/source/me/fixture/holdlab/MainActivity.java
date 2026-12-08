package me.fixture.holdlab;

import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/** Thin Android layer over HoldModel. No permissions, no network, no storage. The "panel" is an ordinary in-view layout (not a platform popup) so its two options are plain controls. */
public class MainActivity extends Activity {
    private final HoldModel model = new HoldModel();
    private LinearLayout root;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int p = (int) (20 * getResources().getDisplayMetrics().density);
        root.setPadding(p, p, p, p);
        setContentView(root, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        render();
    }

    @Override public void onBackPressed() {
        if (model.dismiss()) render(); else super.onBackPressed();
    }

    private void render() {
        root.removeAllViews();
        TextView t = new TextView(this); t.setText("HoldLab"); t.setTextSize(26); root.addView(t);
        TextView s = new TextView(this); s.setText(model.status); s.setContentDescription("status"); s.setTextSize(18); root.addView(s);
        Button hold = new Button(this); hold.setText("Hold me"); hold.setAllCaps(false);
        hold.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { model.tapHold(); render(); } });
        hold.setOnLongClickListener(new View.OnLongClickListener() { public boolean onLongClick(View v) { model.longPressHold(); render(); return true; } });
        root.addView(hold);
        if (model.panelOpen) {
            Button a = new Button(this); a.setText("Option A"); a.setAllCaps(false);
            a.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { model.choose("A"); render(); } });
            Button c = new Button(this); c.setText("Option B"); c.setAllCaps(false);
            c.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { model.choose("B"); render(); } });
            root.addView(a); root.addView(c);
        }
        Button plain = new Button(this); plain.setText("Plain"); plain.setAllCaps(false);       // no click and no long-click handler
        root.addView(plain);
    }
}
