"""Render the terminal footer with softly floating ASCII characters."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import random

ROOT = Path(__file__).resolve().parents[1]
W, H, FRAMES = 1200, 160, 120
fontdir = Path("C:/Windows/Fonts")


def font(size, bold=False):
    paths = [fontdir / ("consolab.ttf" if bold else "consola.ttf"),
             Path("/usr/share/fonts/truetype/dejavu") /
             ("DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf")]
    for path in paths:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


small, medium, title = font(12), font(16), font(24, True)
rng = random.Random(87)
columns = [(x, rng.uniform(0, 240), rng.choice((10, 12, 14)),
            "".join(rng.choice("01ABCDEF<>[]{}+/:") for _ in range(24)))
           for x in list(range(32, 405, 28)) + list(range(805, 1178, 28))]
messages = ("Learning every day", "Building projects", "See you around", "Session complete")

def border_points():
    points = []
    def line(x1, y1, x2, y2):
        steps = max(1, round(math.hypot(x2-x1, y2-y1)))
        points.extend((x1+(x2-x1)*i/steps, y1+(y2-y1)*i/steps) for i in range(steps))
    def arc(cx, cy, start, end):
        steps = 27
        points.extend((cx+17*math.cos(start+(end-start)*i/steps),
                       cy+17*math.sin(start+(end-start)*i/steps)) for i in range(steps))
    line(18,2,1181,2); arc(1181,19,-math.pi/2,0)
    line(1198,19,1198,141); arc(1181,141,0,math.pi/2)
    line(1181,158,18,158); arc(18,141,math.pi/2,math.pi)
    line(1,141,1,19); arc(18,19,math.pi,3*math.pi/2)
    return points

edge = border_points()
for theme in ("dark", "light"):
    bg, border, ink, accent, code = (
        ("#06120A", "#164329", "#D4FCDC", "#55D878", (85, 216, 120))
        if theme == "dark" else
        ("#F5FFF5", "#B9E3C2", "#164D26", "#278443", (39, 132, 67)))
    mask = Image.new("L", (W, H), 255)
    ImageDraw.Draw(mask).rounded_rectangle((1, 1, W-2, H-2), 18, fill=0)
    frames = []
    for i in range(FRAMES):
        phase = 2 * math.pi * i / FRAMES
        im = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(im, "RGBA")
        for x, offset, size, chars in columns:
            y0 = (offset - i * 240 / FRAMES) % 240 - 65
            drift = 5 * math.sin(phase + x * .03)
            for j in range(6):
                y = y0 + j * 15
                if 8 < y < 145:
                    opacity = int((42 + j * 12) * (.8 if theme == "light" else 1))
                    d.text((x + drift, y), chars[j], font=small, fill=(*code, opacity))
        d.rounded_rectangle((1, 1, W-2, H-2), 18, outline=border, width=2)
        start = round(i * len(edge) / FRAMES)
        glint = [edge[(start+j) % len(edge)] for j in range(55)]
        d.line(glint, fill=accent, width=2)
        d.text((W/2, 42), "Thanks for stopping by", font=title, fill=ink, anchor="mm")
        d.text((W/2, 77), "PROFILE SESSION", font=small, fill=accent, anchor="mm")
        message = messages[(i // 30) % len(messages)]
        d.text((W/2, 111), "> " + message, font=medium, fill=ink, anchor="mm")
        frames.append(im)
    sample = Image.new("RGB", (W, H*4))
    for j, i in enumerate((0, 30, 60, 90)):
        sample.paste(frames[i], (0, j*H))
    palette = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    pal = palette.getpalette()
    pal = (pal + [0] * 768)[:768]
    indexed = []
    for frame in frames:
        item = frame.quantize(palette=palette, dither=Image.Dither.NONE)
        item.putpalette(pal)
        item.paste(255, mask=mask)
        indexed.append(item)
    out = ROOT / "assets" / f"footer-v22-{theme}.gif"
    indexed[0].save(out, save_all=True, append_images=indexed[1:], duration=50,
                    loop=0, transparency=255, disposal=1, optimize=False)
    with Image.open(out) as check:
        assert check.n_frames >= 100
    print(out.name)
