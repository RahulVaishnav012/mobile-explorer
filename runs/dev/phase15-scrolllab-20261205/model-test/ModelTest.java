import me.fixture.scrolllab.ScrollModel;
import java.util.HashSet;

/** JVM checks of the ScrollLab content (ground truth for the fixture). */
public class ModelTest {
    static int n = 0, bad = 0;
    static void check(boolean ok, String what) { n++; if (!ok) { bad++; System.out.println("FAIL " + what); } }
    public static void main(String[] a) {
        String[] all = ScrollModel.all();
        check(all.length == 40 && ScrollModel.ROWS == 40, "forty rows");
        check(new HashSet<String>(java.util.Arrays.asList(all)).size() == 40, "every row label is unique");
        check("Row 001".equals(all[0]) && "Row 002".equals(all[1]) && "Row 039".equals(all[38]), "labels are numbered in order");
        check("Row 040 - end".equals(all[39]), "the last row says it is the end");
        check("Row 020".equals(ScrollModel.target()) && ScrollModel.TARGET_ROW == 20, "the known off-screen target is Row 020");
        boolean sorted = true; for (int i = 1; i < 40; i++) if (all[i].compareTo(all[i - 1]) <= 0) sorted = false;
        check(sorted, "labels sort in the same order as the numbers (zero padded)");
        boolean noPrefixClash = true; for (int i = 0; i < 40; i++) for (int j = 0; j < 40; j++) if (i != j && all[j].equals(all[i].substring(0, Math.min(all[i].length(), all[j].length()))) && all[j].length() < all[i].length() && !all[i].endsWith("end")) noPrefixClash = false;
        check(noPrefixClash, "no row label is a prefix of another (exact matching and substring matching agree) except the end row's suffix");
        boolean threw = false; try { ScrollModel.label(0); } catch (IllegalArgumentException e) { threw = true; } check(threw, "row 0 is out of range");
        threw = false; try { ScrollModel.label(41); } catch (IllegalArgumentException e) { threw = true; } check(threw, "row 41 is out of range");
        check(!ScrollModel.SCROLLVIEW_BUTTON.equals(ScrollModel.MENU_TITLE) && !ScrollModel.LISTVIEW_BUTTON.equals(ScrollModel.MENU_HINT), "menu texts are distinct");
        System.out.println((n - bad) + "/" + n + " model checks passed");
        System.exit(bad == 0 ? 0 : 1);
    }
}
