"""Render the public activity snapshots as visibly animated GIF cards."""
from pathlib import Path
import math
import re
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont, ImageColor

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
NS = "{http://www.w3.org/2000/svg}"
N = 40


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


def count_up(value, frame, delay=0):
    """Briefly count to the real value, then hold it for the rest of the loop."""
    try:
        number = int(value.replace(",", ""))
    except ValueError:
        return value
    progress = max(0, min(1, (frame-delay)/9))
    return f"{round(number * (1-(1-progress)**3)):,}"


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
    y += round(2 * math.sin(phase))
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
    active = (frame//8) % 5
    for i,(label,key) in enumerate(labels):
        y = 64+i*36
        strength = max(0, 1-abs(((frame/8-i+2.5)%5)-2.5)*1.8)
        d.rounded_rectangle((20,y,383,y+31), 7,
                            fill=mix(bg,accent,.04+.22*strength))
        icon(d,i,29,y+7,hot if i == active else accent,t*2+i)
        d.text((55,y+5),label,font=F[17],fill=ink)
        value=count_up(values.get(key,"—"),frame,i)
        d.text((371,y+4),value,font=B[18],fill=hot if i == active else ink,anchor="ra")
        if i == active:
            x = 22 + int((frame%8)/7*358)
            d.line((max(21,x-35),y+29,min(x+12,382),y+29),fill=accent,width=3)
            d.ellipse((x-2,y+26,x+3,y+31),fill=hot)
    cx,cy,r = 490,137,48
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=line,width=7)
    rank = values.get("level-rank-icon","—")
    source = ET.tostring(root,encoding="unicode")
    match = re.search(r"stroke-dashoffset[:=]([\d.]+)", source)
    fraction = max(0,min(1,1-float(match.group(1))/251.327)) if match else 0
    reveal = min(1,frame/8)
    if fraction:
        d.arc((cx-r,cy-r,cx+r,cy+r),-90,-90+360*fraction*reveal,fill=accent,width=7)
    for j in range(12):
        a = t + j*2*math.pi/12
        c = hot if j < 2 else line
        d.line((cx+57*math.cos(a),cy+57*math.sin(a),cx+61*math.cos(a),cy+61*math.sin(a)),fill=c,width=2)
    for j in range(16):
        a=t*2-j*.035
        rr=53
        x,y=cx+rr*math.cos(a),cy+rr*math.sin(a)
        radius=max(1,3-j//6)
        d.ellipse((x-radius,y-radius,x+radius,y+radius),
                  fill=mix(line,hot,1-j/17))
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
    reveal = min(1,(frame+1)/9)
    x = 25
    for i,(name,pct) in enumerate(names):
        end = x + 550*pct/100
        right = min(end,25+550*reveal)
        if right > x:
            d.rectangle((round(x),74,round(right),89),fill=bars[i] if i < len(bars) else accent)
        x = end
    # A broad moving reflection stays inside the proportional bar.
    shine = 25 + int((frame%20)/19*550)
    if reveal == 1:
        for dx in range(-7,8):
            xx=shine+dx
            if 26 <= xx <= 574:
                d.line((xx,75,xx,88),fill=mix(accent,hot,1-abs(dx)/8),width=1)
    for i,(name,pct) in enumerate(names[:6]):
        col,row = i//3,i%3
        x,y = 28+col*285,118+row*40
        pulse = max(0,math.cos((frame/5-i)*math.pi/3))
        c = bars[i] if i < len(bars) else accent
        if pulse > .15:
            d.rounded_rectangle((x-11,y-15,x+260,y+16),6,
                                fill=mix(bg,accent,.16*pulse))
        r = 5+round(pulse*2)
        d.ellipse((x-r,y-r,x+r,y+r),fill=c)
        d.text((x+16,y-11),f"{name}  {pct:g}%",font=F[17],fill=ink)
        if pulse > .65:
            d.line((x+16,y+12,x+int(30+65*pulse),y+12),fill=accent,width=2)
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
            d.arc((cx-r,cy-r,cx+r,cy+r),-90,-90+360*min(1,(frame+1)/8),fill=accent,width=6)
            for j in range(8):
                a=t*2+j*math.pi/4
                x,y=cx+56*math.cos(a),cy+56*math.sin(a)
                d.ellipse((x-2,y-2,x+2,y+2),fill=hot if j == 0 else line)
            # Flame silhouette changes every frame.
            tip=22+round(5*math.sin(t*4))
            sway=round(4*math.sin(t*3))
            d.polygon([(cx+sway,tip),(cx+9,34),(cx+11,40),(cx+7,46),
                       (cx,49),(cx-9,44),(cx-10,37),(cx-5,30)],fill=accent)
            d.polygon([(cx+1,32),(cx+6,39),(cx+4,45),(cx,47),(cx-5,41)],fill=hot)
            for j in range(8):
                y=32-((frame*2+j*7)%19)
                x=cx+round(8*math.sin(t*3+j*2))
                d.ellipse((x-1,y-1,x+1,y+1),fill=hot)
            d.text((cx,cy),count_up(value,frame,2),font=B[34],fill=ink,anchor="mm")
        else:
            d.text((cx,99),count_up(value,frame,i),font=B[42],fill=ink,anchor="mm")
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
        frames=[render(root,theme,i) for i in range(N)]
        sample=Image.new("RGB",(frames[0].width,frames[0].height*4))
        for j,i in enumerate((0,9,20,30)):
            sample.paste(frames[i],(0,j*frames[i].height))
        palette=sample.quantize(colors=192,method=Image.Quantize.MEDIANCUT)
        indexed=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
        out=ASSETS/f"activity-{kind}-v19-{theme}.gif"
        indexed[0].save(out,save_all=True,append_images=indexed[1:],duration=100,
                        loop=0,optimize=True,disposal=1)
        with Image.open(out) as check:
            if check.n_frames < 20:
                raise ValueError(f"Insufficient animation frames: {out}")
        print(out.name)
