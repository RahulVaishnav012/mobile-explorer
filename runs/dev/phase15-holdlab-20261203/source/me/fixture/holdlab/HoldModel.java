package me.fixture.holdlab;

/** The whole behaviour of HoldLab, with no Android classes (so it can be tested on a JVM). In-memory only: a new instance is the idle state. */
public final class HoldModel {
    public static final String IDLE = "Status: idle";
    public static final String TAP = "Tap detected: not a long press";
    public static final String LONG = "Long press detected";
    public static final String DISMISSED = "Menu dismissed";
    public String status = IDLE;
    public boolean panelOpen = false;

    /** A short tap on "Hold me": never opens the panel. */
    public void tapHold() { status = TAP; panelOpen = false; }

    /** A long-press on "Hold me" (the platform long-press timeout applies): opens the two-option panel, chooses nothing. */
    public void longPressHold() { status = LONG; panelOpen = true; }

    /** A tap on "Option A" or "Option B": only possible while the panel is open. */
    public boolean choose(String option) {
        if (!panelOpen || !("A".equals(option) || "B".equals(option))) return false;
        status = "Chosen: " + option; panelOpen = false; return true;
    }

    /** Back (or any dismissal) while the panel is open closes it without choosing; returns false when there is nothing to dismiss. */
    public boolean dismiss() {
        if (!panelOpen) return false;
        panelOpen = false; status = DISMISSED; return true;
    }

    // "Plain" has no handler at all: there is deliberately no method for it.
}
