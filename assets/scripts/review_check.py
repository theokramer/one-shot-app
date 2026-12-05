#!/usr/bin/env python3
"""Catches App Review rejections that a build or a preview video makes before Apple sees them.

  python3 review_check.py binary  <path.xcarchive | path.app | Info.plist> [--allow audio ...]
  python3 review_check.py preview <file.mp4> [<file.mp4> ...]
  python3 review_check.py app-json <app.json>

binary  (Guideline 2.1(a)): an app with the Meta SDK must ship FacebookClientToken in Info.plist.
        (Guideline 2.5.4): every UIBackgroundModes entry must be passed with --allow, and you
        only pass one when the app really runs that feature in the background (music player,
        navigation, VoIP...) and the review notes show it. Expo config plugins add these
        silently: expo-audio adds "audio" unless enableBackgroundPlayback is false.
preview (Guideline 2.3.4): app previews must be full-screen screen captures. Captions as text
        overlays are fine; a device frame, a rounded "phone" box on a coloured background or a
        branded end card are rejected. Detected as a border that stays still while the
        middle of the picture moves. Also checks resolution, length and frame rate.
app-json: Expo config plugins that turn on background modes by default.
Exit 1 on any error.
"""
import json
import pathlib
import plistlib
import subprocess
import sys

# Apple's accepted portrait preview resolutions (and their landscape twins).
SIZES = {(886, 1920), (1080, 1920), (1200, 1600), (900, 1200), (750, 1334), (1080, 1920)}
SIZES |= {(h, w) for w, h in SIZES}


def info_plist(target):
    p = pathlib.Path(target)
    if p.suffix == ".xcarchive":
        apps = sorted((p / "Products/Applications").glob("*.app"))
        if len(apps) != 1:
            raise SystemExit(f"expected one .app in {p}")
        p = apps[0]
    if p.suffix == ".app":
        p = p / "Info.plist"
    return plistlib.loads(p.read_bytes())


def check_binary(target, allow):
    info = info_plist(target)
    out = []
    # Guideline 2.1(a), real rejection: the Meta SDK aborts the app ("raiseExceptionIfMissingClientToken")
    # the first time it fetches its server config, e.g. when the app becomes active after a system alert.
    # Setting the token only at runtime (from a server, after a network call) loses that race on review devices.
    if info.get("FacebookAppID") and not str(info.get("FacebookClientToken") or "").strip():
        out.append("Info.plist has FacebookAppID but no FacebookClientToken (Guideline 2.1(a): the Meta SDK "
                   "crashes the app on launch). Put clientToken in the react-native-fbsdk-next plugin config "
                   "(or app.config.js), prebuild, and rebuild. Never set it only at runtime.")
    modes = info.get("UIBackgroundModes") or []
    bad = [m for m in modes if m not in allow]
    return out + [f"UIBackgroundModes contains '{m}' (Guideline 2.5.4). Remove it (for expo-audio set "
            f"enableBackgroundPlayback/enableBackgroundRecording to false and fix ios/*/Info.plist), "
            f"or pass --allow {m} only if the app has a real background feature that the review notes "
            f"and a device recording demonstrate." for m in bad]


def check_app_json(path):
    cfg = json.loads(pathlib.Path(path).read_text())
    plugins = (cfg.get("expo") or cfg).get("plugins") or []
    out = []
    for p in plugins:
        name, opts = (p, {}) if isinstance(p, str) else (p[0], p[1] if len(p) > 1 else {})
        if name == "expo-audio" and opts.get("enableBackgroundPlayback", True):
            out.append("expo-audio: enableBackgroundPlayback defaults to true and adds UIBackgroundModes "
                       "'audio' (Guideline 2.5.4). Set it to false unless audio really plays in the background.")
        if name == "expo-video" and opts.get("supportsBackgroundPlayback"):
            out.append("expo-video: supportsBackgroundPlayback adds UIBackgroundModes 'audio' (Guideline 2.5.4).")
        if name == "react-native-fbsdk-next" and not opts.get("clientToken"):
            cfg_js = [q for q in pathlib.Path(path).parent.glob("app.config.*") if "clientToken" in q.read_text()]
            if not cfg_js:
                out.append("react-native-fbsdk-next: no clientToken in the plugin config, so Info.plist has no "
                           "FacebookClientToken and the Meta SDK crashes the app on launch (Guideline 2.1(a)).")
        if name == "expo-location" and opts.get("isIosBackgroundLocationEnabled"):
            out.append("expo-location: background location is on; it needs a real background feature (2.5.4).")
    return out


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    s = j["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(num) / float(den), float(j["format"]["duration"])


def frames(path, duration, n=16, w=96):
    """n grayscale frames (w x h) spread over the video, as lists of rows."""
    h = None
    out = []
    for i in range(n):
        t = duration * (i + 0.5) / n
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1",
                            "-vf", f"scale={w}:-2,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
        data = r.stdout
        h = len(data) // w
        out.append([data[y * w:(y + 1) * w] for y in range(h)])
    return out, w, h


def motion(fr, cells):
    """Mean absolute change of the given pixels between consecutive sampled frames."""
    tot = 0
    for a, b in zip(fr, fr[1:]):
        tot += sum(abs(a[y][x] - b[y][x]) for y, x in cells) / len(cells)
    return tot / (len(fr) - 1)


def bezel(f, w, h):
    """True if both sides have a dark column (a device bezel) spanning most of the height, with a
    clearly lighter strip between it and the edge (the background around the phone)."""
    rows = range(h // 8, 7 * h // 8)
    def side(cols):
        for x in cols:
            dark = sum(1 for y in rows if f[y][x] < 45) / len(rows)
            if dark < 0.6:
                continue
            outside = [f[y][xx] for y in rows for xx in (range(0, x) if x < w // 2 else range(x + 1, w))]
            if outside and sum(outside) / len(outside) > 60:
                return True
        return False
    return side(range(1, w // 5)) and side(range(w - 2, w - w // 5, -1))


def check_preview(path):
    out = []
    w, h, fps, dur = probe(path)
    if (w, h) not in SIZES:
        out.append(f"{path}: {w}x{h} is not an accepted app preview resolution (e.g. 886x1920 for iPhone 6.9\").")
    if not 15 <= dur <= 30:
        out.append(f"{path}: {dur:.1f}s; app previews must be 15-30 s.")
    if fps > 30.5:
        out.append(f"{path}: {fps:.0f} fps; app previews are at most 30 fps.")
    fr, fw, fh = frames(path, dur)
    m = max(2, round(fw * 0.05))
    border = [(y, x) for y in range(fh) for x in range(fw) if x < m or x >= fw - m]
    centre = [(y, x) for y in range(fh // 4, 3 * fh // 4) for x in range(fw // 4, 3 * fw // 4)]
    b, c = motion(fr, border), motion(fr, centre)
    # Footage that fills the screen changes at the edges too; a frame/background stays put.
    # A phone frame on a background that changes colour per scene escapes the check above:
    # look for a dark bezel column near each side with a lighter background outside it.
    framed = sum(1 for f in fr if bezel(f, fw, fh))
    if framed >= 0.5 * len(fr):
        out.append(f"{path}: {framed}/{len(fr)} sampled frames show a phone bezel on a background "
                   "(Guideline 2.3.4). Use full-screen captures with text overlays.")
    elif c > 6 and b < 0.15 * c:
        out.append(f"{path}: the left/right edges barely change (edge motion {b:.1f} vs centre {c:.1f}), "
                   "which means the app sits inside a frame or on a background (Guideline 2.3.4). "
                   "Use full-screen captures with text overlays; keep the framed version for social media.")
    return out


def main(argv):
    if len(argv) < 3 or argv[1] not in {"binary", "preview", "app-json"}:
        print(__doc__, file=sys.stderr)
        return 2
    cmd, args = argv[1], argv[2:]
    errors = []
    if cmd == "binary":
        allow = {args[i + 1] for i, a in enumerate(args) if a == "--allow" and i + 1 < len(args)}
        errors = check_binary(args[0], allow)
    elif cmd == "app-json":
        errors = check_app_json(args[0])
    else:
        for p in args:
            errors += check_preview(p)
    for e in errors:
        print("ERROR:", e, file=sys.stderr)
    if not errors:
        print(f"review_check {cmd}: ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
