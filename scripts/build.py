"""Rebuild the hardware profile, or compare a fresh render with the published files."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tomllib

from composite import Overlay, encode
import render_mainframe
import render_modules
import render_readme
from theme import THEMES


ROOT = Path(__file__).resolve().parents[1]


def overlays(profile):
    for theme in THEMES:
        yield Overlay(f"rack-00-mainframe-{theme.key}", "mainframe", theme,
                      render_mainframe.render(profile, theme))
        for slot, repo in enumerate(profile["repositories"], 1):
            name = render_modules.stem(slot, repo)
            yield Overlay(f"{name}-{theme.key}", f"bay-{repo['bay'].lower()}", theme,
                          render_modules.render(slot, repo, theme))


def publish(root, generated, check):
    drift = []
    for name, data in generated.items():
        target = root / name
        if target.is_file() and target.read_bytes() == data:
            continue
        if check:
            drift.append(name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    for asset in sorted((root / "assets").glob("*")):
        name = asset.relative_to(root).as_posix()
        if name not in generated:
            drift.append(name)
    return drift


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without changing published files")
    args = parser.parse_args()
    with (ROOT / "profile.toml").open("rb") as source:
        profile = tomllib.load(source)
    with TemporaryDirectory(prefix="jay-profile-") as tmp:
        generated = encode(list(overlays(profile)), ROOT / "hardware", Path(tmp))
    generated["README.md"] = render_readme.render(profile).encode("utf-8")
    drift = publish(ROOT, generated, args.check)
    if drift:
        print("Generated output differs from disk:", *drift, sep="\n  ", file=sys.stderr)
        return 1
    print(f"{'Verified' if args.check else 'Built'} README.md and {len(generated)-1} WebP assets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
