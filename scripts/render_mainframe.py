"""Silkscreen and emissive overlays registered to the photographed mainframe."""

from math import cos, radians, sin

from svg_primitives import Instrument, add, circle, glass, jay_logo, label, path, rect, silkscreen, trace
from theme import AMBER, PRIORITIES, SECONDARY, TRACE


# Shared by the static phosphor traces and the animated packet/refresh masks.
GLASS = (56, 68, 538, 250)
NODES = ((70, 176), (206, 314), (344, 448), (478, 580))
BUS_Y = 269


def display(s, profile):
    identity = profile["identity"]
    g = glass(s, *GLASS, 12)
    jay_logo(g, 70, 80, AMBER, filter=s.paint("bloom"))
    label(g, 174, 94, identity["role"], 11.5, SECONDARY)
    label(g, 174, 110, identity["degree"], 10, "#BA9252")
    # Preserve glyph widths. Distribute the line's tracking over the safe area.
    label(g, 70, 134, identity["positioning"], 11, "#EDBF70", textLength=510,
          lengthAdjust="spacing", filter=s.paint("bloom"))
    path(g, "M70 147H580M70 245H580", stroke="#495740", opacity=".65")

    for i, (track, ink) in enumerate(zip(profile["tracks"], PRIORITIES, strict=True)):
        y = 167 + i * 21
        label(g, 70, y, f"{i+1:02}", 10.5, ink, font_weight="bold")
        lit = add(g, "g", filter=s.paint("bloom"))
        for j in range(12):
            x = 93 + j * 6
            if j < track["segments"]:
                rect(lit, x, y-8, 4, 8, ink)
            else:
                rect(g, x, y-8, 4, 8, "#263022", opacity=".72")
        label(g, 176, y, track["title"].upper(), 11, ink, font_weight="bold")
        label(g, 580, y, track["tags"], 9.5, TRACE, text_anchor="end")

    bus = add(g, "g", filter=s.paint("bloom"))
    for (_, right), (left, _) in zip(NODES, NODES[1:]):
        trace(bus, right, left, BUS_Y, TRACE, bidirectional=True)
    for i, ((x1, x2), track) in enumerate(zip(NODES, profile["tracks"], strict=True), 1):
        rect(bus, x1, 257, x2-x1, 24, "#0C100A", 3, fill_opacity=".55", stroke=TRACE)
        label(bus, (x1+x2)/2, 272.5, f"{i:02} {track['node']}", 10, SECONDARY,
              text_anchor="middle", letter_spacing=".5")
    label(g, 70, 302, "STATIC BUILD  ·  ZERO-EXT-DEPS  ·  DUAL-THEME", 9, "#A88B53")
    label(g, 570, 302, "READY", 9.5, SECONDARY, text_anchor="end")


def render(profile, theme):
    identity = profile["identity"]
    s = Instrument(f"rack-00-mainframe-{theme.key}", 834, 356, theme,
                   f"{identity['name']} — {identity['unit']} // {identity['institute_code']}")
    silkscreen(s, 46, 22.5, f"{identity['unit']}  //  {identity['bench']}",
               9.5, theme.primary, letter_spacing="1.2")
    silkscreen(s, 788, 22.5, identity["institution"], 9.5, theme.secondary,
               text_anchor="end", letter_spacing="1.0")
    display(s, profile)
    silkscreen(s, 658, 68.5, "PWR", 9.5, theme.primary, font_weight="bold")
    silkscreen(s, 634, 99, "CRAFT CALIBRATION", 8.8, theme.secondary, letter_spacing="1.1")
    path(s.root, "M750 96H788", stroke=theme.muted.color, stroke_width=".6", opacity=".7")
    detent_radius = 25 if theme.key == "light" else 21
    for y, trait in zip((131, 182, 234, 286), profile["traits"], strict=True):
        angle = radians(trait["angle"])
        circle(s.root, 648 + detent_radius*sin(angle), y - detent_radius*cos(angle), 1.6,
               theme.accent.color, opacity=theme.accent.opacity)
        silkscreen(s, 676, y-3, trait["code"], 11, theme.primary, font_weight="bold")
        silkscreen(s, 676, y+11, trait["label"], 9.5, theme.secondary, sans=True)
    silkscreen(s, 788, 336, f"{identity['revision']}  ·  {identity['institute_code']}",
               8.5, theme.muted, text_anchor="end")
    return s.finish()
