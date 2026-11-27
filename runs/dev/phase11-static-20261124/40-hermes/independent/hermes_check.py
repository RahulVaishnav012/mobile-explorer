# Independent Hermes facts from an APK (stdlib only, read-only; does not import ME code). Prints no string content.
import zipfile, struct, hashlib, re, sys, json
z = zipfile.ZipFile(sys.argv[1]); out = {"apk_sha256": hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()}
names = z.namelist()
out["hermes_libs"] = sorted(n for n in names if re.search(r"libhermes", n)); out["bundles"] = []
MAG = bytes.fromhex("c61fbc03c103191f")
for n in names:
    if n.startswith("assets/") and not n.endswith("/") and z.getinfo(n).file_size >= 8:
        with z.open(n) as f:
            if f.read(8) == MAG:
                b = z.read(n); ver = struct.unpack_from("<I", b, 8)[0]
                fl, gci, fc, skc, ic, sc, osc, sss = struct.unpack_from("<8I", b, 32)
                runs = re.findall(rb"[\x20-\x7e]{6,}", b)
                urls = sorted(set(re.findall(rb"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+", b)))
                hosts = sorted(set(re.sub(rb"^https?://([^/:?#]+).*", rb"\1", u).decode() for u in urls))
                out["bundles"].append({"entry": n, "size": len(b), "sha256": hashlib.sha256(b).hexdigest(), "version": ver, "fileLength": fl, "fileLength_equals_size": fl == len(b),
                    "functionCount": fc, "identifierCount": ic, "stringCount": sc, "overflowStringCount": osc, "stringStorageSize": sss,
                    "printable_runs_ge6": len(runs), "ascii_url_count": len(urls), "ascii_url_hosts": hosts})
print(json.dumps(out))
