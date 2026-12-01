"""Printed cartridge labels and glass schematics for both bay sizes."""

from svg_primitives import Instrument, add, schematic, silkscreen


def stem(slot, repo):
    return f"slot-{slot:02}-{repo['slug']}"


def render(slot, repo, theme):
    large = repo["bay"] == "A"
    w, h, inset = (414, 174, 26) if large else (274, 186, 22)
    right = w-inset
    title = f"Slot {slot:02} — {repo['name']} — {' '.join(repo['summary'])}"
    s = Instrument(f"{stem(slot, repo)}-{theme.key}", w, h, theme, title)
    header_y = 26 if large else 25
    header = silkscreen(s, inset, header_y, f"SLOT {slot:02}", 9.5 if large else 9,
                        theme.accent, font_weight="bold")
    add(header, "tspan", fill=theme.secondary.color).text = f" · {repo['domain'].upper()}"
    silkscreen(s, right, header_y, repo["stack"], 9.5 if large else 8.5, theme.muted,
               text_anchor="end")
    title_y = 51 if large else 49
    silkscreen(s, inset, title_y, repo["name"], 17 if large else 16, theme.primary,
               sans=True, font_weight="bold")
    silkscreen(s, right, title_y, "REPO ↗", 9.5 if large else 8.5,
               theme.secondary, text_anchor="end")
    schematic(s, inset, 64 if large else 61, w-2*inset, 32 if large else 30,
              repo["nodes"], duplex=large)

    y = 117 if large else 111
    for i, line in enumerate(repo["summary"]):
        silkscreen(s, inset, y+i*(17 if large else 16), line, 11.5 if large else 11,
                   theme.secondary, sans=True)
    strip_y = 160 if large else 172.5
    silkscreen(s, inset, strip_y, repo["strip"], 9 if large else 8.5, theme.muted)
    silkscreen(s, right, strip_y, repo["priority"], 9 if large else 8.5, theme.accent,
               text_anchor="end", font_weight="bold")
    return s.finish()
