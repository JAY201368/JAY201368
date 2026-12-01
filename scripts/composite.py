"""Rasterize a batch of optical overlays and encode the photographed instruments."""

from dataclasses import dataclass
from html import escape
import math
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from render_mainframe import BUS_Y, GLASS, NODES
from theme import Theme


CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SCALE = 2
FRAMES = 24


@dataclass(frozen=True)
class Overlay:
    name: str
    shell: str
    theme: Theme
    svg: str


def rasterize(overlays, work):
    # Each theme occupies one column. Separate SVG documents keep filter and
    # clipping coordinates local, even for cartridges sharing the same shell.
    positions = {}
    heights = {}
    column_width = 834
    tags = []
    for overlay in overlays:
        root = ET.fromstring(overlay.svg)
        width, height = int(root.get("width")), int(root.get("height"))
        key = overlay.theme.key
        x = 0 if key == "dark" else column_width
        y = heights.get(key, 0)
        heights[key] = y + height
        positions[overlay.name] = (x, y, x+width, y+height)
        source = work / f"{overlay.name}.svg"
        source.write_text(overlay.svg, encoding="utf-8")
        tags.append(f'<img src="{escape(source.name)}" width="{width}" height="{height}" '
                    f'style="position:absolute;left:{x}px;top:{y}px">')

    page = work / "overlays.html"
    page.write_text('<!doctype html><meta charset="utf-8"><body style="margin:0">'
                    + "".join(tags) + "</body>", encoding="utf-8")
    atlas = work / "overlays.png"
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--disable-background-networking", "--no-first-run", "--no-default-browser-check",
        "--default-background-color=00000000", "--force-device-scale-factor=2",
        "--force-color-profile=srgb", "--disable-lcd-text",
        f"--user-data-dir={work / 'chrome'}", f"--screenshot={atlas}",
        f"--window-size={column_width*2},{max(heights.values())+100}", page.as_uri(),
    ], check=True, capture_output=True, timeout=90)
    images = {}
    with Image.open(atlas) as batch:
        if batch.mode != "RGBA":
            raise ValueError("Chrome did not return an RGBA overlay atlas")
        for name, box in positions.items():
            bounds = tuple(v*SCALE for v in box)
            if bounds[2] > batch.width or bounds[3] > batch.height:
                raise ValueError(f"Chrome clipped {name}")
            image = batch.crop(bounds)
            alpha = image.getchannel("A")
            minimum, maximum = alpha.getextrema()
            if minimum != 0 or maximum < 220 or alpha.getpixel((0, 0)):
                raise ValueError(f"Expected transparent background and visible ink in {name}")
            images[name] = image
    return images


def shell_base(source, size, canvas):
    with Image.open(source) as master:
        photo = master.convert("RGB").resize(size, Image.Resampling.LANCZOS)
    # Only the outside two pixels become solid canvas. Two fractional steps
    # retain the original shadow where the photographed edge meets the matte.
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for inset, weight in enumerate((255, 255, 100, 28)):
        draw.rectangle((inset, inset, size[0]-1-inset, size[1]-1-inset), outline=weight)
    if canvas == (13, 17, 23):
        # The dark studio backdrop runs a few pixels past the rack ears. Lift
        # its near-black pixels into the canvas while retaining the bright lip.
        margin = Image.new("L", size)
        edge = ImageDraw.Draw(margin)
        for inset in range(12):
            weight = min(255, (12-inset)*40)
            edge.rectangle((inset, inset, size[0]-1-inset, size[1]-1-inset), outline=weight)
        backdrop = photo.convert("L").point(lambda v: max(0, min(255, (24-v)*20)))
        mask = ImageChops.lighter(mask, ImageChops.multiply(margin, backdrop))
    return Image.composite(Image.new("RGB", size, canvas), photo, mask).convert("RGBA")


def glow(mask, color, radius, strength):
    halo = mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda a: round(a*strength))
    sprite = Image.new("RGBA", mask.size, color)
    sprite.putalpha(halo)
    return sprite


def frames(base):
    # All sprites and masks below are in native Retina pixels.
    dot = Image.new("L", (32, 32))
    ImageDraw.Draw(dot).ellipse((12, 12, 20, 20), fill=255)
    packet = glow(dot, (255, 171, 58), 3.5, .85)
    ImageDraw.Draw(packet).ellipse((13, 13, 19, 19), fill=(255, 208, 129, 255))

    block = Image.new("L", (28, 36))
    ImageDraw.Draw(block).rectangle((8, 8, 19, 27), fill=255)
    cursor = glow(block, (245, 188, 98), 3, .42)
    ImageDraw.Draw(cursor).rectangle((8, 8, 19, 27), fill=(245, 188, 98, 255))

    jewel = Image.new("L", (72, 72))
    ImageDraw.Draw(jewel).ellipse((24, 24, 48, 48), fill=255)
    led = glow(jewel, (73, 242, 131), 8, 1)
    led_alpha = led.getchannel("A")

    gx, gy, gw, gh = (n*SCALE for n in GLASS)
    cavity = Image.new("L", (gw, gh))
    ImageDraw.Draw(cavity).rounded_rectangle((0, 0, gw-1, gh-1), radius=24, fill=255)
    cavity = cavity.filter(ImageFilter.GaussianBlur(1))
    band = 16*SCALE
    scan = Image.new("RGBA", (gw, gh), (252, 188, 99))
    # Each phase starts and ends outside the cavity, making wraparound continuous.
    for i in range(FRAMES):
        frame = base.copy()
        mask = Image.new("L", (gw, gh))
        top = round(-band + (gh+band)*i/FRAMES)
        draw = ImageDraw.Draw(mask)
        for dy in range(band):
            alpha = round(10 * math.sin(math.pi*dy/(band-1))**2)
            draw.line((0, top+dy, gw-1, top+dy), fill=alpha)
        scan.putalpha(ImageChops.multiply(mask, cavity))
        frame.alpha_composite(scan, (gx, gy))

        # Eight samples per gap. Clip the whole sprite (including its bloom)
        # at the package walls, so it disappears into each node before exiting.
        segment, step = divmod(i, 8)
        left = SCALE*NODES[segment][1] + 2
        right = SCALE*NODES[segment+1][0] - 2
        center = round(left-8 + (right-left+16)*step/7)
        origin = center - packet.width//2
        start, end = max(left, origin), min(right, origin+packet.width)
        if start < end:
            frame.alpha_composite(packet.crop((start-origin, 0, end-origin, packet.height)),
                                  (start, BUS_Y*SCALE-16))
        if i % 6 < 3:
            frame.alpha_composite(cursor, (574*SCALE-8, 293*SCALE-8))
        intensity = .23 + .15*math.sin(math.tau*i/FRAMES)
        led.putalpha(led_alpha.point(lambda a: round(a*intensity)))
        frame.alpha_composite(led, (642*SCALE-36, 65*SCALE-36))
        yield frame.convert("RGB")


def encode(overlays, hardware, work):
    images = rasterize(overlays, work)
    outputs = {}
    for overlay in overlays:
        image = images[overlay.name]
        master = hardware / f"{overlay.shell}-{overlay.theme.key}.png"
        base = Image.alpha_composite(shell_base(master, image.size, overlay.theme.canvas), image)
        target = work / f"{overlay.name}.webp"
        if overlay.shell == "mainframe":
            paths = []
            for i, frame in enumerate(frames(base)):
                path = work / f"frame-{i:02}.png"
                frame.save(path, compress_level=1)
                paths.append(path)
            cmd = ["img2webp", "-loop", "0", "-d", "200", "-lossy", "-q", "86",
                   "-m", "4", *paths, "-o", target]
        else:
            path = work / "cartridge.png"
            base.convert("RGB").save(path, compress_level=1)
            cmd = ["cwebp", "-quiet", "-q", "90", "-m", "6", path, "-o", target]
        subprocess.run(cmd, check=True)
        outputs[f"assets/{target.name}"] = target.read_bytes()
    return outputs
