"""Transparent lettering and phosphor graphics registered to the TV photograph."""

from svg_primitives import Instrument, add, glass, jay_logo, label, path, rect, schematic, silkscreen
from theme import AMBER, PRIORITIES, SECONDARY, TRACE

REEL_X, REEL_Y = 68, 268
REEL_W, REEL_H = 518, 154
BORDER = "#45533E"


def channel(parent, slot, active):
    x = 122 + (slot-1)*27
    rect(parent, x, 430, 22, 14, AMBER if active else "none", 2,
         stroke=AMBER if active else BORDER)
    label(parent, x+11, 440.5, f"{slot:02}", 9, "#0B0F0A" if active else "#8C774B",
          text_anchor="middle", font_weight="bold" if active else "normal")


def base(profile, theme):
    identity = profile["identity"]
    s = Instrument(f"tv-monitor-{theme.key}", 834, 516, theme, identity["name"] + " engineering monitor")
    silkscreen(s, 42, 24, f"{identity['unit']}  //  ENGINEERING MONITOR",
               9.5, theme.primary, letter_spacing="1.2")
    silkscreen(s, 792, 24, identity["institution"], 9.5, theme.secondary,
               text_anchor="end", letter_spacing="1.0")
    silkscreen(s, 684, 141.5, "PWR", 9.5, theme.primary, font_weight="bold")
    silkscreen(s, 654, 184, "CRAFT CALIBRATION", 8.8, theme.secondary, letter_spacing="1.1")
    for y, trait in zip((216, 274, 332, 390), profile["traits"], strict=True):
        silkscreen(s, 702, y-3, trait["code"], 11, theme.primary, font_weight="bold")
        silkscreen(s, 702, y+11, trait["label"], 9.5, theme.secondary, sans=True)
    silkscreen(s, 654, 458, f"REEL · {len(profile['repositories'])} CH", 8.5, theme.muted,
               textLength=48, lengthAdjust="spacing")
    silkscreen(s, 796, 458, f"{identity['revision']} · {identity['institute_code']}",
               8.5, theme.muted, text_anchor="end", textLength=84, lengthAdjust="spacing")

    g = glass(s, 50, 70, 554, 388, 14)
    jay_logo(g, 68, 88, AMBER, filter=s.paint("bloom"))
    label(g, 172, 102, identity["role"], 11.5, SECONDARY)
    label(g, 172, 118, identity["degree"], 10, "#BA9252")
    label(g, 68, 144, identity["positioning"], 11, "#EDBF70", textLength=518, lengthAdjust="spacing")
    path(g, "M68 158H586", stroke=BORDER, opacity=".65")

    for i, (track, ink) in enumerate(zip(profile["tracks"], PRIORITIES, strict=True)):
        y = 178 + i*22
        label(g, 68, y, f"{i+1:02}", 10.5, ink, font_weight="bold")
        lit = add(g, "g", filter=s.paint("bloom"))
        for j in range(12):
            x = 93 + j*6
            if j < track["segments"]:
                rect(lit, x, y-8, 4, 8, ink)
            else:
                rect(g, x, y-8, 4, 8, "#263022", opacity=".72")
        label(g, 176, y, track["title"].upper(), 11, ink, font_weight="bold")
        label(g, 586, y, track["tags"], 9.5, TRACE, text_anchor="end")

    rect(g, REEL_X, REEL_Y, REEL_W, REEL_H, "#090C08", 6, fill_opacity=".30", stroke=BORDER)
    label(g, 68, 441, "CHANNEL", 8.5, "#9A8150")
    for slot in range(1, 6):
        channel(g, slot, False)
    rect(g, 424, 437, 100, 4, "none", 1, stroke=BORDER)
    label(g, 574, 441, "READY", 9.5, SECONDARY, text_anchor="end")
    return s.finish()


def slide(slot, repo, theme):
    # Rasterize the reel and its matching active pip together. The compositor
    # separates them so channel selection is immediate even during blanking.
    s = Instrument(f"ch-{slot:02}-{theme.key}", REEL_W, 180, theme, repo["name"])
    s.root.set("viewBox", f"{REEL_X} {REEL_Y} {REEL_W} 180")
    header = label(s.root, 82, 288, "PINNED REEL", 9.5, "#BA9252")
    add(header, "tspan", fill=AMBER, font_weight="bold").text = f" · CH {slot:02}/05"
    add(header, "tspan", fill=SECONDARY).text = f" · {repo['domain'].upper()}"
    label(s.root, 572, 288, f"{repo['stack']}  ·  {repo['priority']}", 9.5, "#C89B54", text_anchor="end")
    path(s.root, "M82 298H572", stroke="#35412F", opacity=".7")
    label(s.root, 82, 325, repo["name"], 18.5, "#F7C46C", sans=True,
          font_weight="bold", filter=s.paint("bloom"))
    label(s.root, 572, 325, repo["strip"], 9.5, "#BA9252", text_anchor="end")
    schematic(s, 82, 338, 490, 30, repo["nodes"], duplex=repo["bay"] == "A")
    for y, line in zip((389, 407), repo["summary"], strict=True):
        label(s.root, 82, y, line, 11.5, "#E2B870", sans=True)
    channel(s.root, slot, True)
    return s.finish()
