"""review_check.py catches the two real App Review rejections (2.5.4, 2.3.4)."""
import importlib.util
import json
import pathlib
import plistlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("review_check", ROOT / "assets/scripts/review_check.py")
rc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rc)


def archive(d, info):
    app = pathlib.Path(d) / "X.xcarchive/Products/Applications/X.app"
    app.mkdir(parents=True)
    (app / "Info.plist").write_bytes(plistlib.dumps(info))
    return str(app.parents[2])


class BinaryTests(unittest.TestCase):
    def test_audio_mode_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "binary", archive(d, {"UIBackgroundModes": ["audio"]})]), 1)

    def test_allowed_mode_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "binary", archive(d, {"UIBackgroundModes": ["audio"]}), "--allow", "audio"]), 0)

    def test_no_modes_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "binary", archive(d, {})]), 0)


class AppJsonTests(unittest.TestCase):
    def run_json(self, plugins):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "app.json"
            p.write_text(json.dumps({"expo": {"plugins": plugins}}))
            return rc.main(["x", "app-json", str(p)])

    def test_expo_audio_default_fails(self):
        self.assertEqual(self.run_json([["expo-audio", {"microphonePermission": "x"}]]), 1)
        self.assertEqual(self.run_json(["expo-audio"]), 1)

    def test_expo_audio_off_passes(self):
        self.assertEqual(self.run_json([["expo-audio", {"enableBackgroundPlayback": False}]]), 0)


@unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
class PreviewTests(unittest.TestCase):
    def make(self, d, framed):
        out = str(pathlib.Path(d) / ("framed.mp4" if framed else "full.mp4"))
        src = "nullsrc=s=886x1920:r=30:d=16,geq=lum=random(1)*255:cb=128:cr=128"
        if framed:  # moving app footage in a box on a static background
            vf = ["-f", "lavfi", "-i", "color=c=0x1a1a1a:size=886x1920:rate=30:duration=16",
                  "-f", "lavfi", "-i", "nullsrc=s=620x1350:r=30:d=16,geq=lum=random(1)*255:cb=128:cr=128",
                  "-filter_complex", "[0][1]overlay=133:400"]
        else:
            vf = ["-f", "lavfi", "-i", src]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *vf, "-pix_fmt", "yuv420p", out], check=True)
        return out

    def test_framed_preview_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "preview", self.make(d, True)]), 1)

    def test_full_screen_preview_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "preview", self.make(d, False)]), 0)

    def test_bezel_on_changing_background_fails(self):
        """A phone with a dark bezel whose background colour changes per scene (static-edge test misses it)."""
        with tempfile.TemporaryDirectory() as d:
            out = str(pathlib.Path(d) / "bezel.mp4")
            parts = []
            for i, colour in enumerate(["0x3f7d4e", "0x96be a0".replace(" ", ""), "0xd6744a", "0xe8b248"]):
                part = str(pathlib.Path(d) / f"p{i}.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:size=886x1920:rate=30:duration=4",
                                "-f", "lavfi", "-i", "color=c=0x0c0e0d:size=636:1340:rate=30:duration=4".replace("636:1340", "636x1340"),
                                "-f", "lavfi", "-i", "nullsrc=s=600x1304:r=30:d=4,geq=lum=random(1)*255:cb=128:cr=128",
                                "-filter_complex", "[0][1]overlay=125:510[a];[a][2]overlay=143:528",
                                "-pix_fmt", "yuv420p", part], check=True)
                parts.append(part)
            lst = pathlib.Path(d) / "l.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", out], check=True)
            self.assertEqual(rc.main(["x", "preview", out]), 1)


class MetaTokenTests(unittest.TestCase):
    def plist(self, d, info):
        p = pathlib.Path(d) / "Info.plist"; p.write_bytes(plistlib.dumps(info)); return str(p)

    def test_meta_without_client_token_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "binary", self.plist(d, {"FacebookAppID": "123"})]), 1)

    def test_meta_with_client_token_passes(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rc.main(["x", "binary", self.plist(d, {"FacebookAppID": "123", "FacebookClientToken": "a" * 32})]), 0)

    def test_app_json_plugin_without_token_fails_unless_app_config_adds_it(self):
        with tempfile.TemporaryDirectory() as d:
            j = pathlib.Path(d) / "app.json"
            j.write_text(json.dumps({"expo": {"plugins": [["react-native-fbsdk-next", {"appID": "123"}]]}}))
            self.assertEqual(rc.main(["x", "app-json", str(j)]), 1)
            (pathlib.Path(d) / "app.config.js").write_text("// sets clientToken from a private file")
            self.assertEqual(rc.main(["x", "app-json", str(j)]), 0)


if __name__ == "__main__":
    unittest.main()
