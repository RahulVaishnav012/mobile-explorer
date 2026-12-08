package me.fixture.scrolllab;

/** The whole content of ScrollLab, with no Android classes (so it can be tested on a JVM): forty uniquely labelled rows in a fixed order. In-memory only. */
public final class ScrollModel {
    public static final int ROWS = 40;
    public static final int TARGET_ROW = 20;
    public static final String MENU_TITLE = "ScrollLab";
    public static final String MENU_HINT = "Choose a list";
    public static final String SCROLLVIEW_BUTTON = "ScrollView list";
    public static final String LISTVIEW_BUTTON = "ListView list";
    public static final String SCROLLVIEW_TITLE = "ScrollView list";
    public static final String LISTVIEW_TITLE = "ListView list";

    /** Row i (1-based): "Row 001" ... "Row 039", and "Row 040 - end" for the last one. */
    public static String label(int i) {
        if (i < 1 || i > ROWS) throw new IllegalArgumentException("row out of range");
        return i == ROWS ? String.format("Row %03d - end", i) : String.format("Row %03d", i);
    }

    public static String target() { return label(TARGET_ROW); }

    public static String[] all() {
        String[] a = new String[ROWS];
        for (int i = 1; i <= ROWS; i++) a[i - 1] = label(i);
        return a;
    }
}
