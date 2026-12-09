"""Draw original local film artwork. No poster downloads or network access."""
from pathlib import Path
import math
import random
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from src.data_loader import ROOT

OUT = ROOT / "assets/images"
PALETTES = {
    "orbit": ("241836","e18764","ffd797"), "city": ("0d2740","38848d","f79862"),
    "sunset": ("391d3a","db6352","ffd890"), "forest": ("0c3338","568575","efe4ac"),
    "dunes": ("38273d","c77b55","fae0a0"), "midnight": ("161d42","766da6","c0bce6"),
    "ocean": ("132f44","5b929c","f1cfa7"), "alpine": ("222840","978c93","f2d3b2")}


def rgb(s):
    return tuple(bytes.fromhex(s))


def painting(kind, seed, w=840, h=450):
    rng = random.Random(seed)
    dark, mid, light = map(rgb, PALETTES[kind])
    x = np.linspace(0, 1, w)[None, :]
    y = np.linspace(0, 1, h)[:, None]
    t = np.clip(y * .85 + .26 * x, 0, 1)[:, :, None]
    array = np.array(dark) * (1 - t) + np.array(mid) * t
    img = Image.fromarray(array.astype("uint8"))
    d = ImageDraw.Draw(img)
    for i in range(95):
        sx, sy = rng.randrange(w), rng.randrange(int(h*.65))
        c = tuple(int(.52*a+.48*b) for a,b in zip(img.getpixel((sx,sy)),light))
        d.ellipse((sx,sy,sx+rng.choice([1,2]),sy+1),fill=c)
    cx, cy = int(w*(.69 + rng.random()*.09)), int(h*.38)
    radius = int(h*(.32 if kind in ("orbit","sunset") else .18))
    d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=light)
    if kind in ("orbit","sunset","dunes"):
        for i in range(9):
            yy = cy + int((i+1)*radius/10)
            half = int(math.sqrt(max(0,radius**2-(yy-cy)**2)))
            d.rectangle((cx-half,yy,cx+half,yy+1+i//3),fill=mid)
    for layer in range(4):
        col = tuple(int((1-layer/4)*a*.78 + (layer/4)*b*.65) for a,b in zip(mid,dark))
        points = []
        for i in range(17):
            px = i*w/16
            height = .57 + layer*.095 + .08*math.sin(i*.67+seed+layer)
            if kind in ("alpine","orbit","midnight","sunset","forest"):
                height += rng.uniform(-.12,.07)
            if kind == "ocean":
                height = .6+layer*.105+.02*math.sin(i*.8+layer)
            points.append((px,h*height))
        d.polygon([(0,h),*points,(w,h)], fill=col)
        if kind == "city":
            for xx in range(-15,w,22+layer*3):
                yy = int(h*(.58+layer*.1))-rng.randrange(8,72)
                ww = rng.randrange(12,30)
                d.rectangle((xx,yy,xx+ww,h),fill=col)
                for wy in range(yy+5, min(h,yy+80),9):
                    for wx in range(xx+3,xx+ww-2,6):
                        if rng.random()<.18:
                            d.rectangle((wx,wy,wx+1,wy+2),fill=light)
        if kind == "forest":
            for xx in range(0,w,8):
                yy = int(np.interp(xx,*zip(*points)))
                size = rng.randint(8,28)
                d.polygon([(xx-size/4,yy+3),(xx,yy-size),(xx+size/4,yy+3)],fill=col)
    # Grain and edge falloff give each print a physical texture.
    arr = np.asarray(img, dtype=float)
    noise = np.random.default_rng(seed).normal(0, 3.8, (h,w,1))
    vignette = 1 - .17*((x-.55)**2 + (y-.4)**2)
    return Image.fromarray(np.clip(arr*vignette[:,:,None]+noise,0,255).astype("uint8"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for i, kind in enumerate(PALETTES):
        painting(kind, 14+i).save(OUT/f"{kind}.jpg",quality=91)
    # View from the back of a cinema, with warm aisle lights and rows of upholstered seats.
    w,h=1600,560
    hall=Image.new("RGB",(w,h),"#17101c")
    d=ImageDraw.Draw(hall)
    d.polygon([(400,0),(w,0),(w,440),(480,485)],fill="#37202a")
    for i in range(8):
        x=500+i*160
        d.polygon([(x,0),(x+17,0),(x+35,425),(x+22,425)],fill="#4c3035")
    screen=painting("orbit",87,855,335)
    hall.paste(screen,(672,34))
    d=ImageDraw.Draw(hall)
    d.rectangle((665,28,1534,376),outline="#bc8363",width=3)
    for row in range(5):
        baseline=365+row*38
        sw=55+row*10
        for i in range(-1,w//sw+2):
            x=i*(sw+3)+(row%2)*sw//2
            y=baseline+int(9*math.cos(i/4))
            d.rounded_rectangle((x,y,x+sw,y+40+row*7),radius=12+row,fill=(81-row*10,39-row*5,49-row*5),outline=(110-row*12,57-row*8,63-row*8),width=2)
    hall.save(OUT/"theatre.jpg",quality=94)


if __name__=="__main__":
    main()

