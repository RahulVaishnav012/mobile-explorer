package me.fixture.authlab;

import android.app.Activity;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.HashMap;
import java.util.Map;

/** Thin Android layer over FixtureModel: renders the model's screen with plain framework views and forwards taps. No network, no permissions. */
public class MainActivity extends Activity {
    private FixtureModel model;
    private LinearLayout root;
    private final Map<String, EditText> fields = new HashMap<>();

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        final SharedPreferences sp = getSharedPreferences("authlab", MODE_PRIVATE);
        model = new FixtureModel(new FixtureModel.Store() {
            public String get(String k) { return sp.getString(k, null); }
            public void put(String k, String v) { sp.edit().putString(k, v).commit(); }
            public void remove(String k) { sp.edit().remove(k).commit(); }
        }, new FixtureModel.Clock() { public long nowMillis() { return System.currentTimeMillis(); } });
        ScrollView sv = new ScrollView(this);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int p = (int) (20 * getResources().getDisplayMetrics().density);
        root.setPadding(p, p, p, p);
        sv.addView(root, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        setContentView(sv);
        render();
    }

    @Override protected void onResume() { super.onResume(); model.signedIn(); render(); }

    private void render() {
        boolean in = model.signedIn();
        root.removeAllViews();
        fields.clear();
        switch (model.screen) {
            case HOME:
                title("AuthLab");
                status(in ? "Signed in" : "Signed out");
                if (in) text("Welcome back");
                message();
                if (!in) {
                    field("Email", "input-email", false);
                    field("Password", "input-password", true);
                    button("Login", new Runnable() { public void run() { model.login(val("input-email"), val("input-password")); render(); } });
                    button("Sign up", go(FixtureModel.Screen.REGISTER));
                    button("Forgot password", go(FixtureModel.Screen.RESET));
                }
                button("My bookings", go(FixtureModel.Screen.BOOKINGS));
                if (in) button("Logout", new Runnable() { public void run() { model.logout(); render(); } });
                button("Settings", go(FixtureModel.Screen.CONFIG));
                break;
            case REGISTER:
                title("AuthLab registration");
                status("Registration");
                text("Local test fixture. Nothing is sent anywhere.");
                message();
                field("Email", "input-reg-email", false);
                field("Password", "input-reg-password", true);
                button("Register", new Runnable() { public void run() { model.register(val("input-reg-email"), val("input-reg-password")); render(); } });
                button("Back", go(FixtureModel.Screen.HOME));
                break;
            case RESET:
                title("AuthLab password reset");
                status("Password reset");
                text("Test mechanism: no e-mail or SMS is sent. The reset code is the first 8 hex characters of SHA-256 of 'authlab-reset:' followed by the e-mail in lower case.");
                message();
                field("Email", "input-reset-email", false);
                field("Reset code", "input-reset-code", false);
                field("New password", "input-reset-password", true);
                button("Apply reset", new Runnable() { public void run() { model.applyReset(val("input-reset-email"), val("input-reset-code"), val("input-reset-password")); render(); } });
                button("Back", go(FixtureModel.Screen.HOME));
                break;
            case CONFIG:
                title("AuthLab settings");
                status("Session timeout: " + model.timeoutSeconds() + " seconds");
                message();
                for (final int s : FixtureModel.TIMEOUT_CHOICES)
                    button("Timeout " + s + " seconds", new Runnable() { public void run() { model.setTimeout(s); model.screen = FixtureModel.Screen.CONFIG; render(); } });
                button("Start over", new Runnable() { public void run() { model.startOver(); render(); } });
                button("Forget test account", new Runnable() { public void run() { model.forgetAccount(); render(); } });
                button("Back", go(FixtureModel.Screen.HOME));
                break;
            case BOOKINGS:
                title("AuthLab my bookings");
                status("Bookings placed: " + model.bookings());
                message();
                for (int i = 1; i <= model.bookings(); i++) text("Booking " + (1000 + i) + ": confirmed");
                button("New booking", go(FixtureModel.Screen.NEW_BOOKING));
                button("Logout", new Runnable() { public void run() { model.logout(); render(); } });
                button("Back", go(FixtureModel.Screen.HOME));
                break;
            case NEW_BOOKING:
                title("AuthLab new booking");
                status("Draft items: " + model.draftItems());
                message();
                button("Add item: Seat", new Runnable() { public void run() { model.addItem(); render(); } });
                button("Confirm booking", new Runnable() { public void run() { model.confirmBooking(); render(); } });
                button("Cancel", new Runnable() { public void run() { model.cancelDraft(); render(); } });
                break;
        }
    }

    private Runnable go(final FixtureModel.Screen s) { return new Runnable() { public void run() { model.go(s); render(); } }; }
    private String val(String desc) { EditText e = fields.get(desc); return e == null ? "" : e.getText().toString(); }

    private void title(String t) { TextView v = new TextView(this); v.setText(t); v.setTextSize(22); root.addView(v); }
    private void status(String t) { TextView v = new TextView(this); v.setText(t); v.setTextSize(16); root.addView(v); }
    private void text(String t) { TextView v = new TextView(this); v.setText(t); root.addView(v); }
    private void message() { TextView v = new TextView(this); v.setContentDescription("message"); v.setText(model.message); v.setTextSize(16); root.addView(v); }
    private void field(String hint, String desc, boolean password) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setContentDescription(desc);
        e.setSingleLine(true);
        e.setInputType(password ? (InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD) : (InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS));
        fields.put(desc, e);
        root.addView(e);
    }
    private void button(String label, final Runnable r) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { r.run(); } });
        root.addView(b);
    }
}
