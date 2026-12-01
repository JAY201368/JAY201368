"""Offline contract tests for the published profile and its generator."""

from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
import unittest
from xml.etree import ElementTree as ET


from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build

SVG = "{http://www.w3.org/2000/svg}"
STEMS = ("rack-00-mainframe", "slot-01-coding-agent-neo", "slot-02-codex-castor",
         "slot-03-maestro", "slot-04-hikari-daily", "slot-05-zf2lumix")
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
        expected = {f"{stem}-{mode}.webp" for stem in STEMS for mode in ("light", "dark")}
        self.assertEqual({asset.name for asset in self.assets}, expected)
        for asset in self.assets:
            with self.subTest(asset=asset.name), Image.open(asset) as image:
                self.assertEqual(image.format, "WEBP")
                mainframe = asset.stem.startswith("rack")
                size = (1668, 712) if mainframe else (
                    (828, 348) if asset.stem.startswith(("slot-01", "slot-02")) else (548, 372))
                self.assertEqual(image.size, size)
                self.assertLess(asset.stat().st_size, (800 if mainframe else 150)*1000)
                self.assertEqual(image.is_animated, mainframe)
                self.assertEqual(image.n_frames, 24 if mainframe else 1)
                if mainframe:
                    self.assertEqual(image.info["loop"], 0)
                canvas = (13, 17, 23) if asset.stem.endswith("dark") else (255, 255, 255)
                for i in range(image.n_frames):
                    image.seek(i)
                    image.load()
                    if mainframe:
                        self.assertEqual(image.info["duration"], 200)
                        # Four complete blinks remain distinct after lossy compression.
                        red = image.getpixel((1154, 596))[0]
                        self.assertEqual(red > 150, i % 6 < 3)
                    for x in (0, image.width-1):
                        for y in (0, image.height-1):
                            self.assertTrue(all(abs(a-b) <= 6 for a, b in
                                                zip(image.getpixel((x, y))[:3], canvas)),
                                            (i, x, y, image.getpixel((x, y)), canvas))

    def test_overlay_xml_accessibility_and_local_references(self):
        self.assertEqual({item.name for item in self.overlays}, {p.stem for p in self.assets})
        seen = set()
        for item in self.overlays:
            with self.subTest(overlay=item.name):
                content = item.svg
                root = ET.fromstring(content)
                self.assertEqual(root.tag, SVG + "svg")
                self.assertEqual(root.get("role"), "img")
                title = root.find(SVG + "title")
                self.assertTrue(title.text.strip())
                self.assertEqual(root.get("aria-labelledby"), title.get("id"))
                logo = root.find(f".//{SVG}g[@aria-label='JAY']/{SVG}path")
                self.assertEqual(logo is not None, item.shell == "mainframe")
                ids = [node.get("id") for node in root.iter() if "id" in node.attrib]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(i.startswith(item.name + "-") for i in ids))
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
            with self.subTest(overlay=item.name):
                root = ET.fromstring(item.svg)
                texts = ["".join(el.itertext()) for el in root.iter(SVG+"text")]
                if item.shell == "mainframe":
                    identity = self.profile["identity"]
                    self.assertEqual(root.get("viewBox"), "0 0 834 356")
                    for value in (identity["role"], identity["degree"], identity["positioning"],
                                  identity["institution"], f"{identity['unit']}  //  {identity['bench']}",
                                  f"{identity['revision']}  ·  {identity['institute_code']}"):
                        self.assertIn(value, texts)
                    for i, track in enumerate(self.profile["tracks"]):
                        self.assertIn(track["title"].upper(), texts)
                        self.assertIn(track["tags"], texts)
                        self.assertIn(f"{i+1:02} {track['node']}", texts)
                        row = root.findall(f".//{SVG}rect[@y='{159+i*21}'][@width='4']")
                        self.assertEqual(len(row), 12)
                        self.assertEqual(sum(el.get("fill") != "#263022" for el in row),
                                         (12, 9, 6, 4)[i])
                    for trait in self.profile["traits"]:
                        self.assertIn(trait["label"], texts)
                        self.assertIn(trait["code"], texts)
                else:
                    slot = int(item.name.split("-")[1])
                    repo = self.profile["repositories"][slot-1]
                    self.assertEqual(root.get("viewBox"), "0 0 414 174" if slot < 3 else "0 0 274 186")
                    self.assertIn(f"SLOT {slot:02} · {repo['domain'].upper()}", texts)
                    for value in [repo["name"], repo["stack"], repo["strip"], repo["priority"],
                                  *repo["nodes"], *repo["summary"], "REPO ↗"]:
                        self.assertIn(value, texts)

    def test_readme_structure_links_and_copy(self):
        html = Markup(self.readme)
        self.assertEqual(html.elements("p"), [{"align": "center"}]*4)
        self.assertEqual(html.elements("details"), [{}, {}])
        self.assertEqual(len(html.elements("picture")), 6)
        self.assertEqual([a["href"] for a in html.elements("a")],
                         [f"https://github.com/JAY201368/{n}" for n in NAMES] + list(SURFACES))
        self.assertFalse(any(t in {"style", "script", "table"} or "style" in a for t, a in html.tags))
        for i, (img, stem, w) in enumerate(zip(html.elements("img"), STEMS, (834, 414, 414, 274, 274, 274), strict=True)):
            self.assertEqual(img["width"], str(w))
            self.assertTrue(img["alt"])
            self.assertEqual(img["src"], f"assets/{stem}-dark.webp")
            sources = html.elements("source")[i*2:i*2+2]
            self.assertEqual(sources, [{"media": f"(prefers-color-scheme: {mode})",
                                        "srcset": f"assets/{stem}-{mode}.webp"} for mode in ("dark", "light")])
        copy = unescape(self.readme)
        for repo in self.profile["repositories"]:
            self.assertIn(f"| {repo['name']} |", copy)
            self.assertIn(repo["mechanism"], copy)
            self.assertIn(repo["craft"], copy)
        for item in self.profile["principles"]:
            self.assertIn(f"- **{item['title']}**", copy)
        self.assertEqual(len(re.findall(r"^<sub><code>LIVE SURFACES</code>.*</sub>$",
                                        self.readme, re.MULTILINE)), 1)
        for surface in self.profile["surfaces"]:
            self.assertIn(surface["label"] + " ↗", copy)
        self.assertIn("Architecture Notes", copy)
        self.assertIn("Engineering & Design Stance", copy)
        self.assertIn("static hardware shells", copy)
        self.assertIn("zero external runtime dependencies.", copy)

    def test_english_copy_and_forbidden_services(self):
        documents = [("README.md", self.readme), *((item.name, item.svg) for item in self.overlays)]
        for name, markup in documents:
            with self.subTest(file=name):
                copy = unescape(markup)
                for forbidden in ("jay201368" + ".blog", "shields" + ".io", "github-readme" + "-stats"):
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
