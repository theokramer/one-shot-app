#!/usr/bin/env python3
"""Guideline 2.1(a): App Review rejects an app that crashes on launch. Prove it doesn't, before upload.

Installs a Release build fresh (first launch is what the reviewer sees), launches it, waits, and
fails if the process died or left a crash report. Run it on the newest iOS you can get: App Review
uses the current iOS release, which can be newer than your Xcode's simulator runtime. A connected
iPhone on the current iOS is the best target; App Review's crash in a past run happened only there.

  python3 launch_check.py sim    <App.app> <bundle-id> <simulator name or UDID> [--wait 30]
  python3 launch_check.py device <App.app> <bundle-id> <device id from `xcrun devicectl list devices`> [--wait 30]

Build the .app with `-configuration Release` (sim: -sdk iphonesimulator; device: -sdk iphoneos with
development signing). Debug builds load JS from Metro and hide release-only crashes.
Exit 1 on a crash, with the crash report's exception and top frames.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import time

REPORTS = pathlib.Path.home() / "Library/Logs/DiagnosticReports"


def run(*a, check=True):
    return subprocess.run(list(a), capture_output=True, text=True, check=check)


def summary(text):
    """Exception type, reason and the first frames of the crashed thread from an .ips report."""
    lines = text.splitlines()
    try:
        body = json.loads("\n".join(lines[1:]))
    except Exception:  # noqa: BLE001
        return "\n".join(lines[:40])
    exc = body.get("exception", {})
    out = [f"exception: {exc.get('type')} {exc.get('signal', '')}",
           f"reason: {(body.get('asi') or {})} {body.get('lastExceptionBacktrace') and 'has last exception backtrace' or ''}"]
    images = body.get("usedImages", [])
    thread = next((t for t in body.get("threads", []) if t.get("triggered")), None)
    frames = body.get("lastExceptionBacktrace") or (thread or {}).get("frames", [])
    for f in frames[:12]:
        img = images[f.get("imageIndex", 0)].get("name", "?") if images else "?"
        out.append(f"  {img}  {f.get('symbol', hex(f.get('imageOffset', 0)))}")
    return "\n".join(out)


def sim(app, bundle, udid, wait):
    run("xcrun", "simctl", "boot", udid, check=False)
    run("xcrun", "simctl", "bootstatus", udid, "-b")
    run("xcrun", "simctl", "uninstall", udid, bundle, check=False)
    run("xcrun", "simctl", "install", udid, app)
    started = time.time()
    r = run("xcrun", "simctl", "launch", udid, bundle, check=False)
    if r.returncode:
        return f"launch failed: {r.stderr.strip()}"
    time.sleep(wait)
    alive = bundle in run("xcrun", "simctl", "spawn", udid, "launchctl", "list", check=False).stdout
    name = pathlib.Path(app).stem
    crashes = [p for p in REPORTS.glob(f"{name}*.ips") if p.stat().st_mtime >= started]
    if crashes:
        return summary(crashes[0].read_text(errors="replace"))
    return None if alive else "the app is no longer running (no crash report found)"


def device(app, bundle, dev, wait):
    run("xcrun", "devicectl", "device", "uninstall", "app", "--device", dev, bundle, check=False)
    r = run("xcrun", "devicectl", "device", "install", "app", "--device", dev, app, check=False)
    if r.returncode:
        msg = (r.stdout + r.stderr)
        hint = " Unlock the phone and keep it unlocked." if "Locked" in msg or "locked" in msg else ""
        raise SystemExit(f"install failed.{hint}\n" + msg[-800:])
    started = time.time()
    r = run("xcrun", "devicectl", "device", "process", "launch", "--device", dev, "--terminate-existing", bundle, check=False)
    if r.returncode:
        print(f"note: could not launch remotely ({r.stderr.strip()[:200]}). Open the app on the phone now.")
    time.sleep(wait)
    with tempfile.TemporaryDirectory() as d:
        run("xcrun", "devicectl", "device", "copy", "from", "--device", dev, "--domain-type", "systemCrashLogs",
            "--source", "/", "--destination", d, check=False)
        name = pathlib.Path(app).stem
        crashes = [p for p in pathlib.Path(d).rglob(f"{name}*.ips") if p.stat().st_mtime >= started - 5]
        if crashes:
            return summary(sorted(crashes)[-1].read_text(errors="replace"))
    return None


def main(argv):
    if len(argv) < 5 or argv[1] not in {"sim", "device"}:
        print(__doc__, file=sys.stderr)
        return 2
    wait = int(argv[argv.index("--wait") + 1]) if "--wait" in argv else 30
    mode, app, bundle, target = argv[1:5]
    if not pathlib.Path(app, "Info.plist").exists():
        print(f"not an .app bundle: {app}", file=sys.stderr)
        return 2
    crash = (sim if mode == "sim" else device)(app, bundle, target, wait)
    if crash:
        print(f"ERROR launch_check {mode}: the app crashed or quit within {wait}s of a fresh launch (Guideline 2.1(a)):\n{crash}")
        return 1
    print(f"launch_check {mode}: ok (alive {wait}s after a fresh install)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
