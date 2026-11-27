# FEASIBILITY PROBE (read-only, not part of ME): can the Hermes string table of the existing real bundle be located and sliced using only header fields?
import struct, sys, re
b = open(sys.argv[1], "rb").read()
ver = struct.unpack_from("<I", b, 8)[0]
fl, gci, fc, skc, ic, sc, osc, sss = struct.unpack_from("<8I", b, 32)
print("version", ver, "functions", fc, "stringKindCount", skc, "identifiers", ic, "strings", sc, "overflow", osc, "storage", sss)
def al(x, n): return (x + n - 1) // n * n
for hdr in (128,):
    for A in (4, 32):
        pos = al(hdr, A) ; pos += fc * 16; pos = al(pos, A)
        kinds = pos; pos += skc * 4; pos = al(pos, A)
        ids = pos; pos += ic * 4; pos = al(pos, A)
        small = pos; pos += sc * 4; pos = al(pos, A)
        over = pos; pos += osc * 8; pos = al(pos, A)
        storage = pos; end = storage + sss
        ok = end <= len(b)
        n_ok = n_over = bad = printable = total_chars = 0
        for i in range(sc):
            w = struct.unpack_from("<I", b, small + 4 * i)[0]
            utf16, off, ln = w & 1, (w >> 1) & 0x7FFFFF, (w >> 24) & 0xFF
            if ln == 0xFF:                                  # overflow marker: offset indexes the overflow table
                if off >= osc: bad += 1; continue
                oo, ol = struct.unpack_from("<II", b, over + 8 * off); off, ln = oo, ol; n_over += 1
            nb = ln * (2 if utf16 else 1)
            if off + nb > sss: bad += 1; continue
            raw = b[storage + off: storage + off + nb]
            s = raw.decode("utf-16-le", "replace") if utf16 else raw.decode("latin-1")
            n_ok += 1; total_chars += len(s); printable += sum(1 for ch in s if ch.isprintable())
        print(f"align {A}: storage_end_in_file={ok} (end={end}, file={len(b)}) sliced={n_ok}/{sc} overflow_used={n_over} out_of_range={bad} printable_ratio={printable/max(total_chars,1):.3f}")
