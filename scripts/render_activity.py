"""Render the public activity snapshots as visibly animated GIF cards."""
from pathlib import Path
import math
import re
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont, ImageColor

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
NS = "{http://www.w3.org/2000/svg}"
N = 24


def font(size, bold=False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold else
        ["C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


F = {size: font(size) for size in (12, 14, 15, 16, 17, 18, 20, 22, 24)}
B = {size: font(size, True) for size in (16, 18, 20, 22, 24, 28, 34, 42)}


def texts(root):
    return [(e.get("data-testid"), "".join(e.itertext()).strip())
            for e in root.iter(NS + "text")]


def snapshot(kind, theme):
    return ET.parse(ASSETS / f"activity-{kind}-v17-{theme}.svg").getroot()


def colors(theme):
    return (("#06120A", "#0C2313", "#164329", "#D4FCDC", "#8BCB98", "#55D878", "#A4F6B2")
            if theme == "dark" else
            ("#F5FFF5", "#E6F8E8", "#B9E3C2", "#164D26", "#387647", "#278443", "#469556"))


def mix(a, b, t):
    a, b = ImageColor.getrgb(a), ImageColor.getrgb(b)
    return tuple(round(x + (y-x)*t) for x, y in zip(a, b))


def base(size, theme, title):
    bg, panel, line, ink, muted, accent, hot = colors(theme)
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, size[0]-2, size[1]-2), 18, fill=bg, outline=line, width=2)
    d.text((25, 18), title, font=B[22], fill=ink)
    d.line((25, 53, size[0]-25, 53), fill=line, width=1)
    return im, d


def icon(d, kind, x, y, color, phase):
    # Small animated, recognizable symbols for each metric.
    # Keep symbols steady while the row highlight moves.
    if kind == 0:
        pts = [(x+8+(8 if i%2 == 0 else 3.5)*math.sin(i*math.pi/5),
                y+8-(8 if i%2 == 0 else 3.5)*math.cos(i*math.pi/5)) for i in range(10)]
        d.line(pts+[pts[0]], fill=color, width=2, joint="curve")
    elif kind == 1:
        d.ellipse((x+1,y+1,x+15,y+15), outline=color, width=2)
        d.line((x+8,y+4,x+8,y+8,x+12,y+10), fill=color, width=2)
    elif kind in (2, 4):
        d.line((x+4,y+3,x+4,y+13), fill=color, width=2)
        d.line((x+4,y+8,x+12,y+5), fill=color, width=2)
        for a,b in ((4,3),(4,13),(12,5)):
            d.ellipse((x+a-2,y+b-2,x+a+2,y+b+2), fill=color)
    else:
        d.ellipse((x+1,y+1,x+15,y+15), outline=color, width=2)
        d.line((x+8,y+4,x+8,y+9), fill=color, width=2)
        d.point((x+8,y+12), fill=color)


def stats(root, theme, frame):
    bg,panel,line,ink,muted,accent,hot = colors(theme)
    im,d = base((600, 260), theme, "GitHub activity")
    items = texts(root)
    values = {key: value for key,value in items if key}
    labels = [("Stars earned", "stars"), ("Commits · last year", "commits"),
              ("Pull requests", "prs"), ("Issues", "issues"),
              ("Contributed · last year", "contribs")]
    t = frame/N * 2*math.pi
    position = frame / 8
    for i,(label,key) in enumerate(labels):
        y = 64+i*36
        distance = abs(((position-i+2.5)%5)-2.5)
        strength = (1+math.cos(math.pi*min(1,distance))) / 2
        d.rounded_rectangle((20,y,383,y+31), 7,
                            fill=mix(bg,accent,.04+.15*strength))
        icon(d,i,29,y+7,mix(accent,hot,strength),t*2+i)
        d.text((55,y+5),label,font=F[17],fill=ink)
        value=values.get(key,"—")
        d.text((371,y+4),value,font=B[18],fill=mix(ink,hot,strength),anchor="ra")
        if strength > .08:
            width = round(340*strength)
            d.line((24,y+29,24+width,y+29),fill=mix(line,accent,strength),width=2)
    cx,cy,r = 490,137,48
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=line,width=7)
    rank = values.get("level-rank-icon","—")
    source = ET.tostring(root,encoding="unicode")
    match = re.search(r"stroke-dashoffset[:=]([\d.]+)", source)
    fraction = max(0,min(1,1-float(match.group(1))/251.327)) if match else 0
    reveal = 1
    if fraction:
        d.arc((cx-r,cy-r,cx+r,cy+r),-90,-90+360*fraction*reveal,fill=accent,width=7)
    for j in range(12):
        a = t + j*2*math.pi/12
        c = hot if j < 2 else line
        d.line((cx+57*math.cos(a),cy+57*math.sin(a),cx+61*math.cos(a),cy+61*math.sin(a)),fill=c,width=2)
    for j in range(5):
        a=t-j*.045
        rr=53
        x,y=cx+rr*math.cos(a),cy+rr*math.sin(a)
        radius=max(1,3-j//6)
        d.ellipse((x-radius,y-radius,x+radius,y+radius),
                  fill=mix(line,hot,1-j/6))
    d.text((cx,cy),rank,font=B[34],fill=ink,anchor="mm")
    d.text((cx,214),"Rank",font=F[16],fill=muted,anchor="mm")
    return im


def langs(root, theme, frame):
    bg,panel,line,ink,muted,accent,hot = colors(theme)
    im,d = base((600,260),theme,"Most Used Languages")
    names = []
    for key,value in texts(root):
        if key == "lang-name":
            m = re.fullmatch(r"(.+?)\s+([\d.]+)%",value)
            if m: names.append((m.group(1),float(m.group(2))))
    bars = [e.get("fill",accent) for e in root.iter(NS+"rect")
            if e.get("data-testid") == "lang-progress"]
    d.rounded_rectangle((25,72,575,91),9,fill=line)
    reveal = 1
    x = 25
    for i,(name,pct) in enumerate(names):
        end = x + 550*pct/100
        right = min(end,25+550*reveal)
        if right > x:
            d.rectangle((round(x),74,round(right),89),fill=bars[i] if i < len(bars) else accent)
        x = end
    # A broad moving reflection stays inside the proportional bar.
    shine = 25 + int((1-math.cos(frame/40*2*math.pi))/2*550)
    if reveal == 1:
        for dx in range(-7,8):
            xx=shine+dx
            if 26 <= xx <= 574:
                d.line((xx,75,xx,88),fill=mix(accent,hot,1-abs(dx)/8),width=1)
    for i,(name,pct) in enumerate(names[:6]):
        col,row = i//3,i%3
        x,y = 28+col*285,118+row*40
        distance = abs(((frame*6/40-i+3)%6)-3)
        pulse = (1+math.cos(math.pi*min(1,distance))) / 2
        c = bars[i] if i < len(bars) else accent
        if pulse > .15:
            d.rounded_rectangle((x-11,y-15,x+260,y+16),6,
                                fill=mix(bg,accent,.12*pulse))
        r = 5+round(pulse*2)
        d.ellipse((x-r,y-r,x+r,y+r),fill=c)
        d.text((x+16,y-11),f"{name}  {pct:g}%",font=F[17],fill=ink)
        if pulse > .08:
            d.line((x+16,y+12,x+16+int(65*pulse),y+12),
                   fill=mix(line,accent,pulse),width=2)
    return im


def streak(root, theme, frame):
    bg,panel,line,ink,muted,accent,hot = colors(theme)
    im = Image.new("RGB",(760,260),bg)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,758,258),18,fill=bg,outline=line,width=2)
    all_text = [value for _,value in texts(root)]
    def group(label):
        i = all_text.index(label)
        return all_text[i-1], all_text[i+1]
    groups = [group("Total Contributions"),group("Current Streak"),group("Longest Streak")]
    d.line((250,26,250,233),fill=line,width=1)
    d.line((510,26,510,233),fill=line,width=1)
    t = frame/N*2*math.pi
    for i,(value,date) in enumerate(groups):
        cx = (125,380,635)[i]
        if i == 1:
            r=48; cy=99
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=line,width=6)
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=accent,width=6)
            d.text((cx,cy),value,font=B[34],fill=ink,anchor="mm")
        else:
            d.text((cx,99),value,font=B[42],fill=ink,anchor="mm")
            for j in range(9):
                x=cx-32+j*8
                h=3+round(4*(1+math.sin(t*2+j*.65))/2)
                d.line((x,140-h,x,140),fill=accent if j == frame%9 else line,width=3)
        d.text((cx,174),("Total Contributions","Current Streak","Longest Streak")[i],
               font=B[18],fill=ink,anchor="mm")
        d.text((cx,208),date,font=F[15],fill=muted,anchor="mm")
    return im


for theme in ("dark","light"):
    for kind,render in (("stats",stats),("langs",langs),("streak",streak)):
        root=snapshot(kind,theme)
        if kind == "streak":
            render(root,theme,0).save(ASSETS/f"activity-streak-v20-{theme}.png",optimize=True)
            continue
        frames=[render(root,theme,i*40/N) for i in range(N)]
        sample=Image.new("RGB",(frames[0].width,frames[0].height*4))
        for j,i in enumerate((0,5,12,18)):
            sample.paste(frames[i],(0,j*frames[i].height))
        palette=sample.quantize(colors=192,method=Image.Quantize.MEDIANCUT)
        indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
        out=ASSETS/f"activity-{kind}-v20-{theme}.gif"
        indexed[0].save(out,save_all=True,append_images=indexed[1:],duration=160,
                        loop=0,optimize=True,disposal=1)
        with Image.open(out) as check:
            if check.n_frames < 12:
                raise ValueError(f"Insufficient animation frames: {out}")
        print(out.name)
