"""Offline contract tests for the published profile and its generator."""

from html import unescape
from html.parser import HTMLParser
from itertools import combinations
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from xml.etree import ElementTree as ET


from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build

SVG = "{http://www.w3.org/2000/svg}"
NAMES = ("CodingAgentNeo", "codex-castor", "maestro", "HikariDaily", "zf2lumix")
SURFACES = ("https://jay201368.github.io/codex-castor/", "https://jay201368.github.io/maestro/",
            "https://hikari.jay2312.top/", "https://jay201368.github.io/zf2lumix/")


class Markup(HTMLParser):
    def __init__(self, document):
        super().__init__()
        self.tags = []
        self.feed(document)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets = sorted((ROOT / "assets").iterdir())
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        with (ROOT / "profile.toml").open("rb") as source:
            cls.profile = tomllib.load(source)

        cls.overlays = list(build.overlays(cls.profile))

    def test_published_webp_sizes_animation_and_mattes(self):
        expected = {f"tv-monitor-{mode}.webp" for mode in ("light", "dark")}
        self.assertEqual({asset.name for asset in self.assets}, expected)
        self.assertEqual({p.name for p in (ROOT / "hardware").iterdir()},
                         {"tv-light.png", "tv-dark.png"})
        for asset in self.assets:
            with self.subTest(asset=asset.name), Image.open(asset) as image:
                self.assertEqual(image.format, "WEBP")
                self.assertEqual(image.size, (1668, 1032))
                self.assertLess(asset.stat().st_size, 1_000_000)
                self.assertTrue(image.is_animated)
                self.assertEqual(image.n_frames, 30)
                self.assertEqual(image.info["loop"], 0)
                durations = []
                dwell_reels = []
                canvas = (13, 17, 23) if asset.stem.endswith("dark") else (255, 255, 255)
                for i in range(image.n_frames):
                    slot, phase = divmod(i, 6)
                    image.seek(i)
                    image.load()
                    durations.append(image.info["duration"])
                    with self.subTest(frame=i):
                        for x in (0, image.width-1):
                            for y in (0, image.height-1):
                                rgb = image.getpixel((x, y))[:3]
                                self.assertLessEqual(max(abs(a-b) for a, b in zip(rgb, canvas)), 6)
                        self.assertEqual(image.getpixel((1162, 874))[0] > 150, phase in (1, 2, 4))
                        for channel in range(5):
                            self.assertEqual(image.getpixel((248+54*channel, 874))[0] > 150, channel == slot)
                        row = image.crop((849, 878, 1047, 879)).getchannel("R")
                        fill_width = sum(row.histogram()[150:])
                        self.assertAlmostEqual(fill_width, (0, 20, 50, 99, 149, 198)[phase], delta=2)
                        title = image.crop((164, 610, 466, 655)).convert("L")
                        if phase == 0:
                            blank = title
                            self.assertLess(blank.getextrema()[1], 50)
                        elif phase == 1:
                            warmup = ImageStat.Stat(ImageChops.difference(title, blank)).mean[0]
                        elif phase == 2:
                            full = ImageStat.Stat(ImageChops.difference(title, blank)).mean[0]
                            self.assertAlmostEqual(warmup/full, .62, delta=.06)
                            dwell_reels.append(image.crop((164, 560, 1144, 820)).convert("L"))
                self.assertEqual(durations, [90, 110, 850, 850, 850, 850]*5)
                self.assertEqual(sum(durations), 18_000)
                for a, b in combinations(dwell_reels, 2):
                    self.assertGreater(ImageStat.Stat(ImageChops.difference(a, b)).mean[0], 5)

    def test_overlay_xml_accessibility_and_local_references(self):
        self.assertCountEqual([(item.theme.key, item.slot) for item in self.overlays],
                              [(key, slot) for key in ("dark", "light") for slot in range(6)])
        seen = set()
        for item in self.overlays:
            with self.subTest(theme=item.theme.key, slot=item.slot):
                content = item.svg
                root = ET.fromstring(content)
                self.assertEqual(root.tag, SVG + "svg")
                self.assertEqual(root.get("role"), "img")
                title = root.find(SVG + "title")
                self.assertTrue(title.text.strip())
                self.assertEqual(root.get("aria-labelledby"), title.get("id"))
                paths = root.findall(f".//{SVG}g[@aria-label='JAY']/{SVG}path")
                self.assertEqual(len(paths), 0 if item.slot else 3)
                for path in paths:
                    self.assertRegex(path.get("d"), r"^M[0-9].*Z$")
                ids = [node.get("id") for node in root.iter() if "id" in node.attrib]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(seen.isdisjoint(ids))
                seen.update(ids)
                self.assertNotRegex(content.replace('xmlns="http://www.w3.org/2000/svg"', ""),
                                    r'(?i)(?:https?:|@import|data:|file:|href="//)')
                local = {"#" + i for i in ids}
                for ref in re.findall(r"url\(([^)]+)\)", content):
                    self.assertIn(ref, local)
                for el in root.iter():
                    self.assertNotIn(el.tag, {SVG+"script", SVG+"image", SVG+"foreignObject"})
                    for key, val in el.attrib.items():
                        if key.split("}")[-1] == "href":
                            self.assertIn(val, local)

    def test_overlay_profile_copy_and_geometry(self):
        for item in self.overlays:
            with self.subTest(theme=item.theme.key, slot=item.slot):
                root = ET.fromstring(item.svg)
                texts = ["".join(el.itertext()) for el in root.iter(SVG+"text")]
                if item.slot == 0:
                    identity = self.profile["identity"]
                    self.assertEqual(root.get("viewBox"), "0 0 834 516")
                    for value in (identity["role"], identity["degree"], identity["positioning"],
                                  identity["institution"], f"{identity['unit']}  //  ENGINEERING MONITOR",
                                  f"{identity['revision']} · {identity['institute_code']}"):
                        self.assertIn(value, texts)
                    for i, track in enumerate(self.profile["tracks"]):
                        self.assertIn(track["title"].upper(), texts)
                        self.assertIn(track["tags"], texts)
                        self.assertIn(f"{i+1:02}", texts)
                        row = root.findall(f".//{SVG}rect[@y='{170+i*22}'][@width='4']")
                        self.assertEqual(len(row), 12)
                        self.assertEqual(sum(el.get("fill") != "#263022" for el in row),
                                         (12, 9, 6, 4)[i])
                    for trait in self.profile["traits"]:
                        self.assertIn(trait["label"], texts)
                        self.assertIn(trait["code"], texts)
                else:
                    slot = item.slot
                    repo = self.profile["repositories"][slot-1]
                    self.assertEqual(root.get("viewBox"), "68 268 518 180")
                    self.assertIn(f"PINNED REEL · CH {slot:02}/05 · {repo['domain'].upper()}", texts)
                    self.assertIn(f"{repo['stack']}  ·  {repo['priority']}", texts)
                    self.assertEqual(len(repo["summary"]), 2)
                    for value in [repo["name"], repo["strip"], *repo["nodes"], *repo["summary"]]:
                        self.assertIn(value, texts)

    def test_readme_structure_links_and_copy(self):
        html = Markup(self.readme)
        self.assertEqual(html.elements("p"), [{"align": "center"}]*2)
        for tag in ("picture", "sub"):
            self.assertEqual(html.elements(tag), [{}])
        self.assertEqual(html.elements("details"), [])
        self.assertEqual([a["href"] for a in html.elements("a")], list(SURFACES))
        self.assertFalse(any(t in {"style", "script", "table"} or "style" in a for t, a in html.tags))
        img, = html.elements("img")
        self.assertEqual(img["width"], "834")
        self.assertEqual(img["src"], "assets/tv-monitor-dark.webp")
        self.assertEqual(html.elements("source"), [
            {"media": f"(prefers-color-scheme: {mode})", "srcset": f"assets/tv-monitor-{mode}.webp"}
            for mode in ("dark", "light")])
        self.assertIn("Undergraduate, Software Institute, Nanjing University", img["alt"])
        self.assertIn("JAY", img["alt"])
        self.assertIn(", ".join(f"{i:02} {t['title']}" for i, t in enumerate(self.profile["tracks"], 1)),
                      img["alt"])
        self.assertIn(", ".join(NAMES), img["alt"])
        copy = unescape(self.readme)
        bar = re.findall(r"^<sub><code>LIVE SURFACES</code>.*</sub>$", copy, re.MULTILINE)
        self.assertEqual(len(bar), 1)
        for surface in self.profile["surfaces"]:
            self.assertIn(f'<a href="{surface["url"]}">{surface["label"]} ↗</a>', bar[0])
        self.assertNotIn("How I Build", copy)

    def test_english_copy_and_forbidden_services(self):
        documents = [("README.md", self.readme), *((f"{item.theme.key}/{item.slot}", item.svg) for item in self.overlays)]
        for name, markup in documents:
            with self.subTest(file=name):
                copy = unescape(markup)
                for forbidden in ("jay201368" + ".blog", "shields" + ".io", "github-readme" + "-stats",
                                  "static build", "zero-ext-deps", "profile.toml", "hardware/"):
                    self.assertNotIn(forbidden, copy.lower())
                # Allow the instrument's printed punctuation and arrow, excluding emoji
                # code points, presentation selectors, and composed emoji sequences.
                self.assertEqual({c for c in copy if not c.isascii()} - set("·—↗"), set())

    def test_check_reports_drift_without_writing(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            generated = {"assets/card.webp": b"encoded", "README.md": b"text\n"}
            self.assertCountEqual(build.publish(root, generated, check=True), list(generated))
            self.assertFalse((root / "assets").exists())
            self.assertEqual(build.publish(root, generated, check=False), [])
            self.assertEqual(build.publish(root, generated, check=True), [])
            (root / "README.md").write_bytes(b"text\r\n")
            (root / "assets/card.webp").unlink()
            (root / "assets/obsolete.svg").touch()
            self.assertCountEqual(build.publish(root, generated, check=True),
                                  [*generated, "assets/obsolete.svg"])
            self.assertEqual((root / "README.md").read_bytes(), b"text\r\n")
            self.assertFalse((root / "assets/card.webp").exists())

    def test_check_rebuilds_published_outputs(self):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--check"],
                                cwd=ROOT.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
