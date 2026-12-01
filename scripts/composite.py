"""Rasterize a batch of optical overlays and encode the photographed instruments."""

from dataclasses import dataclass
from html import escape
import math
import subprocess
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw, ImageFilter

from render_monitor import REEL_H, REEL_X, REEL_Y
from theme import Theme


CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SCALE = 2
DURATIONS = (90, 110, 850, 850, 850, 850)
PROGRESS = (0, 10, 25, 50, 75, 100)


@dataclass(frozen=True)
class Overlay:
    theme: Theme
    slot: int
    svg: str


def rasterize(overlays, work):
    # Each theme occupies one column. SVG filters stay local to their document.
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
        positions[key, overlay.slot] = (x, y, x+width, y+height)
        source = work / f"{key}-{overlay.slot}.svg"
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
    # Feather only the outermost native pixels, clear of the feet and cabinet lip.
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for inset in range(12):
        alpha = round(255 * min(1, (12-inset)/8))
        draw.rectangle((inset, inset, size[0]-1-inset, size[1]-1-inset), outline=alpha)
    return Image.composite(Image.new("RGB", size, canvas), photo, mask)


def frames(base, slides):
    origin = (REEL_X*SCALE, REEL_Y*SCALE)
    # A diffused optical halo brightens the photographed jewel through its lens.
    jewel = Image.new("L", (48, 48))
    ImageDraw.Draw(jewel).ellipse((14, 14, 34, 34), fill=255)
    jewel = jewel.filter(ImageFilter.GaussianBlur(5))
    led = Image.new("RGB", jewel.size, (101, 250, 140))
    for slot, slide in enumerate(slides):
        selected = base.copy()
        cut = REEL_H*SCALE
        strip = slide.crop((0, cut, slide.width, slide.height))
        selected.paste(strip, (origin[0], origin[1]+cut), strip)
        reel = slide.crop((0, 0, slide.width, cut))
        alpha = reel.getchannel("A")
        warmup = alpha.point(lambda a: round(a*.62))
        for phase, percent in enumerate(PROGRESS):
            frame = selected.copy()
            draw = ImageDraw.Draw(frame)
            if phase == 0:
                draw.line((82*SCALE, 353*SCALE, 572*SCALE-1, 353*SCALE), fill=(102, 84, 52))
            else:
                frame.paste(reel, origin, warmup if phase == 1 else alpha)
                # Keep a one-native-pixel outline around the luminous fill.
                right = 424*SCALE + round(198*percent/100)
                bar = Image.new("L", (212, 20))
                ImageDraw.Draw(bar).rectangle((7, 7, right-842, 12), fill=102)
                frame.paste("#F5BC62", (842, 868, 1054, 888), bar.filter(ImageFilter.GaussianBlur(3)))
                draw.rectangle((849, 875, right, 880), fill="#F5BC62")
            if phase in (1, 2, 4):
                draw.rectangle((1156, 864, 1167, 883), fill="#F5BC62")
            angle = math.tau * (slot*len(PROGRESS)+phase) / (len(slides)*len(PROGRESS))
            intensity = .21 + .17*math.sin(angle)
            frame.paste(led, (668*SCALE-24, 138*SCALE-24),
                        jewel.point(lambda a: round(a*intensity)))
            yield frame


def encode(overlays, hardware, work):
    images = rasterize(overlays, work)
    outputs = {}
    for overlay in overlays:
        if overlay.slot:
            continue
        theme = overlay.theme
        key = theme.key
        ink = images[key, 0]
        base = shell_base(hardware / f"tv-{key}.png", ink.size, theme.canvas)
        base.paste(ink, (0, 0), ink)
        slides = [images[key, slot] for slot in range(1, 6)]
        target = work / f"tv-monitor-{key}.webp"
        cmd = ["img2webp", "-loop", "0", "-lossy", "-q", "84", "-m", "4"]
        for i, frame in enumerate(frames(base, slides)):
            # Raw PPM avoids spending the compositor budget compressing temporary PNGs.
            path = work / f"frame-{i:02}.ppm"
            frame.save(path)
            cmd.extend(["-d", str(DURATIONS[i % len(DURATIONS)]), path])
        subprocess.run([*cmd, "-o", target], check=True)
        outputs[f"assets/{target.name}"] = target.read_bytes()
    return outputs
