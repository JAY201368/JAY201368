"""Transparent glass telemetry and metal lettering in CSS pixel units."""

from xml.etree import ElementTree as ET

from theme import AMBER, TRACE, Theme

MONO = "'SF Mono', 'JetBrains Mono', 'Cascadia Mono', 'Menlo', 'Consolas', monospace"
SANS = "'Helvetica Neue', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"


def add(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {
        key.rstrip("_").replace("_", "-"): str(value) for key, value in attrs.items()
    })


def rect(parent, x, y, w, h, fill, rx=0, **attrs):
    return add(parent, "rect", x=x, y=y, width=w, height=h, rx=rx, fill=fill, **attrs)


def path(parent, d, fill="none", **attrs):
    return add(parent, "path", d=d, fill=fill, **attrs)


def circle(parent, cx, cy, r, fill, **attrs):
    return add(parent, "circle", cx=cx, cy=cy, r=r, fill=fill, **attrs)


def label(parent, x, y, content, size, color, *, sans=False, **attrs):
    node = add(parent, "text", x=x, y=y, font_size=size, fill=color,
               font_family=SANS if sans else MONO, **attrs)
    node.text = content
    return node


class Instrument:
    def __init__(self, prefix: str, w: int, h: int, theme: Theme, title: str):
        self.prefix = prefix
        self.theme = theme
        self.root = ET.Element("svg", {
            "xmlns": "http://www.w3.org/2000/svg", "viewBox": f"0 0 {w} {h}",
            "width": str(w), "height": str(h), "role": "img",
            "aria-labelledby": self.id("title"), "xml:space": "preserve",
        })
        add(self.root, "title", id=self.id("title")).text = title
        self.defs = add(self.root, "defs")
        phosphor_bloom(self)
        scan = add(self.defs, "pattern", id=self.id("scan"), patternUnits="userSpaceOnUse",
                   width=3, height=3)
        rect(scan, 0, 2, 3, 1, "#000000")

    def id(self, name):
        return f"{self.prefix}-{name}"

    def paint(self, name):
        return f"url(#{self.id(name)})"

    def finish(self):
        # Indent structural elements only. Whitespace between tspans is display data.
        def indent(node, depth=0):
            if not len(node) or node.tag == "text":
                return
            node.text = "\n" + "  " * (depth + 1)
            for child in node:
                indent(child, depth + 1)
                child.tail = node.text
            node[-1].tail = "\n" + "  " * depth

        indent(self.root)
        return ET.tostring(self.root, encoding="unicode") + "\n"


def silkscreen(s, x, y, content, size, ink, **attrs):
    if s.theme.key == "light" and ink == s.theme.primary:
        label(s.root, x, y + .6, content, size, "#FFFFFF", opacity=.38,
              aria_hidden="true", **attrs)
    return label(s.root, x, y, content, size, ink.color, opacity=ink.opacity, **attrs)


def glass(s, x, y, w, h, radius):
    clip = add(s.defs, "clipPath", id=s.id("viewport"))
    rect(clip, x, y, w, h, "white", radius)
    group = add(s.root, "g", clip_path=s.paint("viewport"))
    rect(group, x, y, w, h, s.paint("scan"), opacity=.14)
    return group


def phosphor_bloom(s):
    bloom = add(s.defs, "filter", id=s.id("bloom"), x="-20%", y="-45%",
                width="140%", height="190%")
    add(bloom, "feGaussianBlur", stdDeviation="1.6")
    transfer = add(bloom, "feComponentTransfer")
    add(transfer, "feFuncA", type="linear", slope=".42")
    merge = add(bloom, "feMerge")
    add(merge, "feMergeNode")
    add(merge, "feMergeNode", in_="SourceGraphic")


def jay_logo(parent, x, y, color, scale=1, **attrs):
    g = add(parent, "g", transform=f"translate({x} {y}) scale({scale})",
            fill=color, aria_label="JAY", **attrs)
    for outline in (
        "M5 0H27V19L20 26H6L0 20V15H7V18L9 20H17L20 17V6H5Z",
        "M30 26V8L38 0H50L58 8V26H51V17H37V26ZM37 11H51V9L48 6H40L37 9Z",
        "M60 0H68L75 10L82 0H90L79 16V26H72V16Z",
    ):
        add(g, "path", d=outline, fill_rule="evenodd")


def trace(parent, x1, x2, y, color, bidirectional=False):
    path(parent, f"M{x1} {y}H{x2}m-3 -2.4 3 2.4 -3 2.4", stroke=color)
    if bidirectional:
        path(parent, f"M{x1+3} {y-2.4}l-3 2.4 3 2.4", stroke=color)


def schematic(s, x, y, w, h, nodes, duplex):
    window = glass(s, x, y, w, h, 3)
    bus = add(window, "g", filter=s.paint("bloom"))
    gap = 18
    widths = [len(name)*6+14 for name in nodes]
    free = w - sum(widths) - gap*(len(nodes)-1) - 20
    left = x+10
    cy = y+h/2
    for i, (name, width) in enumerate(zip(nodes, widths, strict=True)):
        width += free/len(nodes)
        rect(bus, left, cy-8.5, width, 17, "none", 2, stroke=TRACE)
        label(bus, left+width/2, cy+3.1, name, 9.5, AMBER, text_anchor="middle")
        left += width
        if i < len(nodes)-1:
            if duplex:
                # Transmit and receive occupy separate tracks on the flagship bus.
                link = add(bus, "g", transform=f"translate({left+2} {cy})")
                trace(link, 0, gap-4, -2, TRACE)
                reverse = add(link, "g", transform=f"translate({gap-4} 0) rotate(180)")
                trace(reverse, 0, gap-4, -2, TRACE)
            else:
                trace(bus, left+2, left+gap-2, cy, TRACE)
        left += gap
