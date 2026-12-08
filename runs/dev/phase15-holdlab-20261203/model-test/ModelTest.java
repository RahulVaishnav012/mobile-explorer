import me.fixture.holdlab.HoldModel;

/** JVM checks of the HoldLab behaviour (ground truth for the fixture). Run: see ../build.sh. */
public class ModelTest {
    static int n = 0, bad = 0;
    static void check(boolean ok, String what) { n++; if (!ok) { bad++; System.out.println("FAIL " + what); } }
    public static void main(String[] a) {
        HoldModel m = new HoldModel();
        check(HoldModel.IDLE.equals(m.status) && !m.panelOpen, "starts idle with no panel");
        m.tapHold(); check(HoldModel.TAP.equals(m.status) && !m.panelOpen, "a tap shows the tap text and no panel");
        check(!m.choose("A") && HoldModel.TAP.equals(m.status), "an option cannot be chosen while the panel is closed");
        check(!m.dismiss() && HoldModel.TAP.equals(m.status), "dismiss with no panel does nothing");
        m.longPressHold(); check(HoldModel.LONG.equals(m.status) && m.panelOpen, "a long press shows the long-press text and opens the panel");
        check(!m.status.startsWith("Chosen"), "opening the panel chooses nothing");
        check(!m.choose("C") && m.panelOpen && HoldModel.LONG.equals(m.status), "an unknown option is refused");
        check(m.dismiss() && HoldModel.DISMISSED.equals(m.status) && !m.panelOpen, "dismissal closes the panel without choosing");
        check(!m.status.startsWith("Chosen"), "dismissal chooses nothing");
        m.longPressHold(); check(m.choose("A") && "Chosen: A".equals(m.status) && !m.panelOpen, "choosing A shows it and closes the panel");
        m.longPressHold(); check(m.choose("B") && "Chosen: B".equals(m.status) && !m.panelOpen, "choosing B shows it and closes the panel");
        HoldModel fresh = new HoldModel(); check(HoldModel.IDLE.equals(fresh.status) && !fresh.panelOpen, "a new instance (a relaunch) is idle again: nothing is stored");
        System.out.println((n - bad) + "/" + n + " model checks passed");
        System.exit(bad == 0 ? 0 : 1);
    }
}
