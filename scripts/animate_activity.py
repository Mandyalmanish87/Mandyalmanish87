"""Refresh the public activity cards and add decorative SVG motion."""
from pathlib import Path
import json
import math
import re
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def node(parent, name, **attrs):
    return ET.SubElement(parent, f"{{{NS}}}{name}", attrs)


def animate_card(data, kind, theme):
    root = ET.fromstring(data)
    if root.tag != f"{{{NS}}}svg":
        raise ValueError("Expected an SVG card")
    _, _, width, height = map(float, root.attrib["viewBox"].split())
    # The upstream cards use one-shot CSS entrances. Keep their final state
    # visible even in viewers that do not play SVG animations.
    for element in root.iter():
        style = element.get("style", "")
        if "animation" in style:
            parts = [part for part in style.split(";") if part.strip()
                     and not part.strip().startswith(("animation", "opacity"))]
            element.set("style", ";".join(parts) + ";opacity:1")
    css = node(root, "style")
    css.text = ("* { animation:none !important } .stagger { opacity:1 !important } "
                "@media (prefers-reduced-motion:reduce) { .decoration { display:none } }")
    if kind == "stats":
        match = re.search(r"@keyframes rankAnimation\s*\{.*?\bto\s*\{\s*stroke-dashoffset:\s*([\d.]+)", data.decode("utf-8"), re.S)
        if match:
            for element in root.iter():
                if element.get("class") == "rank-circle":
                    element.set("style", f"stroke-dashoffset:{match.group(1)}")
    defs = node(root, "defs")
    color = "#A4F6B2" if theme == "dark" else "#278443"
    decoration = node(root, "g", **{"class": "decoration", "opacity": ".8"})
    perimeter = 2 * (width - 3 + height - 3 - 60) + 30 * math.pi
    border = node(decoration, "rect", x="1.5", y="1.5", width=str(width-3),
                  height=str(height-3), rx="15", fill="none", stroke=color,
                  **{"stroke-width": "1.5", "stroke-dasharray": f"28 {perimeter-28:.2f}"})
    node(border, "animate", attributeName="stroke-dashoffset", values=f"0;-{perimeter:.2f}",
         dur="9s", repeatCount="indefinite")
    if kind in ("stats", "streak"):
        cx, cy, radius = (380.5, 110.5, 44) if kind == "stats" else (247.5, 71, 45)
        dot = node(decoration, "circle", r="2.5", fill=color)
        path = f"M {cx+radius} {cy} A {radius} {radius} 0 1 1 {cx-radius} {cy} A {radius} {radius} 0 1 1 {cx+radius} {cy}"
        node(dot, "animateMotion", path=path, dur="5s", repeatCount="indefinite")
    else:
        clip = node(defs, "clipPath", id="activityBarClip")
        node(clip, "rect", x="25", y="55", width="250", height="8", rx="4")
        bar = node(decoration, "g", **{"clip-path": "url(#activityBarClip)"})
        shine = node(bar, "rect", x="-5", y="55", width="5", height="8",
                     fill="#FFFFFF", opacity=".65")
        node(shine, "animate", attributeName="x", values="20;280", dur="4s",
             repeatCount="indefinite")
    return ET.tostring(root, encoding="utf-8", xml_declaration=False)


def main():
    sources = json.loads((ROOT / "scripts/activity-sources.json").read_text(encoding="utf-8"))
    cards = {}
    for kind, themes in sources.items():
        for theme, url in themes.items():
            request = urllib.request.Request(url, headers={"User-Agent": "profile-card-refresh"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
            if b"Something went wrong" in data or b"error message" in data:
                raise ValueError(f"Upstream returned an error for {kind}")
            cards[f"activity-{kind}-v17-{theme}.svg"] = animate_card(data, kind, theme)
    # Keep the previous cards intact if any upstream request fails.
    for name, data in cards.items():
        (ROOT / "assets" / name).write_bytes(data)
    print(f"Refreshed {len(cards)} animated cards")


if __name__ == "__main__":
    main()
