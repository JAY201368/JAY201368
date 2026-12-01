"""GitHub profile markup. One broadcast monitor and live surfaces."""

from html import escape


def picture(asset, width, alt):
    base = f"assets/{asset}"
    sources = [
        f'  <source media="(prefers-color-scheme: {mode})" srcset="{base}-{mode}.webp">'
        for mode in ("dark", "light")
    ]
    return "\n".join([
        "<picture>", *sources,
        f'  <img width="{width}" src="{base}-dark.webp" alt="{escape(alt)}">',
        "</picture>",
    ])


def centered(items):
    return '<p align="center">\n' + "\n".join(items) + "\n</p>"


def render(profile):
    identity = profile["identity"]
    focus = ", ".join(f"{i:02} {track['title']}" for i, track in enumerate(profile["tracks"], 1))
    role = identity["role"].replace(" · ", ", ")
    reel = ", ".join(repo["name"] for repo in profile["repositories"])
    hero_alt = (f"{identity['name']} — {role}. {identity['positioning']} "
                f"Focus in descending priority: {focus}. Pinned reel: {reel}.")
    blocks = [centered([picture("tv-monitor", 834, hero_alt)])]
    links = [f'<a href="{escape(surface["url"])}">{escape(surface["label"])} ↗</a>'
             for surface in profile["surfaces"]]
    blocks.append(centered(["<sub>" + " · ".join(["<code>LIVE SURFACES</code>", *links]) + "</sub>"]))
    return "\n\n".join(blocks) + "\n"
