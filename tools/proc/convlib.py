# 従来型の方式（コーディング表のないSID・STAR・進入）を、チャートを読みながら書くための道具
#   B = Proc(data, 'RJSS', 'APP', 'ILS Z or LOC Z RWY27', var=-9)
#   p = B.p('SNOOK') / B.rd('SDE', 120, 7.0)（VORのラジアル°M・DME NM）/ [lat, lon]
#   B.line('m', a, b, c)  直線でつなぐ（m:本線 t:トランジション x:進入復行 h:待機）
#   B.arc('m', 'SDE', 10, 300, 040, 'R')  DMEアーク（ラジアル300°→040°を右回り）
#   B.go('x', start, magcrs, nm) 針路の直線（終点を返す）
#   B.hold('SDE', 271, 'L')  待機（インバウンド°M・旋回）
#   B.fix('SEKMO', '1500')   waypointの印と高度
import re
from geo import dest, brg, gc, adiff, Pen, hold as hold_pts, arc as arc_pts, intercept_course


class Proc:
    def __init__(self, data, apt, kind, name, var=None, R=1.3):
        self.D, self.apt, self.kind, self.name = data, apt, kind, name
        A = data['DB'].get(apt) or {}
        self.var = var if var is not None else (A.get('mv') or -8)
        self.L, self.F, self.R = [], [], R

    # ---- 位置
    def p(self, x):
        if isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[0], (int, float)):
            return [float(x[0]), float(x[1])]
        if isinstance(x, tuple) and x[0] == 'rd':
            return self.rd(*x[1:])
        c = (self.D['PCD'].get(self.apt) or {}).get(x)
        if c:
            return c
        m = re.match(r'^RW(\d{2}[LRC]?)$', x)
        if m:
            for r in (self.D['DB'][self.apt].get('rw') or []):
                if r.get('id') == m.group(1) and r.get('t'):
                    return r['t']
        f = self.D['NAV']['F'].get(x)
        if f:
            return [f[0], f[1]]
        raise KeyError(self.apt + ' ' + self.name + ': ' + str(x))

    def t(self, mag):
        return (mag + self.var) % 360

    def rd(self, nav, radial, dme, var=None):
        v = self.var if var is None else var
        return dest(self.p(nav), (radial + v) % 360, dme)

    def rwy(self, rid):
        for r in (self.D['DB'][self.apt].get('rw') or []):
            if r.get('id') == rid:
                return r
        raise KeyError(rid)

    def thr(self, rid):
        return self.rwy(rid)['t']

    def dep_end(self, rid):
        """離陸した滑走路の反対側の末端（離陸の終わり）"""
        r = self.rwy(rid)
        n = (int(rid[:2]) + 18 - 1) % 36 + 1
        o = '%02d' % n + {'L': 'R', 'R': 'L', 'C': 'C'}.get(rid[2:], '')
        return self.thr(o)

    # ---- 線
    def line(self, st, *pts):
        P = [self.p(x) for x in pts]
        self.L.append([st, P]); return P[-1]

    def pts(self, st, P):
        self.L.append([st, [list(x) for x in P]]); return P[-1]

    def arc(self, st, nav, r, rad0, rad1, turn, var=None):
        v = self.var if var is None else var
        c = self.p(nav)
        P = arc_pts(c, r, (rad0 + v) % 360, (rad1 + v) % 360, turn, 3)
        self.L.append([st, P]); return P[-1]

    def go(self, st, a, magcrs, nm):
        a = self.p(a); b = dest(a, self.t(magcrs), nm)
        self.L.append([st, [a, b]]); return b

    def pen(self, a, maghdg=None):
        a = self.p(a)
        return Pen(a, self.t(maghdg) if maghdg is not None else None, R=self.R)

    def put(self, st, pen):
        if len(pen.pts) > 1:
            self.L.append([st, pen.pts])
        return pen.p

    def hold(self, fix, inb_mag, turn, leg=3.5):
        self.L.append(['h', hold_pts(self.p(fix), self.t(inb_mag), turn, leg)])

    def pturn(self, st, fix, out_mag, turn_side, nm=None, inb_mag=None):
        """45°/180° 方式旋回（outbound の針路 out_mag から、45°外れて戻る）"""
        a = self.p(fix)
        nm = nm or 5
        q = dest(a, self.t(out_mag), nm)
        P = [a, q]
        h = self.t(out_mag + (45 if turn_side == 'R' else -45))
        q2 = dest(q, h, 1.5)
        P.append(q2)
        self.L.append([st, P])

    def racetrack(self, st, fix, out_mag, turn, nm=None, minutes=None, inb_mag=None):
        """レーストラック／ベースターンの outbound 側だけでなく1周の形"""
        inb = inb_mag if inb_mag is not None else (out_mag + 180) % 360
        leg = nm or (minutes or 1) * 3.0
        self.L.append([st, hold_pts(self.p(fix), self.t(inb), turn, leg, 2.0)])

    def base_turn(self, st, nav, out_mag, inb_mag, nm, turn, R=None):
        """ベースターン：nav から out_mag（°M）で nm 進み、turn の向きに回って inb_mag で nav 方向へ"""
        a = self.p(nav)
        pen = Pen(a, self.t(out_mag), R=R or self.R)
        pen.straight(nm)
        pen.turn_to_hdg(self.t(inb_mag), turn)
        # インバウンドのコース（nav を通る inb_mag の線）に乗るまで
        x = intercept_course(pen.p, pen.h, a, self.t(inb_mag))
        if x and gc(pen.p, x) < 10:
            pen.pts.append(x); pen.p = x
        self.L.append([st, pen.pts])
        return pen.p

    # ---- 印
    def fix(self, name, lab='', at=None, fo=0):
        p = self.p(at if at is not None else name)
        self.F.append([name, round(p[0], 5), round(p[1], 5), lab, fo])
        return p

    def out(self):
        return (self.apt, self.kind, self.name, {'k': self.kind, 'n': self.name,
                'L': [[s, [[round(a, 5), round(b, 5)] for a, b in P]] for s, P in self.L], 'F': self.F})


def _tear(self, nav, out_mag, dme, turn, inb_mag, to_pt, R=None, icpt=40):
    """ティアドロップ：nav から out_mag で dme NM 出て turn の向きに回り、to_pt を通る inb_mag のコースに乗る"""
    pen = self.pen(nav, out_mag)
    if R: pen.R = R
    pen.straight(dme)
    pen.turn_to_hdg(self.t(inb_mag + (icpt if turn == 'L' else -icpt)), turn)
    x = intercept_course(pen.p, pen.h, self.p(to_pt), self.t(inb_mag))
    if x and gc(pen.p, x) < 15:
        pen.pts.append(x); pen.p = x; pen.h = self.t(inb_mag)
    return pen


def _dep(self, rid, nm=1.6, R=0.9):
    """滑走路 rid から離陸し、滑走路方位で nm 進んだところ"""
    pen = Pen(self.dep_end(rid), self.rwy(rid)['b'], R=R)
    pen.straight(nm)
    return pen


def _back(self, st, start, hdg_mag, nm, fix, turn, R=None):
    """start から hdg_mag で nm 進んで、turn の向きに旋回して fix へ直行"""
    pen = self.pen(start, hdg_mag)
    if R: pen.R = R
    pen.straight(nm); pen.direct(self.p(fix), turn)
    return self.put(st, pen)


Proc.tear = _tear
Proc.dep = _dep
Proc.back = _back


def dms(la, lo):
    """'393052.6N', '1402425.6E' → [緯度, 経度]"""
    def one(s, n):
        s = s.strip().upper(); h = s[-1]; s = s[:-1]
        d, m, sec = float(s[:n]), float(s[n:n + 2]), float(s[n + 2:])
        v = d + m / 60 + sec / 3600
        return -v if h in 'SW' else v
    return [one(la, 2), one(lo, 3)]
