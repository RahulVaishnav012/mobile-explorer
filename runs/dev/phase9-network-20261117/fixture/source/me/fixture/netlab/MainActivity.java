package me.fixture.netlab;

import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.Proxy;
import java.net.URL;

/**
 * NetLab: a fixture with one button per request, so a network capture test can trigger a KNOWN request from a KNOWN screen action.
 * Synthetic data only. The base URLs are editable (defaults point at the emulator's name for the host's loopback). Every request logs
 * "--> METHOD url" and "<-- status url (Nms)" under the tag NetLab, the same shape an HTTP client interceptor logs. One button
 * deliberately bypasses the system proxy, to give the capture a known proxy-bypass case.
 */
public class MainActivity extends Activity {
    static final String TAG = "NetLab";
    TextView result;
    EditText httpBase, httpsBase, directBase;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int p = 24;
        root.setPadding(p, p, p, p);
        // Proxied requests name a synthetic hostname (the system proxy resolves it and routes it to the local server); loopback URLs are not proxied by Android, so the bypass button uses the device's loopback (an adb reverse maps it to the server) with Proxy.NO_PROXY.
        httpBase = field(root, "http://netlab.test:18081");
        httpsBase = field(root, "https://netlab.test:18443");
        directBase = field(root, "http://127.0.0.1:18081");
        button(root, "GET item", "http", "GET", "/api/items/42?token=synthetic-query-token&page=1", null, false);
        button(root, "POST item", "http", "POST", "/api/items", "{\"name\":\"synthetic-item\",\"password\":\"synthetic-password-1\",\"note\":\"synthetic.user@example.invalid\"}", false);
        button(root, "GET sensitive", "http", "GET", "/api/sensitive", null, false);
        button(root, "GET large", "http", "GET", "/api/large?kb=1024", null, false);
        button(root, "GET large gzip", "http", "GET", "/api/large?kb=4096&gzip=1", null, false);
        button(root, "GET missing", "http", "GET", "/api/missing", null, false);
        button(root, "HTTPS GET item", "https", "GET", "/api/items/43", null, false);
        button(root, "HTTPS POST item", "https", "POST", "/api/items", "{\"name\":\"synthetic-https\",\"api_key\":\"synthetic-key-2\"}", false);
        button(root, "GET ignoring proxy", "direct", "GET", "/api/items/44", null, true);
        result = new TextView(this);
        result.setText("ready");
        root.addView(result);
        ScrollView sv = new ScrollView(this);
        sv.addView(root);
        setContentView(sv);
    }

    EditText field(LinearLayout root, String def) {
        EditText e = new EditText(this);
        e.setText(def);
        e.setSingleLine(true);
        root.addView(e);
        return e;
    }

    void button(LinearLayout root, String label, final String scheme, final String method, final String path, final String body, final boolean noProxy) {
        Button bt = new Button(this);
        bt.setText(label);
        bt.setContentDescription(label);
        bt.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                final String base = (scheme.equals("https") ? httpsBase : (scheme.equals("direct") ? directBase : httpBase)).getText().toString().trim();
                new Thread(new Runnable() {
                    @Override
                    public void run() {
                        final String r = send(method, base + path, body, noProxy);
                        runOnUiThread(new Runnable() {
                            @Override
                            public void run() {
                                result.setText(r);
                            }
                        });
                    }
                }).start();
            }
        });
        root.addView(bt);
    }

    static int counter = 0;

    static String send(String method, String url, String body, boolean noProxy) {
        long t0 = System.currentTimeMillis();
        final String rid = "nl-" + Long.toString(System.nanoTime(), 36) + "-" + (++counter);        // unique synthetic request identifier
        Log.i(TAG, "--> " + method + " " + url + " HTTP/1.1 request_id=" + rid);
        try {
            URL u = new URL(url);
            HttpURLConnection c = (HttpURLConnection) (noProxy ? u.openConnection(Proxy.NO_PROXY) : u.openConnection());
            c.setConnectTimeout(8000);
            c.setReadTimeout(20000);
            c.setRequestMethod(method);
            c.setRequestProperty("Accept-Encoding", "gzip");
            c.setRequestProperty("X-Fixture", "netlab");
            c.setRequestProperty("X-Netlab-Request-Id", rid);
            if (body != null) {
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                OutputStream o = c.getOutputStream();
                o.write(body.getBytes("UTF-8"));
                o.close();
            }
            int code = c.getResponseCode();
            InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
            long n = 0;
            if (in != null) {
                byte[] buf = new byte[16384];
                int k;
                while ((k = in.read(buf)) > 0) n += k;
                in.close();
            }
            long ms = System.currentTimeMillis() - t0;
            Log.i(TAG, "<-- " + code + " " + url + " (" + ms + "ms, " + n + "-byte body)");
            return method + " " + url.replaceAll("\\?.*", "") + " -> " + code + " (" + n + " bytes) id=" + rid;
        } catch (Exception e) {
            Log.i(TAG, "<-- HTTP FAILED: " + e);
            return method + " failed: " + e.getClass().getSimpleName();
        }
    }
}
