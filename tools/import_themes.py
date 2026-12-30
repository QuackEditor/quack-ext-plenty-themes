"""Rebuild Quack's palettes and credits from a checkout of stagas/plenty-themes."""

from colorsys import rgb_to_hsv
from functools import cache
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


# Keep the keys from the source index. Only the picker uses these labels.
DISPLAY_NAMES = {
    "BlueBerryPie": "Blueberry Pie",
    "BlulocoZshLight": "Bluloco Zsh Light",
    "C64": "Commodore 64",
    "CloneofUbuntu": "Clone of Ubuntu",
    "Cobalt2": "Cobalt 2",
    "Colorcli": "Color CLI",
    "DeHydration": "Dehydration",
    "FirefoxDev": "Firefox Developer Edition",
    "Foxnightly": "Firefox Nightly",
    "FrontEndDelight": "Frontend Delight",
    "Github": "GitHub",
    "Hopscotch.256": "Hopscotch 256",
    "ibm3270": "IBM 3270",
    "IBM3270(HighContrast)": "IBM 3270 (High Contrast)",
    "idea": "IntelliJ IDEA",
    "JetBrains Darcula": "JetBrains Darcula",
    "N0tch2k": "N0tch2k",
    "PaleNightHC": "Palenight High Contrast",
    "Paraiso Dark": "Paraíso Dark",
    "Parasio Dark": "Paraíso Dark (Gogh)",
    "PaulMillr": "Paul Millr",
    "PowerShell": "PowerShell",
    "purplepeter": "Purple Peter",
    "Rose Pine": "Rosé Pine",
    "Solarized Dark - Patched": "Solarized Dark (Patched)",
    "Spiderman": "Spider-Man",
    "sweet-eliverlara": "Sweet (EliverLara)",
    "synthwave": "SynthWave",
    "synthwave-everything": "SynthWave Everything",
    "VSCodeDark+": "Visual Studio Code Dark+",
    "VSCodeLight+": "Visual Studio Code Light+",
}


def display_name(name):
    if name in DISPLAY_NAMES:
        return DISPLAY_NAMES[name]
    words = re.sub(r"(?<=[a-z])(?=[A-Z])|[-_]", " ", name).split()
    if words[0] == "Builtin":
        words[0] = "Built-in"
    elif words[0] == "mono":
        words[0] = "Monochrome"
    return " ".join(w.lower() if w.lower() in {"of", "the", "in", "and"} and i
                    else w if w in ("v1", "v2") else w[0].upper() + w[1:]
                    for i, w in enumerate(words))


def rgb(value):
    return tuple(bytes.fromhex(value.removeprefix("#")))


def mix(a, b, weight):
    return tuple(round(x + (y - x) * weight) for x, y in zip(a, b))


@cache
def luminance(color):
    def linear(channel):
        c = channel / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    r, g, b = map(linear, color)
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + .05) / (low + .05)


def adjust(start, end, surface, target):
    """Make the smallest correction along the blend that reaches the target."""
    if contrast(start, surface) >= target:
        return start
    low, high = 0, 1
    for _ in range(12):
        mid = (low + high) / 2
        if contrast(mix(start, end, mid), surface) >= target:
            high = mid
        else:
            low = mid
    return mix(start, end, high)


def hue_distance(a, b):
    delta = abs(rgb_to_hsv(*a)[0] - rgb_to_hsv(*b)[0])
    return min(delta, 1 - delta)


def palette(source):
    bg = rgb(source["background"])
    dark = contrast(bg, WHITE) > contrast(bg, BLACK)
    ink = WHITE if dark else BLACK
    fg = adjust(rgb(source["foreground"]), ink, bg, 6)

    line = adjust(bg, fg, bg, 1.085)
    minimum = contrast(line, bg) * 4.5

    def accent(name):
        # Some terminal schemes use the bright slots for unrelated colors.
        normal = rgb(source[name])
        bright = rgb(source["bright" + name.title()])
        if (contrast(normal, bg) < minimum and hue_distance(normal, bright) < .09
                and contrast(bright, bg) > contrast(normal, bg)):
            normal = bright
        return adjust(normal, ink, bg, minimum)

    blue, teal, purple, green, gold, red = map(accent, ("blue", "cyan", "purple", "green", "yellow", "red"))

    def fill(tint, ratio):
        # Limit the strength of the highlight so code stays readable over it.
        if contrast(tint, bg) < ratio or (luminance(tint) < luminance(bg)) == dark:
            tint = mix(tint, fg, .55)
        return adjust(bg, tint, bg, min(ratio, contrast(fg, bg) / 4.62))

    # Terminal selections can invert the text. Quack keeps syntax colors.
    selection = rgb(source["selectionBackground"]) if "selectionBackground" in source else blue
    selection = fill(selection, 1.48)

    def marker(color, standard):
        # Keep changes distinct, even for the monochrome terminal themes.
        if hue_distance(color, standard) > .10 or rgb_to_hsv(*color)[1] < .15:
            color = mix(color, standard, .75)
        return adjust(color, ink, bg, 4.5)

    pane = mix(bg, BLACK, .14 if dark else .04)
    top = mix(bg, BLACK, .24 if dark else .07)
    if contrast(pane, bg) < 1.02:
        # A black editor still needs a distinct sidebar and tab strip.
        pane = mix(bg, fg, .055)
        top = mix(bg, fg, .03)
    neutral = mix(fg, rgb(source["brightBlack"]), .25)
    colors = dict(
        bg=bg, pane=pane, top=top, border=fill(fg, 1.32),
        hover=fill(fg, 1.14), active=fill(blue, 1.26), lineBG=line,
        selection=selection, fg=fg, dim=adjust(bg, fg, bg, 5.15),
        muted=adjust(bg, mix(fg, neutral, .5), bg, 4.5), blue=blue, teal=teal, purple=purple,
        green=green, gold=gold, red=red, function=blue, match=fill(gold, 1.55),
        thumb=adjust(bg, neutral, bg, 2.15), searchHit=gold, gitNew=marker(green, rgb("#53c483")),
        gitChanged=marker(gold, rgb("#e6a446")), incoming=marker(blue, rgb("#579bf5")),
    )
    for role in ("fg", "dim", "muted", "blue", "teal", "purple", "green", "gold", "red",
                 "function", "searchHit", "gitNew", "gitChanged", "incoming"):
        if contrast(colors[role], bg) < 4.5:
            raise ValueError(f"{source['name']}: low {role} contrast")
    for role in ("pane", "top", "lineBG", "match", "selection", "active", "hover"):
        if contrast(colors[role], fg) < 4.5:
            raise ValueError(f"{source['name']}: low text contrast on {role}")
    return {"name": display_name(source["name"]), "base": "Quack" if dark else "Daylight",
            "colors": {k: "#" + bytes(v).hex() for k, v in colors.items()}}


def main(folder):
    names = json.loads((folder / "themes/_names.json").read_text())
    sources = json.loads((folder / "themes/_all.json").read_text())
    themes = {}
    credits = ["# Theme credits", "", "Display names, original names and credits from [Plenty Themes](https://github.com/stagas/plenty-themes).",
               "A dash means the source lists no individual credit.",
               "Themes without an original name were made for Quack.", "",
               "| Quack | Original | Credits |", "| --- | --- | --- |"]
    for slug, source in zip(names, sources, strict=True):
        if source != json.loads((folder / "themes" / f"{slug}.json").read_text()):
            raise ValueError(f"{slug} differs from the aggregate")
        # A Quack theme key must start with a lowercase letter.
        key = "t-" + slug if slug[0].isdigit() else slug
        if key in themes:
            raise ValueError(f"duplicate key: {key}")
        themes[key] = palette(source)
        authors = source.get("meta", {}).get("credits") or []
        links = ", ".join(f"[{c['name']}]({c['link']})" for c in authors)
        credits.append(f"| {themes[key]['name']} | {source['name']} | {links or '—'} |")

    # These palettes are written for Quack. They need no conversion.
    for key, theme in json.loads((ROOT / "tools/retro_themes.json").read_text()).items():
        if key in themes:
            raise ValueError(f"duplicate key: {key}")
        themes[key] = theme
        credits.append(f"| {theme['name']} | — | [go-while](https://github.com/go-while) |")

    if len({theme["name"].casefold() for theme in themes.values()}) != len(themes):
        raise ValueError("two themes have the same display name")
    path = ROOT / "quack.json"
    manifest = json.loads(path.read_text())
    manifest["themes"] = themes
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    (ROOT / "CREDITS.md").write_text("\n".join(credits) + "\n")
    light = sum(t["base"] == "Daylight" for t in themes.values())
    print(f"{len(themes)} themes ({light} light, {len(themes) - light} dark)")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
