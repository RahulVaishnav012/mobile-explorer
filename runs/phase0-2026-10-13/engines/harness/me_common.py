"""Phase 0 evaluation harness helpers (temporary evidence tooling, NOT the ME skill).
Nothing here hardcodes a serial/AVD/API level: the device and app identity are discovered at runtime."""
import json, subprocess, time, os, re, base64
HOST = os.environ.get("ME_SSH_ALIAS", "mobile-explorer-host")
SDK = os.environ.get("ME_ANDROID_SDK_ROOT", "/home/kali/Android/Sdk")
APK = os.environ.get("ME_TARGET_APK", "/home/kali/Downloads/InjuredAndroid.apk")
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def ssh(cmd, timeout=60):
    t = time.time()
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, cmd], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.replace("\r", ""), p.stderr, time.time() - t

def discover():
    rc, out, err, _ = ssh(f"{SDK}/platform-tools/adb devices -l </dev/null")
    devs = [l.split()[0] for l in out.splitlines()[1:] if re.search(r"\sdevice(\s|$)", l)]
    if len(devs) != 1:
        raise SystemExit(f"device selection requires exactly one ready device or ME_DEVICE_SERIAL; found {devs}")
    serial = os.environ.get("ME_DEVICE_SERIAL", devs[0])
    adb = f"{SDK}/platform-tools/adb -s {serial}"
    props = {}
    for k in ["ro.build.version.release", "ro.build.version.sdk", "ro.product.cpu.abi", "ro.product.model"]:
        props[k] = ssh(f"{adb} shell getprop {k} </dev/null")[1].strip()
    bt = ssh(f"ls -d {SDK}/build-tools/* | sort -V | tail -1")[1].strip()
    badging = ssh(f"{bt}/aapt dump badging '{APK}'")[1]
    pkg = re.search(r"package: name='([^']+)'", badging).group(1)
    act = re.search(r"launchable-activity: name='([^']+)'", badging).group(1)
    return dict(serial=serial, adb=adb, props=props, package=pkg, activity=act)

def adbsh(dev, cmd, timeout=60):
    return ssh(f"{dev['adb']} {cmd} </dev/null", timeout)

def save(name, data, binary=False):
    p = os.path.join(OUT, name); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb" if binary else "w").write(data)
    return p

class Timer:
    def __init__(self): self.rows = []
    def run(self, label, fn):
        t = time.time(); ok = True; err = None; val = None
        try: val = fn()
        except Exception as e: ok = False; err = f"{type(e).__name__}: {e}"[:300]
        self.rows.append(dict(step=label, ok=ok, seconds=round(time.time() - t, 3), error=err))
        print(f"{'OK ' if ok else 'FAIL'} {label} {round(time.time()-t,2)}s {err or ''}", flush=True)
        return val
