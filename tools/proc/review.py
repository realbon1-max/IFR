# 手順の線（緯度経度）を、チャート画像と並べた確認用の画像にする
import sys, json, math
from PIL import Image, ImageDraw, ImageFont

FONT = None
for f in ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']:
    try:
        FONT = ImageFont.truetype(f, 15); break
    except Exception:
        pass
COL = {'m': (0, 120, 60), 't': (40, 90, 200), 'x': (200, 40, 40), 'h': (120, 60, 160), 'c': (150, 150, 150)}


def plot(G, W=900, H=1200, extra=None):
    pts = [p for _, L in G['L'] for p in L] + [[f[1], f[2]] for f in G['F']]
    if extra:
        pts += [p for p in extra]
    la0, la1 = min(p[0] for p in pts), max(p[0] for p in pts)
    lo0, lo1 = min(p[1] for p in pts), max(p[1] for p in pts)
    k = math.cos((la0 + la1) / 2 * math.pi / 180)
    sx = (W - 120) / max(1e-6, (lo1 - lo0) * k)
    sy = (H - 120) / max(1e-6, (la1 - la0))
    s = min(sx, sy)
    cx, cy = (lo0 + lo1) / 2, (la0 + la1) / 2
    P = lambda p: (W / 2 + (p[1] - cx) * k * s, H / 2 - (p[0] - cy) * s)
    im = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(im)
    # 1NM の目盛り
    nm = s / 60
    for st, L in G['L']:
        xy = [P(p) for p in L]
        if len(xy) > 1:
            d.line(xy, fill=COL.get(st, (0, 0, 0)), width=3 if st in 'mt' else 2)
    for f in G['F']:
        x, y = P([f[1], f[2]])
        d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=(0, 0, 0), width=2)
        d.text((x + 8, y - 8), f[0] + (' ' + f[3] if f[3] else ''), fill=(0, 0, 0), font=FONT)
    d.line([(20, H - 30), (20 + nm * 5, H - 30)], fill=(0, 0, 0), width=3)
    d.text((20, H - 55), '5 NM', fill=(0, 0, 0), font=FONT)
    d.text((10, 10), G['k'] + ' ' + G['n'], fill=(0, 0, 0), font=FONT)
    return im


def side(chart_png, G, out):
    c = Image.open(chart_png).convert('RGB')
    c = c.resize((int(c.width * 1200 / c.height), 1200))
    p = plot(G, 900, 1200)
    im = Image.new('RGB', (c.width + p.width, 1200), 'white')
    im.paste(c, (0, 0)); im.paste(p, (c.width, 0))
    im = im.resize((im.width * 2 // 3, 800))
    im.save(out)
