"""GitHub profile markup. Keep adjacent linked pictures in normal inline flow."""

from html import escape
from urllib.parse import quote

from render_modules import stem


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


def cell(value):
    return escape(value, quote=False).replace("|", r"\|")


def render(profile):
    identity = profile["identity"]
    focus = ", ".join(f"{i:02} {track['title']}" for i, track in enumerate(profile["tracks"], 1))
    role = identity["role"].replace(" · ", ", ")
    hero_alt = f"{identity['name']} — {role}. Focus in descending priority: {focus}."
    blocks = [centered([picture("rack-00-mainframe", 834, hero_alt)])]
    repos = profile["repositories"]
    for bay, width in (("A", 414), ("B", 274)):
        cards = []
        for slot, repo in enumerate(repos, 1):
            if repo["bay"] != bay:
                continue
            url = f"https://github.com/{quote(identity['account'], safe='')}/{quote(repo['name'], safe='')}"
            alt = f"Slot {slot:02} — {repo['name']}. {' '.join(repo['summary'])}"
            cards.append(f'<a href="{url}">{picture(stem(slot, repo), width, alt)}</a>')
        blocks.append(centered(cards))
    links = [f'<a href="{escape(surface["url"])}">{escape(surface["label"])} ↗</a>'
             for surface in profile["surfaces"]]
    blocks.append(centered(["<sub>" + " · ".join(["<code>LIVE SURFACES</code>", *links]) + "</sub>"]))
    table = ["| System | Domain | Core Boundary &amp; Mechanism | Interface Craft |",
             "| --- | --- | --- | --- |"]
    for repo in repos:
        table.append("| " + " | ".join(cell(repo[k]) for k in ("name", "domain", "mechanism", "craft")) + " |")
    blocks.append("<details>\n<summary><strong>Architecture Notes</strong> — boundaries, "
                  "mechanisms &amp; interface craft</summary>\n\n" + "\n".join(table) + "\n\n</details>")
    bullets = [f"- **{cell(p['title'])}** — {cell(p['body'])}" for p in profile["principles"]]
    blocks.append("<details>\n<summary><strong>Engineering &amp; Design Stance</strong> — four "
                  "operating principles</summary>\n\n" + "\n".join(bullets)
                  + "\n\nStatic profile generated deterministically from `profile.toml` and the static hardware shells in `hardware/` "
                    "— zero external runtime dependencies.\n\n</details>")
    return "\n\n".join(blocks) + "\n"
