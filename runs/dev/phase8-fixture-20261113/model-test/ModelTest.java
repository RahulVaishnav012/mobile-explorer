package me.fixture.authlab;

import java.util.HashMap;
import java.util.Map;

/** JVM test of FixtureModel: every state transition the validation relies on, with a fake clock. Synthetic values only. */
public class ModelTest {
    static int checks = 0;
    static void ok(boolean c, String what) { checks++; if (!c) { System.out.println("FAIL " + what); System.exit(1); } }
    static final Map<String, String> mem = new HashMap<>();
    static long now = 1_000_000L;
    static FixtureModel fresh() {
        mem.clear(); now = 1_000_000L;
        return new FixtureModel(new FixtureModel.Store() {
            public String get(String k) { return mem.get(k); }
            public void put(String k, String v) { mem.put(k, v); }
            public void remove(String k) { mem.remove(k); }
        }, () -> now);
    }
    public static void main(String[] a) {
        final String EM = "tester.one@example.invalid", PW = "Synthetic-Pass-1", PW2 = "Synthetic-Pass-2";
        FixtureModel m = fresh();
        // gate while signed out
        m.go(FixtureModel.Screen.BOOKINGS);
        ok(m.screen == FixtureModel.Screen.HOME && m.message.equals(FixtureModel.M_GATE), "gated navigation without a session shows the gate message on the login screen");
        // login before any account exists
        m.login(EM, PW); ok(m.message.equals(FixtureModel.M_NO_ACCOUNT) && !m.signedIn(), "login without an account fails");
        // registration validation and success
        m.register("not-an-email", "short"); ok(m.message.equals(FixtureModel.M_REG_INVALID) && !m.hasAccount(), "invalid registration refused");
        m.register(EM, PW); ok(m.message.equals(FixtureModel.M_REGISTERED) && m.hasAccount() && !m.signedIn(), "registration creates the account and does not sign in");
        m.register(EM, PW); ok(m.message.equals(FixtureModel.M_REG_EXISTS), "a second registration is refused");
        ok(!mem.values().contains(PW) && !mem.get("acct_hash").contains(PW), "the password is stored only as a salted hash");
        // login failure and success
        m.login(EM, "wrong-password-1"); ok(m.message.equals(FixtureModel.M_LOGIN_FAIL) && !m.signedIn(), "wrong password fails");
        m.login("other@example.invalid", PW); ok(m.message.equals(FixtureModel.M_LOGIN_FAIL) && !m.signedIn(), "unknown e-mail fails");
        m.login(EM.toUpperCase(), PW); ok(m.message.equals(FixtureModel.M_LOGIN_OK) && m.signedIn(), "login succeeds (e-mail is case-insensitive)");
        // authenticated access
        m.go(FixtureModel.Screen.BOOKINGS); ok(m.screen == FixtureModel.Screen.BOOKINGS && m.message.isEmpty(), "authenticated session reaches the gated screen");
        // workflow: bookings
        m.go(FixtureModel.Screen.NEW_BOOKING); m.confirmBooking(); ok(m.message.equals(FixtureModel.M_BOOKING_EMPTY) && m.bookings() == 0, "confirm with an empty draft is refused");
        m.addItem(); m.addItem(); ok(m.draftItems() == 2 && m.message.equals("Draft items: 2"), "items are added to the draft");
        m.confirmBooking(); ok(m.message.equals("Booking confirmed: 1001") && m.bookings() == 1 && m.draftItems() == 0 && m.screen == FixtureModel.Screen.BOOKINGS, "confirming books and clears the draft");
        // logout and verified loss of access
        m.logout(); ok(m.message.equals(FixtureModel.M_LOGGED_OUT) && !m.signedIn(), "logout ends the session");
        m.go(FixtureModel.Screen.BOOKINGS); ok(m.message.equals(FixtureModel.M_GATE) && m.screen == FixtureModel.Screen.HOME, "after logout the gated screen is gated again");
        // expiry (configurable)
        m.setTimeout(30); ok(m.timeoutSeconds() == 30, "timeout configured"); m.setTimeout(45); ok(m.timeoutSeconds() == 30 && m.message.equals("Timeout not allowed"), "only the listed timeouts are accepted");
        m.login(EM, PW); ok(m.signedIn(), "signed in before expiry");
        now += 29_000; ok(m.signedIn(), "still valid after 29 s");
        now += 2_000; m.go(FixtureModel.Screen.BOOKINGS);
        ok(m.message.equals(FixtureModel.M_EXPIRED) && m.screen == FixtureModel.Screen.HOME && !m.signedIn(), "the session expires after the configured time and says so");
        m.go(FixtureModel.Screen.BOOKINGS); ok(m.message.equals(FixtureModel.M_GATE), "after expiry access is gated");
        m.login(EM, PW); now += 40_000; m.addItem(); ok(m.message.equals(FixtureModel.M_EXPIRED) && m.screen == FixtureModel.Screen.HOME, "an action after expiry reports the expiry");
        m.setTimeout(600);
        // password reset (documented test mechanism)
        String code = FixtureModel.resetCodeFor(EM);
        ok(code.length() == 8 && code.equals(FixtureModel.resetCodeFor(EM.toUpperCase())), "the reset code is derived from the e-mail by a documented formula");
        m.applyReset(EM, "00000000", PW2); ok(m.message.equals(FixtureModel.M_RESET_FAIL), "a wrong code is refused");
        m.applyReset("other@example.invalid", code, PW2); ok(m.message.equals(FixtureModel.M_RESET_FAIL), "an unknown e-mail is refused");
        m.login(EM, PW); ok(m.signedIn(), "old password still works before the reset");
        m.applyReset(EM, code, "short"); ok(m.message.equals(FixtureModel.M_RESET_FAIL), "a short new password is refused");
        m.applyReset(EM, code, PW2); ok(m.message.equals(FixtureModel.M_RESET_OK) && !m.signedIn(), "a correct reset changes the password and ends the session");
        m.login(EM, PW); ok(m.message.equals(FixtureModel.M_LOGIN_FAIL), "the old password no longer works");
        m.login(EM, PW2); ok(m.message.equals(FixtureModel.M_LOGIN_OK), "the new password works");
        // start-over helpers
        m.startOver(); ok(m.bookings() == 0 && m.draftItems() == 0, "start over zeroes the bookings");
        m.forgetAccount(); ok(!m.hasAccount() && !m.signedIn(), "forgetting the account removes it and the session");
        System.out.println("RESETCODE tester.one@example.invalid " + FixtureModel.resetCodeFor("tester.one@example.invalid"));
        System.out.println("MODEL TEST OK: " + checks + " checks");
    }
}
