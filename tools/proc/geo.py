# 球面の測地計算（NM・度）。手順の線を緯度経度で作るための道具。
import math
R_NM = 3440.065
D = math.pi / 180


def dest(p, brg, nm):
    la, lo = p[0] * D, p[1] * D
    d, b = nm / R_NM, brg * D
    la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(b))
    lo2 = lo + math.atan2(math.sin(b) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
    return [la2 / D, lo2 / D]


def brg(a, b):
    la1, la2, dl = a[0] * D, b[0] * D, (b[1] - a[1]) * D
    return (math.atan2(math.sin(dl) * math.cos(la2), math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dl)) / D + 360) % 360


def gc(a, b):
    la1, la2, dl = a[0] * D, b[0] * D, (b[1] - a[1]) * D
    x = math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(dl)
    return math.acos(max(-1, min(1, x))) * R_NM


def adiff(a, b):
    """b - a を -180..180 で"""
    return ((b - a + 540) % 360) - 180


def xtrack(p, a, crs):
    """点 p が、a を通る真方位 crs の線の右側に何NMあるか（右が正）"""
    d, b = gc(a, p), brg(a, p)
    return d * math.sin((b - crs) * D)


def along(p, a, crs):
    d, b = gc(a, p), brg(a, p)
    return d * math.cos((b - crs) * D)


def arc(c, r, b0, b1, turn, step=4):
    """中心 c・半径 r の円弧。b0→b1（中心から見た方位）を turn('L'/'R')の向きに"""
    d = ((b1 - b0) + 360) % 360
    if turn == 'L':
        d = d - 360 if d else 0
    n = max(2, int(abs(d) / step) + 1)
    return [dest(c, b0 + d * k / n, r) for k in range(n + 1)]


def intercept_course(p, hdg, a, crs):
    """p から真方位 hdg に進み、a を通る真方位 crs の線と交わる点（なければ None）"""
    # 平面近似（数十NMの範囲で十分）
    k = math.cos(p[0] * D)
    ax, ay = (a[1] - p[1]) * 60 * k, (a[0] - p[0]) * 60
    hx, hy = math.sin(hdg * D), math.cos(hdg * D)
    cx, cy = math.sin(crs * D), math.cos(crs * D)
    den = hx * cy - hy * cx
    if abs(den) < 1e-6:
        return None
    t = (ax * cy - ay * cx) / den
    if t < 0:
        return None
    return dest(p, hdg, t)


class Pen:
    """機体の動き（位置と針路）を追いかけて線を作る。旋回は一定半径の円弧で描く"""

    def __init__(self, p, hdg=None, R=1.2):
        self.p = list(p)
        self.h = hdg
        self.R = R
        self.pts = [list(p)]

    def go(self, q):
        if self.h is None or gc(self.p, q) < 0.05:
            self.h = brg(self.p, q) if gc(self.p, q) > 0.05 else self.h
            self.pts.append(list(q)); self.p = list(q); return
        self.h = brg(self.p, q)
        self.pts.append(list(q)); self.p = list(q)

    def straight(self, nm):
        q = dest(self.p, self.h, nm)
        self.pts.append(q); self.p = q

    def turn_to_hdg(self, hdg, turn=None):
        if self.h is None:
            self.h = hdg; return
        d = adiff(self.h, hdg)
        if turn == 'L' and d > 0: d -= 360
        if turn == 'R' and d < 0: d += 360
        if abs(d) < 1: self.h = hdg; return
        side = 90 if d > 0 else -90
        c = dest(self.p, self.h + side, self.R)
        b0 = brg(c, self.p)
        pts = arc(c, self.R, b0, b0 + d, 'R' if d > 0 else 'L')
        self.pts += pts[1:]; self.p = pts[-1]; self.h = hdg % 360

    def direct(self, q, turn=None):
        """今の針路から旋回して q へ直行（旋回の向きが指定されていればその向き）"""
        if self.h is None:
            self.go(q); return
        for _ in range(2):
            want = brg(self.p, q)
            d = adiff(self.h, want)
            if turn == 'L' and d > 5: d -= 360
            if turn == 'R' and d < -5: d += 360
            if abs(d) < 2: break
            side = 90 if d > 0 else -90
            c = dest(self.p, self.h + side, self.R)
            if gc(c, q) < self.R * 1.02:   # 近すぎて回り込めない → そのまま直線
                break
            # 円 c から q への接線の接点を探す
            tdir = 'R' if d > 0 else 'L'
            b0 = brg(c, self.p)
            best = None
            for k in range(1, 361):
                bb = b0 + (k if tdir == 'R' else -k)
                t = dest(c, bb, self.R)
                h = (bb + (90 if tdir == 'R' else -90)) % 360
                if abs(adiff(h, brg(t, q))) < 1.0:
                    best = k; break
            if best is None:
                break
            pts = arc(c, self.R, b0, b0 + (best if tdir == 'R' else -best), tdir)
            self.pts += pts[1:]; self.p = pts[-1]
            self.h = (brg(self.p, q))
            turn = None
        self.pts.append(list(q)); self.h = brg(self.p, q) if gc(self.p, q) > 0.05 else self.h; self.p = list(q)

    def intercept(self, a, crs, hdg=None):
        """今の位置から（hdg で）進んで、a を通る真方位 crs の線に乗る"""
        h = self.h if hdg is None else hdg
        x = intercept_course(self.p, h, a, crs)
        if x is None:
            return False
        self.h = h
        self.pts.append(x); self.p = x; self.h = crs
        return True


def hold(p, inb, turn, leg=3.5, w=None):
    """待機経路（fix p・インバウンド真方位 inb・旋回 'L'/'R'・脚の長さNM）"""
    w = w or 1.6
    s = 1 if turn != 'L' else -1
    o = dest(p, inb + 180, leg)
    side = inb + 90 * s
    c1, c2 = dest(p, side, w / 2), dest(o, side, w / 2)
    a1 = arc(c1, w / 2, (side + 180) % 360, (side + 180) % 360 + 180 * s, 'R' if s > 0 else 'L', 12)
    a2 = arc(c2, w / 2, side % 360, side % 360 + 180 * s, 'R' if s > 0 else 'L', 12)
    return [list(p)] + a1[1:] + a2 + [list(p)]
