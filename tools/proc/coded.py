# AIPのコーディング表（PLD）とwaypoint座標（PCD）から、手順の線を緯度経度で作る
import json, re, sys
from geo import dest, brg, gc, adiff, Pen, hold, arc, intercept_course

DATA = None


def load(path):
    global DATA
    DATA = json.load(open(path))
    return DATA


def ap(apt):
    return DATA['DB'].get(apt) or {}


def rwy(apt, rid):
    for r in ap(apt).get('rw', []):
        if r.get('id') == rid:
            return r
    return None


def recip(rid):
    m = re.match(r'(\d{2})([LRC]?)', rid or '')
    if not m:
        return None
    n = (int(m.group(1)) + 18 - 1) % 36 + 1
    return '%02d' % n + {'L': 'R', 'R': 'L', 'C': 'C', '': ''}[m.group(2)]


def pos(apt, n):
    if not n:
        return None
    c = (DATA['PCD'].get(apt) or {}).get(n)
    if c:
        return c
    m = re.match(r'^RW(\d{2}[LRC]?)$', n)
    if m:
        r = rwy(apt, m.group(1))
        if r and r.get('t'):
            return r['t']
    f = DATA['NAV']['F'].get(n)
    if f:
        return [f[0], f[1]]
    return None


def alt_ft(a):
    m = re.search(r'(FL)?(\d{3,5})', str(a or ''))
    if not m:
        return None
    return int(m.group(2)) * (100 if m.group(1) else 1)


def alt_lab(a):
    if not a:
        return ''
    t = str(a).split()
    def one(v):
        n = v.lstrip('+-')
        return ('≥' if v.startswith('+') else '≤' if v.startswith('-') else '') + n
    if len(t) >= 2:
        lo = next((v for v in t if v.startswith('+')), None)
        hi = next((v for v in t if v.startswith('-')), None)
        if lo and hi:
            return lo.lstrip('+') + '–' + hi.lstrip('-')
    return one(t[0])


def spd_lab(s):
    if not s:
        return ''
    return ' '.join(('≤' if v.startswith('-') else '') + v.lstrip('+-') + 'kt' for v in str(s).split())


def build(apt, E):
    """E = [kind, name, segs, texts, holds, ma] → {'k','n','L':[[style,pts]],'F':[[name,lat,lon,lab]]}"""
    kind, name, segs = E[0], E[1], E[2]
    A = ap(apt)
    mv = A.get('mv') or -8
    el = A.get('e') or 0
    lines, fixes, seen = [], [], {}
    prev_end, prev_h = None, None
    for seg in segs:
        nm, lb, legs = seg
        if not legs:
            continue
        style = 'm'
        if re.search(r'TRANSITION', (lb or '') + ' ' + (nm or ''), re.I):
            style = 't'
        start, h0 = None, None
        if kind == 'SID' and legs[0][0] != 'IF':
            m = re.search(r'RWY\s?(\d{2}[LRC]?)', lb or '')
            rid = m.group(1) if m else None
            if not rid:   # 滑走路の書かれていない枝：最初のVAの針路から滑走路を推定
                c0 = legs[0][3]
                for r in A.get('rw', []):
                    if c0 and abs(adiff(r['b'] - mv, float(c0))) < 15:
                        rid = r['id']
            r = rwy(apt, recip(rid)) if rid else None
            rr = rwy(apt, rid) if rid else None
            if r and r.get('t'):
                start, h0 = r['t'], rr['b'] if rr else None
        elif legs[0][0] != 'IF' and not pos(apt, legs[0][1]):
            start, h0 = prev_end, prev_h
        pen = Pen(start, h0, R=1.5) if start else None
        cur_style = style
        out = []          # この枝の線（スタイルが途中で missed に変わる）
        def flush():
            nonlocal pen
            if pen and len(pen.pts) > 1:
                out.append([cur_style, pen.pts])
        for i, g in enumerate(legs):
            g = (g + [''] * 12)[:12]
            pt, fix, fo, crs, dist, turn, alt, spd, vpa, ctr, rad, crsT = g
            tc = float(crsT) if crsT not in ('', None) else ((float(crs) + mv) % 360 if crs not in ('', None) else None)
            to = pos(apt, fix) if fix else None
            if pen is None and not to:
                continue
            if pt == 'IF' and to:
                flush(); pen = Pen(to, None, R=1.2)
            elif pen is None and to:
                pen = Pen(to, None, R=1.2)
            elif pt == 'RF' and to:
                c = pos(apt, ctr)
                if c:
                    r = gc(c, pen.p)
                    a = arc(c, r, brg(c, pen.p), brg(c, to), turn or 'R')
                    pen.pts += a[1:]; pen.p = list(to); pen.h = brg(a[-2], a[-1])
                else:
                    pen.go(to)
            elif pt == 'AF' and to:
                c = pos(apt, ctr)
                if c:
                    r = float(rad) if rad else gc(c, to)
                    a = arc(c, r, brg(c, pen.p), brg(c, to), turn or 'R')
                    pen.pts += a[1:]; pen.p = list(to); pen.h = brg(a[-2], a[-1])
                else:
                    pen.go(to)
            elif pt in ('VA', 'CA', 'FA', 'VM', 'FM', 'VI', 'CI', 'VD', 'CD', 'FD', 'FC') and tc is not None:
                if pt in ('FA', 'FM', 'FD', 'FC') and to:
                    if gc(pen.p, to) > 0.05:
                        pen.go(to)
                if pen.h is not None and abs(adiff(pen.h, tc)) > 3:
                    pen.turn_to_hdg(tc, turn or None)
                pen.h = tc
                if pt in ('VI', 'CI'):
                    nx = legs[i + 1] if i + 1 < len(legs) else None
                    done = False
                    if nx:
                        nx = (nx + [''] * 12)[:12]
                        nto = pos(apt, nx[1])
                        nc = float(nx[11]) if nx[11] not in ('', None) else ((float(nx[3]) + mv) % 360 if nx[3] not in ('', None) else None)
                        if nto and nc is not None:
                            x = intercept_course(pen.p, tc, nto, nc)
                            if x and gc(pen.p, x) < 25:
                                pen.pts.append(x); pen.p = x; pen.h = nc; done = True
                    if not done:
                        pen.straight(3)
                elif pt in ('VM', 'FM'):
                    pen.straight(5)
                elif pt in ('VD', 'CD', 'FD') and dist:
                    pen.straight(float(dist))
                else:
                    af = alt_ft(alt)
                    d = max(0.6, min(8, (af - el) / 304)) if af else 2.5
                    pen.straight(d)
            elif pt in ('HM', 'HA', 'HF') and to:
                if gc(pen.p, to) > 0.05:
                    pen.go(to)
                inb = tc if tc is not None else pen.h or 0
                lines.append(['h', hold(to, inb, turn or 'R')])
            elif pt == 'PI' and to:
                pen.go(to)
            elif to:
                if pt == 'DF':
                    pen.direct(to, turn or None)
                else:
                    if turn and pen.h is not None and gc(pen.p, to) > 0.1 and abs(adiff(pen.h, brg(pen.p, to))) > 60:
                        pen.direct(to, turn)
                    else:
                        pen.go(to)
            if fix and (to or pos(apt, fix)):
                p = to or pos(apt, fix)
                lab = ' '.join(x for x in [alt_lab(alt), spd_lab(spd)] if x)
                k = fix
                o = seen.get(k)
                if not re.match(r'^RW\d', fix) or kind == 'APP':
                    if o is None:
                        seen[k] = [fix, round(p[0], 5), round(p[1], 5), lab, 1 if fo else 0]
                    elif lab and not o[3]:
                        o[3] = lab
            if fix and re.match(r'^RW\d', fix) and kind == 'APP' and cur_style != 'x':
                flush(); pen = Pen(pen.p, pen.h, R=1.2); cur_style = 'x'
        flush()
        lines += out
        if pen:
            prev_end, prev_h = pen.p, pen.h
    for hh in (E[4] if len(E) > 4 else []) or []:
        p = pos(apt, hh[0])
        if p and hh[1]:
            t = 'L' if 'L' in hh[2:] else 'R'
            lines.append(['h', hold(p, (float(hh[1]) + mv) % 360, t)])
    return {'k': kind, 'n': name, 'L': [[st, [[round(a, 5), round(b, 5)] for a, b in pts]] for st, pts in lines], 'F': list(seen.values())}


if __name__ == '__main__':
    load(sys.argv[1])
    apt, kind, name = sys.argv[2], sys.argv[3], sys.argv[4]
    E = next(e for e in DATA['PLD'][apt] if e[0] == kind and e[1] == name)
    print(json.dumps(build(apt, E))[:2000])
