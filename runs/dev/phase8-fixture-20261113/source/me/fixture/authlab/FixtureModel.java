package me.fixture.authlab;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Locale;

/**
 * AuthLab fixture model: ALL behaviour of the fixture, with no Android dependency, so it can be tested on a plain JVM.
 * This is a controlled TEST mechanism for exploring authentication-dependent behavior. It is NOT a security implementation:
 * the account lives in the app's own storage, the reset "code" is derived from the e-mail by a documented formula, nothing is sent anywhere.
 */
final class FixtureModel {
    interface Store { String get(String key); void put(String key, String value); void remove(String key); }
    interface Clock { long nowMillis(); }

    enum Screen { HOME, REGISTER, RESET, CONFIG, BOOKINGS, NEW_BOOKING }

    static final int DEFAULT_TIMEOUT_SECONDS = 600;
    static final int[] TIMEOUT_CHOICES = {30, 120, 600};

    // visible message texts: the observable postconditions the validation checks (kept in one place on purpose)
    static final String M_LOGIN_OK = "Login succeeded";
    static final String M_LOGIN_FAIL = "Login failed: invalid email or password";
    static final String M_NO_ACCOUNT = "Login failed: no account exists, register first";
    static final String M_GATE = "Please log in to continue";
    static final String M_LOGGED_OUT = "You have been logged out";
    static final String M_EXPIRED = "Session expired. Please log in again.";
    static final String M_REGISTERED = "Account created (local fixture)";
    static final String M_REG_EXISTS = "Registration refused: an account already exists";
    static final String M_REG_INVALID = "Registration refused: enter an e-mail address and a password of at least 8 characters";
    static final String M_RESET_OK = "Password changed (local fixture)";
    static final String M_RESET_FAIL = "Reset failed: wrong code or unknown e-mail";
    static final String M_BOOKING_PREFIX = "Booking confirmed: ";
    static final String M_BOOKING_EMPTY = "Add an item first";

    private final Store st;
    private final Clock clock;
    private final SecureRandom rnd = new SecureRandom();
    Screen screen = Screen.HOME;
    String message = "";

    FixtureModel(Store store, Clock clock) { this.st = store; this.clock = clock; }

    // ---- state ----
    boolean hasAccount() { return st.get("acct_hash") != null; }
    int timeoutSeconds() { String v = st.get("timeout_s"); return v == null ? DEFAULT_TIMEOUT_SECONDS : Integer.parseInt(v); }
    int bookings() { String v = st.get("bookings"); return v == null ? 0 : Integer.parseInt(v); }
    int draftItems() { String v = st.get("draft"); return v == null ? 0 : Integer.parseInt(v); }

    /** Session check, applied at the start of every event and every render: an expired session is cleared and announced. */
    boolean signedIn() {
        String start = st.get("session_start");
        if (start == null) return false;
        if (clock.nowMillis() - Long.parseLong(start) > timeoutSeconds() * 1000L) {
            st.remove("session_start");
            message = M_EXPIRED;
            screen = Screen.HOME;
            return false;
        }
        return true;
    }

    // ---- events ----
    void go(Screen target) {
        boolean was = st.get("session_start") != null;
        boolean in = signedIn();
        if (was && !in) return;                                   // the session expired on this event: the expiry notice is shown on the home screen
        message = "";
        if ((target == Screen.BOOKINGS || target == Screen.NEW_BOOKING) && !in) { message = M_GATE; screen = Screen.HOME; return; }
        screen = target;
    }

    void login(String email, String password) {
        signedIn();
        if (!hasAccount()) { message = M_NO_ACCOUNT; screen = Screen.HOME; return; }
        boolean ok = norm(email).equals(st.get("acct_email")) && hash(st.get("acct_salt"), password).equals(st.get("acct_hash"));
        if (ok) { st.put("session_start", String.valueOf(clock.nowMillis())); message = M_LOGIN_OK; }
        else { message = M_LOGIN_FAIL; }
        screen = Screen.HOME;
    }

    void logout() { st.remove("session_start"); message = M_LOGGED_OUT; screen = Screen.HOME; }

    void register(String email, String password) {
        if (hasAccount()) { message = M_REG_EXISTS; return; }
        if (email == null || !email.contains("@") || password == null || password.length() < 8) { message = M_REG_INVALID; return; }
        String salt = randomHex(8);
        st.put("acct_email", norm(email)); st.put("acct_salt", salt); st.put("acct_hash", hash(salt, password));
        message = M_REGISTERED;
    }

    /** The documented TEST reset mechanism: no mail or SMS is sent; the code is derived from the e-mail so a test can compute it locally. */
    static String resetCodeFor(String email) { return hash("authlab-reset:", norm(email)).substring(0, 8); }

    void applyReset(String email, String code, String newPassword) {
        boolean ok = hasAccount() && norm(email).equals(st.get("acct_email")) && resetCodeFor(email).equalsIgnoreCase(code == null ? "" : code.trim()) && newPassword != null && newPassword.length() >= 8;
        if (!ok) { message = M_RESET_FAIL; return; }
        String salt = randomHex(8);
        st.put("acct_salt", salt); st.put("acct_hash", hash(salt, newPassword)); st.remove("session_start");
        message = M_RESET_OK; screen = Screen.HOME;
    }

    void addItem() { if (!requireSession()) return; st.put("draft", String.valueOf(draftItems() + 1)); message = "Draft items: " + draftItems(); }
    void cancelDraft() { if (!requireSession()) return; st.put("draft", "0"); message = "Draft cancelled"; screen = Screen.BOOKINGS; }
    void confirmBooking() {
        if (!requireSession()) return;
        if (draftItems() == 0) { message = M_BOOKING_EMPTY; return; }
        st.put("bookings", String.valueOf(bookings() + 1)); st.put("draft", "0");
        message = M_BOOKING_PREFIX + (1000 + bookings()); screen = Screen.BOOKINGS;
    }
    void setTimeout(int seconds) {
        for (int c : TIMEOUT_CHOICES) if (c == seconds) { st.put("timeout_s", String.valueOf(seconds)); message = "Session timeout set to " + seconds + " seconds"; return; }
        message = "Timeout not allowed";
    }
    void forgetAccount() { st.remove("acct_email"); st.remove("acct_salt"); st.remove("acct_hash"); st.remove("session_start"); message = "Test account forgotten"; screen = Screen.CONFIG; }
    void startOver() { st.put("bookings", "0"); st.put("draft", "0"); message = "Bookings start over: 0 placed"; screen = Screen.CONFIG; }

    private boolean requireSession() {
        if (signedIn()) return true;
        if (!M_EXPIRED.equals(message)) message = M_GATE;
        screen = Screen.HOME;
        return false;
    }

    // ---- helpers ----
    static String norm(String s) { return s == null ? "" : s.trim().toLowerCase(Locale.ROOT); }
    static String hash(String salt, String value) {
        try {
            byte[] d = MessageDigest.getInstance("SHA-256").digest((salt + value).getBytes(StandardCharsets.UTF_8));
            StringBuilder b = new StringBuilder();
            for (byte x : d) b.append(String.format("%02x", x));
            return b.toString();
        } catch (Exception e) { throw new IllegalStateException(e); }
    }
    private String randomHex(int bytes) { byte[] b = new byte[bytes]; rnd.nextBytes(b); StringBuilder s = new StringBuilder(); for (byte x : b) s.append(String.format("%02x", x)); return s.toString(); }
}
