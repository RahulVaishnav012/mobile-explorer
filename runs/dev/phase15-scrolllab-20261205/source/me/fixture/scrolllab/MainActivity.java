package me.fixture.scrolllab;

import android.app.Activity;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ScrollView;
import android.widget.TextView;

/** Thin Android layer over ScrollModel: a menu and two list screens built from ordinary framework views (ScrollView, ListView). No permissions, no network, no storage. */
public class MainActivity extends Activity {
    private enum Screen { MENU, SCROLLVIEW, LISTVIEW }
    private Screen screen = Screen.MENU;
    private LinearLayout root;
    private int rowPx;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        rowPx = (int) (160 * getResources().getDisplayMetrics().density);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int p = (int) (16 * getResources().getDisplayMetrics().density);
        root.setPadding(p, p, p, p);
        setContentView(root, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        render();
    }

    @Override public void onBackPressed() {
        if (screen != Screen.MENU) { screen = Screen.MENU; render(); } else super.onBackPressed();
    }

    private TextView text(String t, int size) { TextView v = new TextView(this); v.setText(t); v.setTextSize(size); return v; }

    private TextView row(String t) {
        TextView v = new TextView(this); v.setText(t); v.setTextSize(22); v.setGravity(Gravity.CENTER);
        v.setLayoutParams(new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, rowPx));
        return v;
    }

    private void render() {
        root.removeAllViews();
        if (screen == Screen.MENU) {
            root.addView(text(ScrollModel.MENU_TITLE, 26));
            root.addView(text(ScrollModel.MENU_HINT, 18));
            Button a = new Button(this); a.setText(ScrollModel.SCROLLVIEW_BUTTON); a.setAllCaps(false);
            a.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { screen = Screen.SCROLLVIEW; render(); } });
            Button c = new Button(this); c.setText(ScrollModel.LISTVIEW_BUTTON); c.setAllCaps(false);
            c.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { screen = Screen.LISTVIEW; render(); } });
            root.addView(a); root.addView(c);
        } else if (screen == Screen.SCROLLVIEW) {
            root.addView(text(ScrollModel.SCROLLVIEW_TITLE, 22));
            ScrollView sv = new ScrollView(this); sv.setContentDescription("scrollview-list");
            LinearLayout col = new LinearLayout(this); col.setOrientation(LinearLayout.VERTICAL);
            for (String s : ScrollModel.all()) col.addView(row(s));
            sv.addView(col, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        } else {
            root.addView(text(ScrollModel.LISTVIEW_TITLE, 22));
            ListView lv = new ListView(this); lv.setContentDescription("listview-list");
            lv.setAdapter(new ArrayAdapter<String>(this, android.R.layout.simple_list_item_1, ScrollModel.all()) {
                @Override public View getView(int pos, View cv, ViewGroup parent) {
                    TextView v = (TextView) super.getView(pos, cv, parent);
                    v.setGravity(Gravity.CENTER); v.setTextSize(22); v.setMinHeight(rowPx); v.setHeight(rowPx);
                    return v;
                }
            });
            root.addView(lv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        }
    }
}
