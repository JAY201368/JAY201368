"""Ink on each metal finish and phosphor colors shared by both displays."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ink:
    color: str
    opacity: float


@dataclass(frozen=True)
class Theme:
    key: str
    canvas: tuple[int, int, int]
    primary: Ink
    secondary: Ink
    muted: Ink
    accent: Ink


DARK = Theme("dark", (13, 17, 23), Ink("#E8EEF5", .90), Ink("#A8B3BF", .88),
             Ink("#838F9B", .85), Ink("#F5BC62", .92))
LIGHT = Theme("light", (255, 255, 255), Ink("#1B1F24", .90), Ink("#40474F", .90),
              Ink("#5A626B", .88), Ink("#AC3B1E", .92))
THEMES = (DARK, LIGHT)

AMBER = "#F5BC62"
SECONDARY = "#E2AD58"
TRACE = "#BC9457"
PRIORITIES = ("#F5BC62", "#E3AA54", "#CFA056", "#BA9051")
