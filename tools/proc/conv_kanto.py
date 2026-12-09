# 関東甲信越の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
# 位置はチャートに書かれた waypoint の座標、VOR のラジアル／DME、滑走路の末端から作る。
from convlib import Proc, dms
from geo import dest, brg, gc, Pen, intercept_course, adiff

OUT = []


def done(B):
    OUT.append(B.out())


def reg(D, apt, tbl):
    """チャートに書かれた座標（度分秒）を、その空港の waypoint として登録する（既存より優先）"""
    P = D['PCD'].setdefault(apt, {})
    for n, (a, b) in tbl.items():
        P[n] = dms(a, b)


def mk(D, apt, name, var, chains, labs, kind='APP'):
    """chains: [[style, a, b, c...], ...]  labs: {name: label}"""
    B = Proc(D, apt, kind, name, var=var)
    for c in chains:
        B.line(c[0], *c[1:])
    for n, l in labs.items():
        if isinstance(l, tuple):
            B.fix(n, l[0], at=l[1])
        else:
            B.fix(n, l)
    return B


def turn_icpt(B, pen, hdg, turn, nav, radial, lim=30):
    """turn の向きに hdg まで回り、nav の radial（°M）に会合する"""
    pen.turn_to_hdg(B.t(hdg), turn)
    x = intercept_course(pen.p, pen.h, B.p(nav), B.t(radial))
    if x and gc(pen.p, x) < lim:
        pen.pts.append(x); pen.p = x; pen.h = B.t(radial)
    return pen


def go_dme(B, pen, nav, dme, mx=40):
    """今の機首方位のまま nav から dme NM（遠ざかる／近づく どちらでも）になるところまで進む"""
    c = B.p(nav); d0 = gc(c, pen.p); step = 0.1; n = 0
    while n < mx / step:
        q = dest(pen.p, pen.h, step); d1 = gc(c, q)
        pen.pts.append(q); pen.p = q; n += 1
        if (d0 - dme) * (d1 - dme) <= 0:
            break
        d0 = d1
    return pen


def xtrack(p, a, crs):
    """点 p が、a を通る真方位 crs の線の右(+)か左(-)か（NM）"""
    import math
    d = gc(a, p); b = brg(a, p)
    return d * math.sin(math.radians(b - crs))


def arc_to_line(B, st, nav, r, rad0, turn, line_pt, line_mag, lim=180):
    """DME アークを rad0 から turn の向きに回り、line_pt を通る line_mag（°M）の線と交わるところまで"""
    c = B.p(nav); a = B.p(line_pt); crs = B.t(line_mag)
    s = 1 if turn == 'R' else -1
    prev = None; rad = rad0
    for i in range(int(lim / 0.25)):
        q = dest(c, B.t(rad), r); x = xtrack(q, a, crs)
        if prev is not None and prev * x <= 0:
            break
        prev = x; rad += s * 0.25
    B.arc(st, nav, r, rad0, rad, turn)
    return rad


def fill_rw(D, apt):
    """滑走路末端の座標がないとき、もう一方の末端（または空港の基準点）と方位・長さから作る。PCD の RWxx も DB の座標にそろえる"""
    A = D['DB'][apt]; R = {r['id']: r for r in A['rw']}
    def opp(i):
        n = (int(i[:2]) + 18 - 1) % 36 + 1
        return '%02d' % n + {'L': 'R', 'R': 'L', 'C': 'C'}.get(i[2:], '')
    for i, r in R.items():
        if r.get('t'):
            continue
        o = R.get(opp(i)); L = (r.get('l') or 0) / 1852
        if o and o.get('t'):
            r['t'] = dest(o['t'], o['b'], L)
        else:
            r['t'] = dest(A['p'], (r['b'] + 180) % 360, L / 2)
    P = D['PCD'].setdefault(apt, {})
    for i, r in R.items():
        P['RW' + i] = r['t']


# ------------------------------------------------------------------ RJAF 松本
def rjaf(D):
    V = -8
    A = 'RJAF'
    B = Proc(D, A, 'APP', 'VOR RWY18', var=V)
    gakto, m = B.rd('MBE', 6, 12.0), B.rd('MBE', 6, 1.9)
    B.hold('MBE', 35, 'R', leg=5.0)
    B.line('m', 'MBE', B.rd('MBE', 35, 12.0))
    B.arc('m', 'MBE', 12.0, 35, 6, 'L')
    B.line('m', gakto, 'FKASI', m)
    # Climb to 10000FT via MBE R186 to 8.0DME, turn left direct MBE VOR/DME and hold
    pen = B.pen(m, 186); pen.go(B.p('MBE')); pen.go(B.rd('MBE', 186, 8.0)); pen.R = 1.5; pen.direct(B.p('MBE'), 'L'); B.put('x', pen)
    B.fix('MBE', 'IAF 10000'); B.fix('GAKTO', 'IF 6700', at=gakto); B.fix('FKASI', 'FAF 4500'); B.fix('MAPt', 'D1.9', at=m)
    B.fix('D8.0 MBE', '', at=B.rd('MBE', 186, 8.0))
    done(B)

    B = Proc(D, A, 'SID', 'HAPPO', var=V)
    happo = B.rd('MBE', 7, 56.8)
    pen = B.dep('18', 1.5, R=1.3); turn_icpt(B, pen, 322, 'L', 'MBE', 7); B.put('m', pen)
    pen = B.dep('36', 0.5); x = intercept_course(pen.p, pen.h, B.p('MBE'), B.t(7))
    if x and gc(pen.p, x) < 3: pen.pts.append(x); pen.p = x
    B.put('m', pen)
    B.line('m', B.rd('MBE', 7, 3.0), happo)
    B.fix('HAPPO', 'D56.8', at=happo)
    done(B)

    B = Proc(D, A, 'SID', 'MATSUMOTO REVERSAL', var=V)
    pen = B.dep('18', 1.5, R=1.3); turn_icpt(B, pen, 322, 'L', 'MBE', 7); pen.go(B.rd('MBE', 7, 5.0)); pen.R = 2.0; pen.direct(B.p('MBE'), 'R'); B.put('m', pen)
    pen = B.dep('36', 0.5); pen.go(B.rd('MBE', 7, 10.0)); pen.R = 2.2; pen.direct(B.p('MBE'), 'R'); B.put('t', pen)
    B.fix('D5.0', '≥6000', at=B.rd('MBE', 7, 5.0)); B.fix('MBE', '≥12000')
    done(B)


# ------------------------------------------------------------------ RJTT 東京（羽田）
def rjtt(D):
    V = -8
    A = 'RJTT'
    reg(D, A, {
        'KAIHO': ('351857.8N', '1394642.4E'), 'AVION': ('352437.2N', '1395105.5E'), 'ALLIE': ('352637.5N', '1395105.3E'),
        'AZURE': ('352821.48N', '1394951.68E'), 'CURVY': ('352458.8N', '1395208.1E'), 'CECIL': ('352659.0N', '1395208.0E'),
        'CREST': ('352843.02N', '1395054.32E'), 'CREAM': ('351743.4N', '1400612.4E'), 'CLOAK': ('351548.0N', '1400208.2E'),
        'ARLON': ('351525.3N', '1395859.8E'), 'CAMEL': ('351718.2N', '1395857.8E'), 'CACAO': ('352212.81N', '1395530.14E'),
        'APOLO': ('351919.32N', '1395614.78E'), 'TT469': ('353441.30N', '1395616.38E'), 'CHIBA': ('353522.20N', '1400359.96E'),
        'STEAM': ('355553.3N', '1395708.4E'), 'NINJA': ('355148.2N', '1395855.9E'), 'NIFTY': ('354951.8N', '1400355.8E'),
        'NEXUS': ('354748.9N', '1395829.4E'), 'NYLON': ('354018.5N', '1400919.9E'), 'NITRO': ('354610.70N', '1395704.47E'),
        'NECTA': ('354133.13N', '1395304.94E'), 'SWEET': ('355345.2N', '1400203.7E'), 'SNAKE': ('355235.0N', '1400636.1E'),
        'SMILE': ('354436.4N', '1400400.9E'), 'SAROB': ('354053.05N', '1395929.95E'), 'SAVER': ('353856.09N', '1395708.27E'),
        'LD225': ('352614.1N', '1395353.4E'), 'LD224': ('353252.5N', '1400200.0E'), 'LD223': ('353507.5N', '1400159.0E'),
        'DAIYA': ('353749.9N', '1395837.9E'), 'LUBBY': ('353657.7N', '1395445.1E'), 'GUMIK': ('353531.70N', '1395301.14E'),
        'BACON': ('353155.0N', '1401215.1E'), 'BIBLO': ('353508.8N', '1401108.1E'), 'BEAST': ('353620.3N', '1400834.5E'),
        'BONDO': ('353619.28N', '1400442.48E'), 'DATUM': ('354259.6N', '1400824.3E'), 'DYUKE': ('353759.6N', '1401038.3E'),
        'BONUS': ('353620.0N', '1400709.6E'), 'BALAN': ('353617.7N', '1395927.8E'), 'TAYAS': ('353616.81N', '1395700.61E'),
        'DARIO': ('353921.7N', '1401240.5E'), 'DISCO': ('353543.1N', '1401415.4E'), 'DANON': ('353418.1N', '1401116.9E'),
        'DEANE': ('353417.3N', '1400755.5E'), 'DAMBO': ('353416.51N', '1400443.37E'), 'DOYLE': ('353417.2N', '1400710.5E'),
        'DARKS': ('353414.8N', '1395902.9E'), 'DOMEL': ('353414.02N', '1395635.14E'), 'DELCA': ('353506.9N', '1401140.9E'),
        'SANDY': ('354917.5N', '1394402.8E'), 'LABAN': ('354917.1N', '1394105.8E'), 'LINEN': ('354916.6N', '1393806.0E'),
        'LORRY': ('354642.5N', '1393806.7E'), 'LYCOS': ('354406.63N', '1393957.91E'), 'NATTY': ('355350.9N', '1394531.3E'),
        'RANGY': ('355231.6N', '1394210.9E'), 'RESIN': ('355027.5N', '1393657.6E'), 'RUGBY': ('354627.4N', '1393658.8E'),
        'RONIE': ('354108.94N', '1394046.23E'), 'AGNES': ('352449.3N', '1395221.8E'), 'AXIZU': ('352909.33N', '1394917.76E'),
        'ACTOR': ('352734.00N', '1395025.28E'), 'CISCO': ('352509.8N', '1395325.2E'), 'CHEIN': ('352929.48N', '1395021.43E'),
        'CIDER': ('352755.54N', '1395127.93E'), 'ATMEK': ('352704.00N', '1395124.96E'), 'SULUL': ('353357.01N', '1395255.69E'),
        'IKL': ('353614N', '1394908E'), 'ITL': ('353410N', '1394656E'),
    })
    TTE = 'TTE'
    for r in D['DB'][A]['rw']:   # 滑走路末端は DB の座標を使う
        D['PCD'][A]['RW' + r['id']] = r['t']

    def thr(B, r):
        return B.thr(r)

    def kasga(B):
        B.hold('KASGA', 16, 'R', leg=4.7); B.fix('KASGA', '4000')

    def ma_kasga(B, start, hdg, nm, hdg2=None):
        # ...turn right, climb to 4000FT via TTE R015 to KASGA and hold
        pen = B.pen(start, hdg); pen.R = 1.0
        if nm: pen.straight(nm)
        turn_icpt(B, pen, hdg2 if hdg2 is not None else 345, 'R', TTE, 15)
        pen.go(B.p('KASGA')); B.put('x', pen); kasga(B)

    def ma_chiba(B, start, hdg, nm):
        # ...turn right, climb to 3000FT via TTE R091 to CHIBA and hold
        pen = B.pen(start, hdg); pen.R = 1.0
        if nm: pen.straight(nm)
        turn_icpt(B, pen, 120, 'R', TTE, 91)
        pen.go(B.p('CHIBA')); B.put('x', pen)
        B.hold('CHIBA', 91, 'R', leg=3.8); B.fix('CHIBA', '3000')

    def ma_utibo(B, start, hdg, nm, turn='L', join=4.0):
        # ...turn left, climb to 5000FT via TTE R178 to UTIBO and hold
        pen = B.pen(start, hdg); pen.R = 1.0
        if nm: pen.straight(nm)
        pen.direct(B.rd(TTE, 178, join), turn); pen.go(B.p('UTIBO')); B.put('x', pen)
        B.hold('UTIBO', 358, 'L', leg=5.6); B.fix('UTIBO', '5000')

    def back(B, r, nm, crs):
        """滑走路末端から進入方向の手前 nm（MAPt が末端の手前にあるとき）"""
        return dest(B.thr(r), B.t(crs + 180), nm)

    # ---- RWY34L
    B = mk(D, A, 'ILS Z RWY34L', V, [['m', 'CREAM', 'ARLON', 'APOLO', 'RW34L']],
           {'CREAM': 'IAF 5000', 'ARLON': 'IF', 'APOLO': 'FAF 5000'})
    ma_utibo(B, thr(B, '34L'), 337, 1.0, 'L', join=3.0); done(B)
    B = mk(D, A, 'LOC Z RWY34L', V, [['m', 'ARLON', 'APOLO', 'ACTOR', back(Proc(D, A, 'APP', ''), '34L', 0.4, 337)]],
           {'ARLON': 'IAF 5000', 'APOLO': 'IF 3000', 'ACTOR': 'FAF 1768'})
    m = back(B, '34L', 0.4, 337); B.fix('MAPt', 'D0.6 IHA', at=m)
    ma_utibo(B, m, 337, 0.6, 'L', join=3.0); done(B)
    for nm, ma in [('ILS Y RWY34L', 'chiba'), ('ILS X RWY34L', 'kasga')]:
        B = mk(D, A, nm, V, [['m', 'KAIHO', 'AVION', 'ALLIE', 'AZURE', 'RW34L']],
               {'KAIHO': 'IAF 4000', 'AVION': '2000', 'ALLIE': 'IF', 'AZURE': 'FAF 1500'})
        if ma == 'chiba': ma_chiba(B, thr(B, '34L'), 337, 1.5)
        else: ma_kasga(B, thr(B, '34L'), 337, 4.7, 60)
        done(B)
    for nm, ma in [('LOC Y RWY34L', 'chiba'), ('LOC X RWY34L', 'kasga')]:
        B = Proc(D, A, 'APP', nm, var=V); m = back(B, '34L', 0.4, 337)
        B.line('m', 'KAIHO', 'AGNES', 'AXIZU', m)
        B.fix('KAIHO', 'IAF 4000'); B.fix('AGNES', 'IF 1800'); B.fix('AXIZU', 'FAF 1184'); B.fix('MAPt', 'D0.6 IHA', at=m)
        if ma == 'chiba': ma_chiba(B, m, 337, 1.9)
        else: ma_kasga(B, m, 337, 5.1, 60)
        done(B)
    B = mk(D, A, 'GLS RWY34L', V, [['m', 'KAIHO', 'AVION', 'ALLIE', 'AZURE', 'RW34L']],
           {'KAIHO': 'IAF 4000', 'AVION': '2000', 'ALLIE': 'IF', 'AZURE': 'FAF 1500', 'TT469': ''})
    pen = B.pen(B.thr('34L'), 338); pen.R = 1.0; pen.straight(1.5); pen.direct(B.p('TT469'), 'R'); pen.go(B.p('CHIBA')); B.put('x', pen)
    B.hold('CHIBA', 92, 'R', leg=3.0); B.fix('CHIBA', 'MAHF 3000'); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY34L', var=V); m = B.rd(TTE, 153, 2.2)
    B.line('m', 'CACAO', 'ATMEK', m)
    B.fix('CACAO', 'IF 3000'); B.fix('ATMEK', 'FAF 2041'); B.fix('MAPt', 'D2.2 TTE', at=m)
    # Climb via TTE R153 to 700FT, turn left to intercept and proceed via TTE R178 to UTIBO
    pen = B.pen(m, 333); pen.R = 1.0; pen.straight(0.8); pen.direct(B.rd(TTE, 178, 3.0), 'L'); pen.go(B.p('UTIBO')); B.put('x', pen)
    B.hold('UTIBO', 358, 'L', leg=5.6); B.fix('UTIBO', '5000'); done(B)

    # ---- RWY34R
    for nm in ('ILS Z RWY34R(CAT II & III)',):
        B = mk(D, A, nm, V, [['m', 'CREAM', 'CLOAK', 'CAMEL'], ['m', 'ARLON', 'CAMEL'], ['m', 'SAPTI', 'CAMEL', 'CACAO', 'RW34R']],
               {'CREAM': 'IAF 4000', 'CLOAK': '', 'ARLON': 'IAF 4000', 'SAPTI': 'IAF 4000', 'CAMEL': 'IF 4000', 'CACAO': 'FAF 4000'})
        ma_kasga(B, B.thr('34R'), 337, 1.2); done(B)
    B = Proc(D, A, 'APP', 'LOC Z RWY34R', var=V); m = back(B, '34R', 0.4, 337)
    B.line('m', 'SAPTI', 'CACAO', 'CIDER', m)
    B.fix('SAPTI', 'IAF 4000'); B.fix('CACAO', 'IF 3000'); B.fix('CIDER', 'FAF 1768'); B.fix('MAPt', 'D0.6 ITC', at=m)
    ma_kasga(B, m, 337, 0.6); done(B)
    B = mk(D, A, 'ILS Y RWY34R(CAT II & III)', V, [['m', 'KAIHO', 'CURVY', 'CECIL', 'CREST', 'RW34R']],
           {'KAIHO': 'IAF 4000', 'CURVY': '2000', 'CECIL': 'IF', 'CREST': 'FAF 1500'})
    ma_chiba(B, B.thr('34R'), 337, 1.5); done(B)
    B = Proc(D, A, 'APP', 'LOC Y RWY34R', var=V); m = back(B, '34R', 0.4, 337)
    B.line('m', 'KAIHO', 'CISCO', 'CHEIN', m)
    B.fix('KAIHO', 'IAF 4000'); B.fix('CISCO', 'IF 1800'); B.fix('CHEIN', 'FAF 1193'); B.fix('MAPt', 'D0.6 ITC', at=m)
    ma_chiba(B, m, 337, 0.6); done(B)
    B = mk(D, A, 'GLS RWY34R', V, [['m', 'KAIHO', 'CURVY', 'CECIL', 'CREST', 'RW34R']],
           {'KAIHO': 'IAF 4000', 'CURVY': '2000', 'CECIL': 'IF', 'CREST': 'FAF 1500', 'TT469': ''})
    pen = B.pen(B.thr('34R'), 338); pen.R = 1.0; pen.straight(1.5); pen.direct(B.p('TT469'), 'R'); pen.go(B.p('CHIBA')); B.put('x', pen)
    B.hold('CHIBA', 92, 'R', leg=3.0); B.fix('CHIBA', 'MAHF 3000'); done(B)

    # ---- RWY16L / 16R / VOR A
    B = Proc(D, A, 'APP', 'ILS or LOC RWY16L', var=V); m = back(B, '16L', 0.4, 157)
    B.line('m', 'SANDY', 'LABAN', 'LINEN', 'LORRY', 'LYCOS', 'RW16L')
    B.fix('SANDY', 'IAF 4500'); B.fix('LABAN', '4000'); B.fix('LINEN', ''); B.fix('LORRY', 'IF 4000'); B.fix('LYCOS', 'FAF 3869'); B.fix('MAPt', 'D0.6 IOC', at=m)
    # Climb on HDG157 to 700FT, turn left to intercept and proceed via TTE R092 to SNOKE and hold
    pen = B.pen(B.thr('16L'), 157); pen.R = 1.0; pen.straight(1.5); turn_icpt(B, pen, 50, 'L', TTE, 92); pen.go(B.p('SNOKE')); B.put('x', pen)
    B.hold('SNOKE', 92, 'R', leg=4.1); B.fix('SNOKE', '4000'); done(B)
    B = Proc(D, A, 'APP', 'ILS or LOC RWY16R', var=V); m = back(B, '16R', 0.4, 157)
    B.line('m', 'NATTY', 'RANGY', 'RESIN', 'RUGBY', 'RONIE', 'RW16R')
    B.fix('NATTY', 'IAF 3000'); B.fix('RANGY', '3000'); B.fix('RESIN', '3000'); B.fix('RUGBY', 'IF 3000'); B.fix('RONIE', 'FAF 2924'); B.fix('MAPt', 'D0.6 ITA', at=m)
    # Climb on HDG157 to 700FT, via TTE R158 to 11.0DME, turn right HDG223 to intercept and proceed via TTE R178 to UTIBO
    d11 = B.rd(TTE, 158, 11.0)
    pen = B.pen(B.thr('16R'), 157); pen.R = 1.0; pen.straight(1.0); pen.go(d11); turn_icpt(B, pen, 223, 'R', TTE, 178); pen.go(B.p('UTIBO')); B.put('x', pen)
    B.hold('UTIBO', 358, 'L', leg=5.6); B.fix('UTIBO', '5000'); B.fix('D11.0 TTE', '', at=d11); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V); m = dest(B.p('SULUL'), B.t(274), 3.1)
    B.line('m', 'DARKS', 'SULUL', m)
    B.fix('DARKS', 'IF 1800'); B.fix('SULUL', 'FAF'); B.fix('MAPt', 'D2.6 TTE', at=m)
    pen = B.pen(m, 274); pen.R = 1.0; pen.direct(B.rd(TTE, 178, 3.0), 'L'); pen.go(B.p('UTIBO')); B.put('x', pen)
    B.hold('UTIBO', 358, 'L', leg=5.6); B.fix('UTIBO', '5000'); done(B)

    # ---- RWY22
    for nm in ('ILS RWY22', 'LOC RWY22'):
        B = Proc(D, A, 'APP', nm, var=V)
        faf = 'NITRO' if nm[0] == 'I' else 'NECTA'
        m = B.thr('22') if nm[0] == 'I' else dest(B.thr('22'), B.t(42), 0.4)
        B.line('m', 'STEAM', 'NINJA', 'NEXUS'); B.line('m', 'NYLON', 'NIFTY', 'NEXUS'); B.line('m', 'NEXUS', faf, m)
        B.fix('STEAM', 'IAF 5000'); B.fix('NINJA', ''); B.fix('NYLON', 'IAF 5000'); B.fix('NIFTY', '5000'); B.fix('NEXUS', 'IF'); B.fix(faf, 'FAF')
        if nm[0] == 'L': B.fix('MAPt', 'D0.6 IAD', at=m)
        pen = B.pen(m, 222); pen.R = 1.0; pen.straight(1.2 if nm[0] == 'I' else 0.6); pen.direct(B.p(TTE), 'R'); pen.go(B.p('KASGA')); B.put('x', pen)
        kasga(B); done(B)

    def lda22(nm, chains, labs, faf, dme_faf, ma):
        B = Proc(D, A, 'APP', nm, var=V)
        m = dest(B.p(faf), B.t(277), dme_faf - 1.1)
        for c in chains: B.line('m', *c)
        B.line('m', faf, m)
        for n, l in labs.items(): B.fix(n, l)
        B.fix('MAPt', 'D1.1 IKL', at=m)
        # 視認進入の経路（VPT）：MAPt から左旋回して 222° で 1.8NM、RWY22 へ
        pen = B.pen(m, 277); pen.R = 0.6; pen.direct(dest(B.thr('22'), B.t(42), 1.8), 'L'); pen.go(B.thr('22')); B.put('m', pen)
        if ma == 'R':
            pen = B.pen(m, 277); pen.R = 0.9; turn_icpt(B, pen, 345, 'R', TTE, 15); pen.go(B.p('KASGA')); B.put('x', pen); kasga(B)
        else:
            ma_utibo(B, m, 277, 0, 'L', join=3.0)
        done(B)

    for nm in ('LDA W RWY22', 'LDA Z RWY22'):
        lda22(nm, [['BACON', 'BIBLO', 'BEAST', 'BONDO']], {'BACON': 'IAF 7000', 'BIBLO': '6000', 'BEAST': 'IF 5500', 'BONDO': 'FAF 5000'}, 'BONDO', 12.7, 'R')
    lda22('LDA X RWY22', [['DATUM', 'DYUKE', 'BONUS', 'BONDO']], {'DATUM': 'IAF 5000', 'DYUKE': '', 'BONUS': 'IF 5000', 'BONDO': 'FAF 5000'}, 'BONDO', 12.7, 'R')
    lda22('LDA Y RWY22', [['KAIHO', 'LD225', 'LD224', 'LD223', 'BALAN', 'TAYAS']], {'KAIHO': 'IAF 4000', 'LD225': '', 'LD224': '', 'LD223': '', 'BALAN': 'IF', 'TAYAS': 'FAF 3000'}, 'TAYAS', 6.4, 'L')

    # ---- RWY23
    for nm in ('ILS Z RWY23', 'LOC Z RWY23'):
        B = Proc(D, A, 'APP', nm, var=V)
        if nm[0] == 'I':
            faf, m = 'SAROB', B.thr('23')
        else:
            faf = 'SAVER'; m = dest(B.p('SAVER'), B.t(232), 8.2)
        B.line('m', 'STEAM', 'SWEET', 'SNAKE', 'SMILE'); B.line('m', 'NYLON', 'SMILE'); B.line('m', 'SMILE', faf, m)
        B.fix('STEAM', 'IAF 4000'); B.fix('SWEET', ''); B.fix('SNAKE', ''); B.fix('NYLON', 'IAF 4000'); B.fix('SMILE', 'IF 4000'); B.fix(faf, 'FAF')
        if nm[0] == 'L': B.fix('MAPt', 'D1.1 ITD', at=m)
        ma_utibo(B, m, 232, 1.0 if nm[0] == 'I' else 0.3, 'L', join=5.0); done(B)
    for nm in ('ILS Y or LOC Y RWY23',):
        B = Proc(D, A, 'APP', nm, var=V); m = dest(B.p('GUMIK'), B.t(232), 3.4)
        B.line('m', 'KAIHO', 'LD225', 'LD224', 'LD223', 'DAIYA', 'LUBBY', 'GUMIK', 'RW23')
        for n, l in {'KAIHO': 'IAF 4000', 'LD225': '', 'LD224': '', 'LD223': '', 'DAIYA': '2000', 'LUBBY': 'IF 1500', 'GUMIK': 'FAF 1500'}.items(): B.fix(n, l)
        B.fix('MAPt(LOC)', 'D1.1 ITD', at=m)
        ma_utibo(B, B.thr('23'), 232, 1.0, 'L', join=5.0); done(B)

    def lda23(nm, chain, labs, faf, dme_faf):
        B = Proc(D, A, 'APP', nm, var=V)
        m = dest(B.p(faf), B.t(277), dme_faf - 4.9)
        B.line('m', *chain); B.line('m', faf, m)
        for n, l in labs.items(): B.fix(n, l)
        B.fix('MAPt', 'D4.9 ITL', at=m)
        # VPT：MAPt から左旋回して 229° で 1.8NM、RWY23 へ
        pen = B.pen(m, 277); pen.R = 0.7; pen.direct(dest(B.thr('23'), B.t(49), 1.8), 'L'); pen.go(B.thr('23')); B.put('m', pen)
        ma_utibo(B, m, 277, 0, 'L', join=4.0); done(B)

    lda23('LDA W RWY23', ['DATUM', 'DARIO', 'DISCO', 'DANON', 'DEANE', 'DAMBO'], {'DATUM': 'IAF 4500', 'DARIO': '', 'DISCO': '4500', 'DANON': '4000', 'DEANE': 'IF', 'DAMBO': 'FAF 4000'}, 'DAMBO', 14.5)
    lda23('LDA X RWY23', ['BACON', 'DOYLE', 'DAMBO'], {'BACON': 'IAF 4000', 'DOYLE': 'IF 4000', 'DAMBO': 'FAF 4000'}, 'DAMBO', 14.5)
    lda23('LDA Y RWY23', ['KAIHO', 'LD225', 'LD224', 'DARKS', 'DOMEL'], {'KAIHO': 'IAF 4000', 'LD225': '', 'LD224': '', 'DARKS': 'IF', 'DOMEL': 'FAF 1800'}, 'DOMEL', 7.9)
    lda23('LDA Z RWY23', ['DATUM', 'DELCA', 'DEANE', 'DAMBO'], {'DATUM': 'IAF 4000', 'DELCA': '', 'DEANE': 'IF 4000', 'DAMBO': 'FAF 4000'}, 'DAMBO', 14.5)

    # ---- SID・STAR
    def dep(B, rid, alt_nm):
        return B.dep(rid, alt_nm, R=1.0)

    def via178(B, pen, label_to):
        pen.go(B.p(label_to))

    visip = B.rd(TTE, 178, 28.1)
    for nm in ('VISIP', 'ISOGO'):
        B = Proc(D, A, 'SID', nm, var=V)
        visip = B.rd(TTE, 178, 28.1)
        for rid in ('16R', '16L'):
            pen = dep(B, rid, 0.5); go_dme(B, pen, TTE, 7.0); turn_icpt(B, pen, 208, 'R', TTE, 178, 40); pen.go(visip); B.put('m', pen)
        pen = dep(B, '05', 1.8); pen.turn_to_hdg(B.t(100), 'R'); go_dme(B, pen, TTE, 9.0); turn_icpt(B, pen, 223, 'R', TTE, 178, 40); pen.go(visip); B.put('m', pen)
        for rid in ('34R', '34L', '04'):
            pen = dep(B, rid, 1.2)
            if nm == 'VISIP':
                pen.turn_to_hdg(B.t(100), 'R'); go_dme(B, pen, TTE, 9.0); turn_icpt(B, pen, 223, 'R', TTE, 178, 40)
            else:
                pen.direct(B.rd(TTE, 178, 4.0), 'L')
            pen.go(visip); B.put('m', pen)
        B.fix('VISIP', '≥9000' if nm == 'VISIP' else '', at=visip)
        if nm == 'VISIP':
            B.fix('D9.0 TTE', '', at=B.rd(TTE, 100, 9.0))
        else:
            d33 = B.rd(TTE, 178, 33.0)
            B.line('t', visip, d33, 'XAC'); B.line('t', visip, 'UTIBO')
            B.fix('XAC', 'OSHIMA'); B.fix('UTIBO', 'CHIKURA')
        done(B)

    B = Proc(D, A, 'SID', 'SEKIYADO', var=V)
    sye = B.p('SYE')
    for rid in ('34R', '34L', '04'):
        pen = dep(B, rid, 1.2); pen.turn_to_hdg(B.t(100), 'R'); go_dme(B, pen, TTE, 9.0); turn_icpt(B, pen, 17, 'L', 'SYE', 167, 40); pen.go(sye); B.put('m', pen)
    pen = Pen(B.dep_end('05'), B.t(59), R=1.0); go_dme(B, pen, TTE, 10.0); turn_icpt(B, pen, 17, 'L', 'SYE', 167, 40); pen.go(sye); B.put('m', pen)
    for rid in ('16R', '16L'):
        pen = dep(B, rid, 0.5); go_dme(B, pen, TTE, 11.8); B.put('m', pen)
    B.arc('m', TTE, 11.8, 158, 65, 'L')
    pen = Pen(B.rd(TTE, 65, 11.8), B.t(345), R=1.0); turn_icpt(B, pen, 17, 'R', 'SYE', 167, 40); pen.go(sye); B.put('m', pen)
    B.fix('SYE', '12000–FL150', at=sye); B.fix('R117 TTE', '≥6000', at=B.rd(TTE, 117, 11.8))
    done(B)

    B = Proc(D, A, 'STAR', 'SULPU-1S_1D  OLRAT-1A_1B', var=V)
    sulpu, olrat = B.rd(TTE, 37, 49.4), B.rd(TTE, 157, 56.8)
    B.line('m', sulpu, B.rd(TTE, 37, 22.0))
    B.arc('m', TTE, 22.0, 37, 155, 'R')
    r1 = arc_to_line(Proc(D, A, 'STAR', ''), 't', TTE, 22.0, 37, 'R', 'DOYLE', 277)
    B.line('t', B.rd(TTE, r1, 22.0), 'DOYLE')
    B.line('m', olrat, B.rd(TTE, 157, 22.0), 'ARLON')
    r2 = arc_to_line(B, 't', TTE, 22.0, 157, 'L', 'BONUS', 277)
    B.line('t', B.rd(TTE, r2, 22.0), 'BONUS')
    B.hold(sulpu, 217, 'R', leg=4.0); B.hold('BONUS', 277, 'R', leg=5.3); B.hold('DOYLE', 277, 'L', leg=5.5)
    B.hold(olrat, 274, 'R', leg=4.0)
    B.fix('SULPU', '11000', at=sulpu); B.fix('D28.0', '≥8000', at=B.rd(TTE, 37, 28.0)); B.fix('SAPTI', ''); B.fix('DOYLE', '1D'); B.fix('BONUS', '1B')
    B.fix('OLRAT', '10000', at=olrat); B.fix('ARLON', '1A')
    done(B)


# ------------------------------------------------------------------ RJAA 成田
def rjaa(D):
    V = -7.4   # NRE（GIINA・LAKES・INASY・SWAMP などの座標から 7.3〜7.5°W）
    A = 'RJAA'
    reg(D, A, {
        'ELGAR': ('353129.2N', '1404527.4E'), 'HARPS': ('352757.7N', '1404015.2E'), 'TYLER': ('352650.5N', '1403807.8E'),
        'GIINA': ('353120.7N', '1403259.2E'), 'UGVIN': ('353436.16N', '1403038.77E'), 'VIRGO': ('353618.78N', '1402924.99E'),
        'FIONA': ('352845.7N', '1404126.0E'), 'TEMIS': ('353201.7N', '1403424.8E'), 'CROWN': ('353943.73N', '1402853.00E'),
        'LAPIS': ('353437.27N', '1403233.16E'), 'NORMA': ('355900.8N', '1403254.0E'), 'LUNAR': ('355950.8N', '1402850.0E'),
        'GEMIN': ('355738.6N', '1402450.7E'), 'MARCH': ('360211.3N', '1401718.8E'), 'LARKS': ('360209.9N', '1401421.2E'),
        'METIS': ('355945.6N', '1401423.0E'), 'CYGNY': ('355545.17N', '1401717.76E'), 'CURIO': ('355949.2N', '1402655.1E'),
        'GLARE': ('360047.8N', '1401937.3E'), 'AMITY': ('355818.3N', '1401526.5E'), 'BIRDY': ('355236.92N', '1401934.27E'),
        'ACELA': ('360712.8N', '1401919.6E'), 'PIXUS': ('360708.5N', '1401035.2E'), 'BROOK': ('360214.2N', '1401039.1E'),
        'GOKOR': ('355628.14N', '1401450.78E'), 'KONAN': ('355758.8N', '1401345.0E'), 'TENAG': ('355323.17N', '1401705.07E'),
        'NRE': ('354656N', '1402145E'), 'HUC': ('361113N', '1402449E'),
    })
    for r in D['DB'][A]['rw']:
        D['PCD'][A]['RW' + r['id']] = r['t']
    NRE = 'NRE'
    TTEt = lambda mag: (mag - 8) % 360          # TTE のラジアル（8°W）

    def binks(B):
        B.hold(B.rd(NRE, 160, 40.0), 340, 'R', leg=6.0); B.fix('BINKS', '5000', at=B.rd(NRE, 160, 40.0))

    def ma_binks(B, pen):
        # ...via NRE R187 to GUMYO, turn left HDG157 to intercept TTE R110, via NRE R160 to BINKS and hold
        gumyo = B.rd(NRE, 187, 14.1)
        pen.go(gumyo); pen.turn_to_hdg(B.t(157), 'L')
        x = intercept_course(pen.p, pen.h, B.p('TTE'), TTEt(110))
        if x and gc(pen.p, x) < 30: pen.pts.append(x); pen.p = x; pen.h = TTEt(110)
        pen.go(B.rd(NRE, 160, 25.0)); pen.go(B.rd(NRE, 160, 40.0)); B.put('x', pen)
        binks(B); B.fix('GUMYO', '', at=gumyo)

    def ma34L(B, start, nm):
        # Climb to 1000FT on HDG337, turn left, climb to 6000FT via HDG142 to intercept NRE R187 to GUMYO...
        pen = B.pen(start, 337); pen.R = 1.0; pen.straight(nm)
        turn_icpt(B, pen, 142, 'L', NRE, 187)
        ma_binks(B, pen)

    def ma16R(B, start, nm):
        # Climb to 800FT on HDG157, turn right, climb to 6000FT via NRE R187 to GUMYO...
        pen = B.pen(start, 157); pen.R = 1.0; pen.straight(nm)
        pen.direct(B.rd(NRE, 187, 6.0), 'R')
        ma_binks(B, pen)

    def bospa(B):
        bo = B.p('BOSPA')
        B.L.append(['h', __import__('geo').hold(bo, (313 - 7.7) % 360, 'R', 4.0)]); B.fix('BOSPA', '8000')

    def ma_bospa(B, start, hdg, nm, turn, hdg2):
        # ...turn (right/left) HDG to intercept NRE R095 to BOSPA and hold
        pen = B.pen(start, hdg); pen.R = 1.0; pen.straight(nm)
        turn_icpt(B, pen, hdg2, turn, NRE, 95, 40)
        pen.go(B.p('BOSPA')); B.put('x', pen); bospa(B)

    def back(B, r, nm, crs):
        return dest(B.thr(r), B.t(crs + 180), nm)

    # ---- RWY34L
    init34L = [['m', 'ELGAR', 'HARPS', 'GIINA'], ['m', 'TYLER', 'GIINA']]
    lab34L = {'ELGAR': 'IAF 4000', 'HARPS': '', 'TYLER': 'IAF 4000', 'GIINA': 'IF 4000'}
    B = mk(D, A, 'ILS RWY34L', V, init34L + [['m', 'GIINA', 'UGVIN', 'RW34L']], dict(lab34L, UGVIN='FAF 4000'))
    ma34L(B, B.thr('34L'), 1.5); done(B)
    B = mk(D, A, 'LOC RWY34L', V, init34L, dict(lab34L, VIRGO='FAF 3244'))
    m = back(B, '34L', 0.4, 337); B.line('m', 'GIINA', 'VIRGO', m); B.fix('MAPt', 'D0.6 IYQ', at=m)
    ma34L(B, m, 1.4); done(B)
    B = mk(D, A, 'VOR RWY34L', V, init34L, dict(lab34L, VIRGO='FAF 3244'))
    m = B.rd(NRE, 157, 2.7); B.line('m', 'GIINA', 'VIRGO', m); B.fix('MAPt', 'D2.7 NRE', at=m)
    ma34L(B, m, 1.5); done(B)

    # ---- RWY34R
    init34R = [['m', 'ELGAR', 'FIONA', 'TEMIS'], ['m', 'TYLER', 'TEMIS']]
    lab34R = {'ELGAR': 'IAF 5000', 'FIONA': '', 'TYLER': 'IAF 5000', 'TEMIS': 'IF 5000'}
    B = mk(D, A, 'ILS Y or LOC RWY34R', V, init34R + [['m', 'TEMIS', 'CROWN', 'RW34R']], dict(lab34R, CROWN='FAF 3000'))
    B.fix('MAPt(LOC)', 'D0.8 ITJ', at=back(B, '34R', 0.6, 337))
    ma_bospa(B, B.thr('34R'), 337, 1.2, 'R', 140); done(B)
    B = mk(D, A, 'ILS Z RWY34R', V, init34R + [['m', 'TEMIS', 'LAPIS', 'RW34R']], dict(lab34R, LAPIS='FAF 5000'))
    ma_bospa(B, B.thr('34R'), 337, 1.2, 'R', 140); done(B)

    # ---- RWY16L
    def lakes(B):
        lk = B.p('LAKES'); B.L.append(['h', __import__('geo').hold(lk, (282 - 8) % 360, 'L', 5.8)]); B.fix('LAKES', 'IAF 6000')

    B = mk(D, A, 'ILS Z RWY16L', V, [['m', 'NORMA', 'LUNAR', 'MARCH', 'LARKS', 'METIS', 'CYGNY', 'RW16L'], ['m', 'GEMIN', 'MARCH']],
           {'NORMA': 'IAF 6000', 'LUNAR': '5000', 'MARCH': '3000', 'LARKS': '', 'GEMIN': 'IAF 4000', 'METIS': 'IF 3000', 'CYGNY': 'FAF 3000'})
    ma_bospa(B, B.thr('16L'), 157, 0.8, 'L', 60); done(B)
    B = mk(D, A, 'ILS Y or LOC Y RWY16L', V, [['m', 'NORMA', 'CURIO', 'GLARE', 'AMITY', 'BIRDY', 'RW16L'], ['m', 'GEMIN', 'GLARE']],
           {'NORMA': 'IAF 6000', 'CURIO': '4000', 'GLARE': '', 'GEMIN': 'IAF 4000', 'AMITY': 'IF 3000', 'BIRDY': 'FAF 1800'})
    B.fix('MAPt(LOC)', 'D0.7 ITM', at=back(B, '16L', 0.5, 157))
    ma_bospa(B, B.thr('16L'), 157, 0.8, 'L', 60); done(B)
    B = Proc(D, A, 'APP', 'ILS X or LOC X RWY16L', var=V)
    lakes(B); B.arc('m', NRE, 12.8, 39, 343, 'L')
    B.line('m', B.rd(NRE, 343, 12.8), 'BIRDY', 'RW16L')
    B.fix('INASY', 'IF 3000', at=B.rd(NRE, 343, 12.8)); B.fix('BIRDY', 'FAF 1800'); B.fix('MAPt(LOC)', 'D0.7 ITM', at=back(B, '16L', 0.5, 157))
    ma_bospa(B, B.thr('16L'), 157, 0.8, 'L', 60); done(B)

    # ---- RWY16R
    B = mk(D, A, 'ILS Z RWY16R(CAT II & III)', V, [['m', 'NORMA', 'ACELA', 'PIXUS', 'BROOK', 'GOKOR', 'RW16R'], ['m', 'GEMIN', 'ACELA']],
           {'NORMA': 'IAF 6000', 'GEMIN': 'IAF 6000', 'ACELA': '6000–7000', 'PIXUS': '4000', 'BROOK': '', 'GOKOR': 'FAF 4000'})
    B.fix('KOALA', 'IF 4000', at=dest(B.p('GOKOR'), B.t(337), 3.0))
    ma16R(B, B.thr('16R'), 1.3); done(B)
    for nm in ('ILS Y or LOC RWY16R(CAT II & III)', 'VOR RWY16R'):
        B = mk(D, A, nm, V, [['m', 'NORMA', 'CURIO', 'GLARE', 'KONAN'], ['m', 'GEMIN', 'GLARE']],
               {'NORMA': 'IAF 6000', 'CURIO': '4000', 'GLARE': '', 'GEMIN': 'IAF 4000', 'KONAN': 'IF 3000', 'TENAG': 'FAF 2733'})
        lakes(B); B.arc('m', NRE, 12.8, 39, 337, 'L')
        if nm[0] == 'I':
            B.line('m', 'KONAN', 'TENAG', 'RW16R'); B.fix('MAPt(LOC)', 'D0.6 IKF', at=back(B, '16R', 0.4, 157)); ma16R(B, B.thr('16R'), 1.3)
        else:
            m = B.p(NRE); B.line('m', 'KONAN', 'TENAG', m); B.fix('MAPt', 'NRE', at=m); ma16R(B, m, 1.0)
        done(B)

    # ---- SID
    def d34L(B):
        # Climb via NRE R337 to 6.0DME, turn right HDG100 until crossing NRE R036, turn right HDG160 to intercept NRE R103 to NRE
        pen = Pen(B.dep_end('34L'), B.rwy('34L')['b'], R=1.2); pen.go(B.rd(NRE, 337, 6.0)); pen.turn_to_hdg(B.t(100), 'R')
        c = B.p(NRE); r36 = B.t(36)
        for _ in range(200):
            q = dest(pen.p, pen.h, 0.1)
            if adiff(brg(c, q), r36) > 0: break
            pen.pts.append(q); pen.p = q
        turn_icpt(B, pen, 160, 'R', NRE, 103); pen.go(c); return pen

    def d16R(B):
        pen = Pen(B.dep_end('16R'), B.rwy('16R')['b'], R=1.5); pen.go(B.rd(NRE, 157, 14.0)); return pen

    B = Proc(D, A, 'SID', 'AKAGI', var=V)
    akagi = B.rd(NRE, 326, 48.7)
    pen = d16R(B); pen.direct(B.p(NRE), 'R'); pen.go(akagi); B.put('m', pen)
    pen = d34L(B); B.put('m', pen)
    B.fix('LOPIA', '≥12000', at=B.rd(NRE, 326, 7.2)); B.fix('YAOKO', '≥FL180', at=B.rd(NRE, 326, 25.7)); B.fix('AKAGI', '', at=akagi)
    done(B)
    B = Proc(D, A, 'SID', 'SAKURA', var=V)
    tetra = B.rd(NRE, 271, 4.8)
    pen = d16R(B); turn_icpt(B, pen, 60, 'L', NRE, 129); pen.go(B.p(NRE)); pen.go(tetra); B.put('m', pen)
    pen = d34L(B); pen.go(tetra); B.put('m', pen)
    B.line('t', tetra, 'TTE', 'SZE')
    B.fix('TETRA', '≥12000', at=tetra); B.fix('TTE', '≥FL200'); B.fix('SZE', 'SHIZUOKA')
    done(B)
    B = Proc(D, A, 'SID', 'SUNNS', var=V)
    rousy, sunns = B.rd(NRE, 138, 37.6), B.rd(NRE, 138, 89.4)
    pen = d16R(B); turn_icpt(B, pen, 108, 'L', NRE, 138); pen.go(sunns); B.put('m', pen)
    pen = Pen(B.dep_end('34L'), B.rwy('34L')['b'], R=1.2); pen.go(B.rd(NRE, 337, 6.0)); pen.direct(B.p(NRE), 'R'); pen.go(sunns); B.put('m', pen)
    B.fix('ROUSY', '≥7000', at=rousy); B.fix('SUNNS', '≥FL190', at=sunns)
    done(B)

    # ---- STAR
    swamp, dante, simak = B.rd(NRE, 22, 33.4), B.rd(NRE, 22, 21.0), B.rd(NRE, 95, 21.0)
    bo, bk = B.rd(NRE, 95, 35.3), B.rd(NRE, 160, 40.0)

    def common(B):
        B.L.append(['h', __import__('geo').hold(swamp, B.t(202), 'L', 6.6)]); binks(B)
        B.L.append(['h', __import__('geo').hold(bo, (313 - 7.7) % 360, 'R', 4.0)])
        B.fix('SWAMP', '', at=swamp); B.fix('DANTE', '≥11000', at=dante); B.fix('SIMAK', '≥9000', at=simak); B.fix('BOSPA', '≥8000', at=bo)

    B = Proc(D, A, 'STAR', 'NORTH', var=V)
    B.line('m', swamp, dante); B.arc('m', NRE, 21.0, 22, 95, 'R')
    B.line('m', bo, simak, B.rd(NRE, 95, 12.8)); B.arc('m', NRE, 12.8, 95, 39, 'L')
    B.line('m', bk, B.rd(NRE, 160, 21.0)); B.arc('m', NRE, 21.0, 160, 95, 'L')
    common(B); B.fix('LAKES', '≥6000'); done(B)
    B = Proc(D, A, 'STAR', 'SOUTH', var=V)
    B.line('m', swamp, dante); B.arc('m', NRE, 21.0, 22, 157, 'R')
    B.line('m', bo, simak)
    B.line('m', B.rd(NRE, 157, 21.0), 'GIINA'); B.line('t', B.rd(NRE, 153, 21.0), 'TEMIS')
    for rad, fx, st in ((157, 'GIINA', 'm'), (153, 'TEMIS', 't')):
        pen = B.pen(bk, 7); pen.R = 1.0
        x = intercept_course(pen.p, pen.h, B.p(NRE), B.t(rad))
        if x: pen.pts.append(x); pen.p = x
        pen.direct(B.p(fx), 'L'); B.put(st, pen)
    B.hold('GIINA', 337, 'L', leg=4.9); B.hold('TEMIS', 333, 'R', leg=5.9)
    common(B); B.fix('GIINA', '4000 (ALFA)'); B.fix('TEMIS', '≥5000 (BRAVO)'); done(B)


# ------------------------------------------------------------------ RJAH 百里
def rjah(D):
    V = -8
    A = 'RJAH'
    reg(D, A, {'HUC': ('361113N', '1402449E'), 'GOT': ('364441N', '1402058E'), 'IXE': ('370856N', '1405832E'),
               'CVT': ('354336N', '1404800E'), 'MXT': ('382414N', '1411332E'),
               'OVGOB': ('360555.11N', '1402243.74E'), 'IDKUS': ('360510.76N', '1402239.02E'), 'IDBIR': ('360508.96N', '1402247.06E'),
               'UKLEV': ('361634.99N', '1402812.39E'), 'REBIB': ('361644.61N', '1402747.65E'), 'ORERU': ('361713.46N', '1402400.84E')})
    for r in D['DB'][A]['rw']:
        D['PCD'][A]['RW' + r['id']] = r['t']
    H = 'HUC'
    nakah, taiyo = B0 = None, None
    P = Proc(D, A, 'APP', '', var=V)
    nakah, taiyo = P.rd(H, 2, 15.0), P.rd(H, 81, 26.0)

    def h_nakah(B):
        B.hold(nakah, 182, 'L', leg=5.0); B.fix('NAKAH', 'IAF 7000/4000', at=nakah)

    def h_taiyo(B):
        B.hold(taiyo, 261, 'L', leg=9.0); B.fix('TAIYO', 'IAF 3000', at=taiyo)

    def ma_taiyo(B, start, hdg, nm, turn):
        # Climb to 600/700FT on HDG, turn right/left to 3000FT via HUC R081 to TAIYO and hold
        pen = B.pen(start, hdg); pen.R = 1.0; pen.straight(nm)
        pen.direct(B.rd(H, 81, 2.5), turn); pen.go(taiyo); B.put('x', pen); h_taiyo(B)

    def ma_nakah(B, start, hdg, nm, turn, hdg2=None):
        pen = B.pen(start, hdg); pen.R = 1.0; pen.straight(nm)
        if hdg2 is not None: turn_icpt(B, pen, hdg2, turn, H, 2, 20)
        else: pen.direct(B.rd(H, 2, 3.0), turn)
        pen.go(nakah); B.put('x', pen); h_nakah(B)

    def arc_ent(B, rad_out, nm, rad_arc, r, rad_to, turn):
        """HUC から rad_out で nm 出て、旋回して r DME のアークに乗り rad_to まで"""
        pen = B.pen(H, rad_out); pen.R = 1.5; pen.go(B.rd(H, rad_out, nm)); pen.direct(B.rd(H, rad_arc, r), turn); B.put('m', pen)
        B.arc('m', H, r, rad_arc, rad_to, turn)

    def back(B, r, nm, crs):
        return dest(B.thr(r), B.t(crs + 180), nm)

    buvdi = P.rd(H, 207, 12.0)
    # ---- RWY03R（ILS・LOC）
    B = Proc(D, A, 'APP', 'ILS X RWY03R', var=V)
    h_nakah(B); B.line('m', nakah, H); arc_ent(B, 115, 10.0, 150, 12.0, 207, 'R')
    B.line('m', buvdi, 'OVGOB', 'RW03R'); B.fix('BUVDI', 'IF 1500', at=buvdi); B.fix('OVGOB', 'FAF 1500')
    ma_nakah(B, B.thr('03R'), 28, 1.2, 'L'); done(B)
    for nm in ('ILS Y RWY03R', 'LOC Y RWY03R'):
        B = Proc(D, A, 'APP', nm, var=V)
        h_taiyo(B); B.line('m', taiyo, B.rd(H, 81, 12.0)); B.arc('m', H, 12.0, 81, 207, 'R')
        B.line('m', buvdi, 'OVGOB', 'RW03R'); B.fix('BUVDI', 'IF 1500', at=buvdi); B.fix('OVGOB', 'FAF 1500')
        if nm[0] == 'L': B.fix('MAPt', 'D0.7 IHY', at=back(B, '03R', 0.5, 28))
        ma_taiyo(B, B.thr('03R'), 28, 1.2, 'R'); done(B)
    for nm in ('ILS Z RWY03R', 'LOC Z RWY03R'):
        B = Proc(D, A, 'APP', nm, var=V)
        B.line('m', buvdi, 'OVGOB', 'RW03R'); B.fix('BUVDI', 'IF 1500', at=buvdi); B.fix('OVGOB', 'FAF 1500')
        if nm[0] == 'L': B.fix('MAPt', 'D0.7 IHY', at=back(B, '03R', 0.5, 28))
        ma_taiyo(B, B.thr('03R'), 28, 1.2, 'R'); done(B)

    # ---- VOR RWY03L / 03R（NAKAH から R116 に出て 13DME アーク）
    for nm in ('VOR RWY03L', 'VOR RWY03R'):
        B = Proc(D, A, 'APP', nm, var=V)
        h_nakah(B); B.line('m', nakah, H); arc_ent(B, 116, 11.0, 150, 13.0, 204, 'R')
        m = B.rd(H, 204, 1.1)
        B.line('m', B.rd(H, 204, 13.0), B.p(dms('360524.20N', '1402247.54E')), m)
        B.fix('IF', 'D13.0 1500', at=B.rd(H, 204, 13.0)); B.fix('FAF', 'D6.1 1500', at=dms('360524.20N', '1402247.54E')); B.fix('MAPt', 'D1.1 HUC', at=m)
        ma_nakah(B, m, 24, 0.3, 'L'); done(B)
    # ---- TACAN RWY03L / 03R（TAIYO から R081 で 12DME アーク）
    for nm, rad, ifn, faf, mp in (('TACAN RWY03L', 204, 'UKDIS', 'IDKUS', 1.3), ('TACAN RWY03R', 203, 'NUTRI', 'IDBIR', 1.3)):
        B = Proc(D, A, 'APP', nm, var=V)
        h_taiyo(B); B.line('m', taiyo, B.rd(H, 81, 12.0)); B.arc('m', H, 12.0, 81, rad, 'R')
        m = B.rd(H, rad, mp); B.line('m', B.rd(H, rad, 12.0), faf, m)
        B.fix(ifn, 'IF 1900', at=B.rd(H, rad, 12.0)); B.fix(faf, 'FAF 1829'); B.fix('MAPt', 'D1.3 HUC', at=m)
        ma_taiyo(B, m, (rad + 180) % 360, 0.8, 'R'); done(B)

    # ---- RWY21L / 21R
    for nm, rad, faf in (('VOR RWY21L', 38, ('361601.00N', '1402813.67E')), ('VOR RWY21R', 32, ('361615.20N', '1402739.82E'))):
        B = Proc(D, A, 'APP', nm, var=V)
        h_nakah(B); B.arc('m', H, 15.0, 2, rad, 'R')
        m = B.rd(H, rad, 1.0); f = dms(*faf)
        B.line('m', B.rd(H, rad, 15.0), B.rd(H, rad, 11.0), f, m)
        B.fix('IF', 'D11.0 2000', at=B.rd(H, rad, 11.0)); B.fix('FAF', 'D5.5', at=f); B.fix('MAPt', 'D1.0 HUC', at=m)
        # Turn right, climb on HDG047 to intercept and proceed via HUC R002 to NAKAH
        pen = B.pen(m, (rad + 180) % 360); pen.R = 0.9; turn_icpt(B, pen, 47, 'R', H, 2); pen.go(nakah); B.put('x', pen); h_nakah(B)
        done(B)
    for nm, rad, ifn, faf, mp in (('TACAN RWY21L', 35, 'MAVGO', 'UKLEV', 1.5), ('TACAN RWY21R', 32, 'DOTUR', 'REBIB', 1.5)):
        B = Proc(D, A, 'APP', nm, var=V)
        h_taiyo(B); B.line('m', taiyo, B.rd(H, 81, 11.0)); B.arc('m', H, 11.0, 81, rad, 'L')
        m = B.rd(H, rad, mp); B.line('m', B.rd(H, rad, 11.0), faf, m)
        B.fix(ifn, 'IF 2500', at=B.rd(H, rad, 11.0)); B.fix(faf, 'FAF 1930'); B.fix('MAPt', 'D1.5 HUC', at=m)
        ma_taiyo(B, m, (rad + 180) % 360, 1.2, 'L'); done(B)
    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    h_nakah(B); m = B.rd(H, 2, 1.0)
    B.line('m', nakah, B.rd(H, 2, 11.0), 'ORERU', m)
    B.fix('LUVMI', 'IF 2000', at=B.rd(H, 2, 11.0)); B.fix('ORERU', 'FAF 1500'); B.fix('MAPt', 'D1.0 HUC', at=m)
    ma_taiyo(B, m, 182, 1.0, 'L'); done(B)
    B = Proc(D, A, 'APP', 'VOR B', var=V)
    h_nakah(B); f = dms('361713.40N', '1402401.99E')
    B.line('m', nakah, f, H); B.fix('FAF', 'D6.0', at=f); B.fix('MAPt', 'HUC', at=B.p(H))
    pen = B.pen(H, 182); pen.R = 0.9; turn_icpt(B, pen, 47, 'R', H, 2); pen.go(nakah); B.put('x', pen)
    done(B)

    # ---- SID
    def dep03(B, nm=0.8):
        return B.dep('03R', nm, R=0.9)

    def dep21(B, nm=0.8):
        return B.dep('21L', nm, R=0.9)

    B = Proc(D, A, 'SID', 'GOPVU', var=V)
    gopvu = B.rd(H, 47, 32.5)
    pen = dep03(B); turn_icpt(B, pen, 80, 'R', H, 47); pen.go(gopvu); B.put('m', pen)
    pen = dep21(B); turn_icpt(B, pen, 2, 'L', H, 47); pen.go(gopvu); B.put('m', pen)
    B.line('t', gopvu, 'GOT'); B.fix('GOPVU', '≤10000', at=gopvu); B.fix('D8.0 HUC', '≤8000', at=B.rd(H, 47, 8.0)); B.fix('GOT', 'DAIGO')
    done(B)
    B = Proc(D, A, 'SID', 'NAKAH', var=V)
    pen = dep03(B); pen.direct(B.rd(H, 2, 4.0), 'L'); pen.go(nakah); B.put('m', pen)
    pen = dep21(B); turn_icpt(B, pen, 47, 'R', H, 2); pen.go(nakah); B.put('m', pen)
    B.fix('NAKAH', '', at=nakah); B.fix('D7.7 HUC', '≤7000', at=B.rd(H, 2, 7.7)); done(B)
    B = Proc(D, A, 'SID', 'OGITU E OGITU W', var=V)
    ogitu = B.rd(H, 33, 30.0)
    pen = dep03(B); x = intercept_course(pen.p, pen.h, B.p(H), B.t(33))
    if x and gc(pen.p, x) < 3: pen.pts.append(x); pen.p = x
    pen.go(ogitu); B.put('m', pen)
    pen = dep21(B); turn_icpt(B, pen, 348, 'L', H, 33); pen.go(ogitu); B.put('m', pen)      # OGITU EAST
    pen = dep21(B); turn_icpt(B, pen, 63, 'R', H, 33); pen.go(ogitu); B.put('m', pen)       # OGITU WEST
    B.line('t', ogitu, 'IXE'); B.line('t', ogitu, 'MXT')
    B.line('t', ogitu, B.rd(H, 33, 35.2)); B.arc('t', H, 35.2, 33, 3, 'L')
    pen = Pen(ogitu, B.t(33), R=2.0); pen.turn_to_hdg(B.t(146), 'R')
    x = intercept_course(pen.p, pen.h, B.p('CVT'), (11 - 7) % 360)
    if x: pen.pts.append(x); pen.p = x
    pen.go(B.p('CVT')); B.put('t', pen)
    B.fix('OGITU', '≤10000', at=ogitu); B.fix('OKUJI', '≥9000', at=B.rd(H, 3, 35.2)); B.fix('IXE', 'IWAKI'); B.fix('MXT', 'MATSUSHIMA'); B.fix('CVT', 'CHOSHI')
    done(B)
    B = Proc(D, A, 'STAR', 'DAIGO', var=V)
    ugsix = B.rd(H, 35, 26.0)
    B.line('m', 'GOT', ugsix); B.arc('m', H, 26.0, 35, 81, 'R'); h_taiyo(B); B.fix('UGSIX', '≥6000', at=ugsix); B.fix('GOT', 'DAIGO')
    done(B)


# ------------------------------------------------------------------ RJTY 横田（米軍）
def rjty(D):
    V = -8
    A = 'RJTY'
    Y = 'YOK'
    for r in D['DB'][A]['rw']:
        D['PCD'][A]['RW' + r['id']] = r['t']
    P0 = Proc(D, A, 'APP', '', var=V)
    imotu, breee, timap = P0.rd(Y, 280, 15.0), P0.rd(Y, 178, 18.0), P0.rd(Y, 3, 18.0)

    def ma18(B):
        # Climb to 4000 on YOK TACAN R-178 to BREEE and hold
        B.line('x', 'RW18', Y, breee); B.hold(breee, 358, 'R', leg=6.0); B.fix('BREEE', '4000', at=breee)

    def ma36(B):
        # Climb to 4200, intercept YOK TACAN R-003 to TIMAP and hold
        B.line('x', 'RW36', Y, timap); B.hold(timap, 183, 'L', leg=6.0); B.fix('TIMAP', '4200', at=timap)

    def h_imotu(B):
        B.hold(imotu, 100, 'L', leg=4.0); B.fix('IMOTU', 'IAF 18000/15000', at=imotu)

    B = Proc(D, A, 'APP', 'HI-ILS Y or LOC Y RWY18', var=V)
    h_imotu(B); B.arc('m', Y, 15.0, 280, 357, 'R')
    B.line('m', 'ULENI', 'SETEE', 'STRAZ', 'RW18'); ma18(B)
    B.fix('KAVEV', '4200', at=B.rd(Y, 340, 15.0)); B.fix('ULENI', 'IF 4200'); B.fix('SETEE', '3200'); B.fix('STRAZ', 'FAF 2100'); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY18', var=V)
    B.hold('ULENI', 177, 'L', leg=6.0); B.line('m', 'ULENI', 'SETEE', 'STRAZ', 'RW18'); ma18(B)
    B.fix('ULENI', 'IAF 10000/4200'); B.fix('SETEE', '3200'); B.fix('STRAZ', 'FAF 2100'); done(B)
    B = Proc(D, A, 'APP', 'HI-ILS Y or LOC Y RWY36', var=V)
    tidem = B.rd(Y, 200, 15.0)
    h_imotu(B); B.arc('m', Y, 15.0, 280, 200, 'L')
    B.line('m', tidem, 'OKURA', 'JENEL', 'RW36'); ma36(B)
    B.fix('TIDEM', '4000', at=tidem); B.fix('OKURA', 'IF 4000'); B.fix('JENEL', 'FAF 2300'); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY36', var=V)
    B.hold('OKURA', 358, 'R', leg=6.0); B.line('m', 'OKURA', 'JENEL', 'RW36'); ma36(B)
    B.fix('OKURA', 'IAF 10000/4000'); B.fix('JENEL', 'FAF 2300'); done(B)
    B = Proc(D, A, 'APP', 'RNAV(GPS) RWY18', var=V)
    B.hold('BODAI', 177, 'L', leg=4.0); B.line('m', 'BODAI', 'RISSA', 'HANIV', 'RW18')
    pen = B.pen('RW18', 170); pen.R = 1.2; pen.straight(2.0); pen.direct(B.p('MESTR'), None); B.put('x', pen)
    B.hold('MESTR', 357, 'R', leg=4.0)
    B.fix('BODAI', 'IAF 4200'); B.fix('RISSA', 'FAF 2500'); B.fix('HANIV', '1360'); B.fix('MESTR', '4000'); done(B)
    B = Proc(D, A, 'APP', 'RNAV(GPS) RWY36', var=V)
    B.hold('MESTR', 357, 'R', leg=4.0); B.line('m', 'WHILY', 'MESTR', 'KARMN', 'FONUD', 'RW36')
    pen = B.pen('RW36', 350); pen.R = 1.2; pen.straight(2.0); pen.direct(B.p('BODAI'), None); B.put('x', pen)
    B.hold('BODAI', 177, 'L', leg=4.0)
    B.fix('WHILY', 'IAF 4000'); B.fix('MESTR', 'IF/IAF 4000'); B.fix('KARMN', 'FAF 2200'); B.fix('FONUD', '1360'); B.fix('BODAI', '4200'); done(B)

    B = Proc(D, A, 'SID', 'BREEE', var=V)
    pen = B.dep('18', 0.5); pen.go(breee); B.put('m', pen); B.fix('BREEE', '≤11000', at=breee); done(B)
    B = Proc(D, A, 'SID', 'FUSSA - RNAV', var=V)
    pen = B.dep('18', 0.5); pen.go(breee); B.put('m', pen); B.fix('BREEE', '≤11000', at=breee); done(B)
    B = Proc(D, A, 'SID', 'KANTO - RNAV', var=V)
    pen = B.dep('36', 0.5); pen.go(timap); B.put('m', pen); B.fix('TIMAP', '≤13000', at=timap); done(B)
    B = Proc(D, A, 'SID', 'TIMAP', var=V)
    pen = B.dep('36', 6.0, R=1.5); turn_icpt(B, pen, 20, 'R', Y, 3); pen.go(timap); B.put('m', pen); B.fix('TIMAP', '≤13000', at=timap); done(B)
    B = Proc(D, A, 'SID', 'BUSYU', var=V)
    busyu = B.rd(Y, 283, 27.1)
    pen = B.dep('18', 1.5, R=2.0); turn_icpt(B, pen, 323, 'R', Y, 283, 30); pen.go(busyu); B.put('m', pen)
    pen = B.dep('36', 1.5, R=2.0); turn_icpt(B, pen, 253, 'L', Y, 283, 30); pen.go(busyu); B.put('m', pen)
    B.fix('BUSYU', '≥13400', at=busyu); done(B)


# ------------------------------------------------------------------ RJTA 厚木
def rjta(D):
    V = -7.5   # NJA（YOK・ESDUS の座標から）
    A = 'RJTA'
    fill_rw(D, A)
    reg(D, A, {'NJA': ('352644N', '1392714E'), 'PUKUK': ('352237.90N', '1392705.48E'), 'ESDUS': ('352049.58N', '1392554.11E')})
    N = 'NJA'
    P0 = Proc(D, A, 'APP', '', var=V)
    syona, rumed, adket = P0.rd(N, 219, 11.0), P0.rd(N, 188, 11.0), P0.rd(N, 198, 11.0)

    def h_syona(B):
        B.hold(syona, 39, 'L', leg=5.0); B.fix('SYONA', 'IAF 3600', at=syona)

    def ma(B, start, crs):
        # Climb on HDG（RWY01 は HDG007／TACAN は R018）to 1000FT, turn right to intercept NJA R188 to RUMED, NJA 11.0DME clockwise ARC to SYONA
        pen = B.pen(start, crs); pen.R = 1.2; pen.straight(2.2); pen.direct(B.rd(N, 188, 1.5), 'R'); pen.go(rumed); B.put('x', pen)
        B.arc('x', N, 11.0, 188, 219, 'R'); h_syona(B)

    for nm in ('ILS Y or LOC Y RWY 01', 'ILS Z or LOC Z RWY 01'):
        B = Proc(D, A, 'APP', nm, var=V)
        h_syona(B); B.arc('m', N, 11.0, 219, 188, 'L')
        B.line('m', rumed, 'PUKUK', 'RW01'); B.fix('RUMED', 'IF 2000', at=rumed); B.fix('PUKUK', 'FAF 1500')
        B.fix('MAPt(LOC)', 'D0.6 NJA', at=dest(B.thr('01'), B.t(187), 0.5)); ma(B, B.thr('01'), 7); done(B)
    B = Proc(D, A, 'APP', 'TACAN RWY 01', var=V)
    h_syona(B); B.arc('m', N, 11.0, 219, 198, 'L')
    m = B.rd(N, 198, 0.9)
    B.line('m', adket, 'ESDUS', m); B.fix('ADKET', 'IF 2000', at=adket); B.fix('ESDUS', 'FAF 2090'); B.fix('MAPt', 'D0.9 NJA', at=m)
    ma(B, m, 18); done(B)

    B = Proc(D, A, 'SID', 'YOKOTA', var=V)
    yok = B.p('YOK')
    pen = Pen(B.thr('01'), B.rwy('01')['b'], R=1.5); go_dme(B, pen, N, 6.0); pen.direct(B.rd(N, 352, 10.5), None); pen.go(yok); B.put('m', pen)
    pen = B.dep('19', 0.8, R=1.5); pen.go(B.rd(N, 190, 9.0)); pen.direct(B.rd(N, 155, 7.0), 'L'); pen.go(B.p(N)); pen.go(yok); B.put('m', pen)
    B.fix('D10.5 NJA', '≥3000', at=B.rd(N, 352, 10.5)); B.fix('YOK', '≥9000'); done(B)
    B = Proc(D, A, 'SID', 'ZUSHI', var=V)
    zushi = B.rd(N, 179, 23.6)
    pen = Pen(B.thr('01'), B.rwy('01')['b'], R=1.3); go_dme(B, pen, N, 6.0); pen.direct(B.rd(N, 352, 10.5), None); pen.go(B.rd(N, 352, 13.0)); pen.direct(B.p(N), 'R'); pen.go(zushi); B.put('m', pen)
    pen = B.dep('19', 0.8, R=1.5); pen.go(B.rd(N, 190, 9.0)); pen.direct(B.rd(N, 179, 13.0), 'L'); pen.go(zushi); B.put('m', pen)
    B.fix('ZUSHI', '', at=zushi); B.fix('D10.5 NJA', '≥3000', at=B.rd(N, 352, 10.5)); done(B)


# ------------------------------------------------------------------ RJTJ 入間
def rjtj(D):
    V = -8
    A = 'RJTJ'
    fill_rw(D, A)
    reg(D, A, {'YLT': ('355024N', '1392454E')})
    Y = 'YLT'
    P0 = Proc(D, A, 'APP', '', var=V)
    f12 = P0.rd(Y, 50, 12.0)

    def ma(B, m, inb, turn):
        # At 1.8/1.3DME prior to YLT, turn left/right, climb via YLT R050 to 12DME fix and hold
        pen = B.pen(m, inb); pen.R = 1.0; pen.direct(B.rd(Y, 50, 2.0), turn); pen.go(f12); B.put('x', pen)
        B.hold(f12, 230, 'L', leg=5.0); B.fix('R050/12DME', '3000', at=f12)

    for nm, rad, iaf, iafn, d_iaf, dm in (('HI-TACAN RWY 17', 340, 30.0, 'JOSHU', 40.0, 1.8), ('TACAN RWY 17', 340, 15.0, 'OGAWA', 20.0, 1.8)):
        B = Proc(D, A, 'APP', nm, var=V)
        ia = B.rd(Y, rad, iaf); m = B.rd(Y, rad, dm)
        B.hold(ia, 160, 'R', leg=d_iaf - iaf); B.line('m', ia, B.rd(Y, rad, 8.0), m)
        B.fix(iafn, 'IAF', at=ia); B.fix('8DME', 'FAF 3000', at=B.rd(Y, rad, 8.0)); B.fix('MAPt', '%.1fDME' % dm, at=m)
        ma(B, m, 160, 'L'); done(B)
    B = Proc(D, A, 'APP', 'HI-TACAN RWY 35', var=V)
    tomei = B.rd(Y, 180, 30.0); m = B.rd(Y, 172, 1.3)
    B.line('m', tomei, B.rd(Y, 172, 20.0), B.rd(Y, 172, 8.0), m)
    B.fix('TOMEI', 'IAF 10000', at=tomei); B.fix('8DME', 'FAF 2500', at=B.rd(Y, 172, 8.0)); B.fix('MAPt', '1.3DME', at=m)
    ma(B, m, 352, 'R'); done(B)
    B = Proc(D, A, 'APP', 'TACAN RWY 35', var=V)
    kanai = B.rd(Y, 172, 15.0); m = B.rd(Y, 172, 1.3)
    B.hold(kanai, 352, 'L', leg=5.0); B.line('m', kanai, B.rd(Y, 172, 8.0), m)
    B.fix('KANAI', 'IAF 4000', at=kanai); B.fix('8DME', 'FAF 2500', at=B.rd(Y, 172, 8.0)); B.fix('MAPt', '1.3DME', at=m)
    ma(B, m, 352, 'R'); done(B)

    supax = P0.rd(Y, 20, 10.0)

    def to_supax(B):
        pen = B.dep('17', 1.0, R=1.2); turn_icpt(B, pen, 335, 'L', Y, 20); pen.go(supax); B.put('m', pen)
        pen = B.dep('35', 1.0, R=1.2); pen.direct(B.rd(Y, 20, 3.0), 'R'); pen.go(supax); B.put('m', pen)

    B = Proc(D, A, 'SID', 'IRUMA REVERSAL  BUSYU  HATSU', var=V)
    to_supax(B)
    pen = Pen(supax, B.t(20), R=2.0); pen.direct(B.p(Y), 'R'); B.put('m', pen)
    B.line('t', Y, B.rd(Y, 273, 30.1)); B.line('t', Y, B.rd(Y, 183, 52.0))
    B.fix('SUPAX', '', at=supax); B.fix('YLT', '≥6000', at=B.p(Y)); B.fix('BUSYU', '≤FL160', at=B.rd(Y, 273, 30.1)); B.fix('HATSU', '≤8000', at=B.rd(Y, 183, 52.0))
    done(B)
    B = Proc(D, A, 'SID', 'SUPAX  HATAR', var=V)
    to_supax(B)
    hatar = B.rd(Y, 25, 31.4)
    pen = Pen(supax, B.t(20), R=1.5); x = intercept_course(pen.p, B.t(40), B.p(Y), B.t(25))
    if x: pen.pts.append(x); pen.p = x
    pen.go(hatar); B.put('t', pen)
    B.fix('SUPAX', '', at=supax); B.fix('HATAR', '≤12000', at=hatar); done(B)


# ------------------------------------------------------------------ RJTC 立川
def rjtc(D):
    V = -8
    A = 'RJTC'
    fill_rw(D, A)
    reg(D, A, {'TNT': ('354300N', '1392358E'), 'VALMO': ('353941.93N', '1392440.42E'), 'TAVAX': ('354317.56N', '1392738.17E')})
    T = 'TNT'
    B = Proc(D, A, 'APP', 'TACAN RWY01', var=V)
    anobu = B.rd(T, 178, 5.4); m = B.rd(T, 178, 0.6)
    B.hold(anobu, 358, 'R', leg=2.6); B.line('m', anobu, 'VALMO', m)
    pen = B.pen(m, 358); pen.R = 0.6; pen.straight(0.4); pen.direct(B.rd(T, 178, 1.5), 'R'); pen.go(anobu); B.put('x', pen)
    B.fix('ANOBU', 'IF 1900', at=anobu); B.fix('VALMO', 'FAF 1553'); B.fix('MAPt', 'D0.6 TNT', at=m); done(B)
    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    orogu, ankal = B.rd(T, 92, 8.0), B.rd(T, 152, 4.5)
    B.line('m', orogu, 'TAVAX', T)
    pen = B.pen(T, 272); pen.R = 0.8; pen.direct(B.rd(T, 152, 1.5), 'L'); pen.go(ankal); B.put('x', pen)
    B.hold(ankal, 332, 'R', leg=3.5)
    B.fix('OROGU', 'IF 2800', at=orogu); B.fix('TAVAX', 'FAF 1400'); B.fix('MAPt', 'TNT', at=B.p(T)); B.fix('ANKAL', '3000', at=ankal); done(B)

    B = Proc(D, A, 'SID', 'EDARR', var=V)
    edarr = B.rd(T, 152, 11.8)
    pen = B.dep('01', 0.6, R=1.0); turn_icpt(B, pen, 197, 'R', T, 152); pen.go(edarr); B.put('m', pen)
    pen = B.dep('19', 1.5, R=1.0); pen.direct(B.rd(T, 152, 5.0), 'L'); pen.go(edarr); B.put('m', pen)
    B.fix('EDARR', '', at=edarr); done(B)
    B = Proc(D, A, 'SID', 'OMIYA', var=V)
    omiya = B.rd(T, 46, 15.5)
    pen = B.dep('01', 0.8, R=1.0); pen.direct(B.rd(T, 46, 4.0), 'R'); pen.go(omiya); B.put('m', pen)
    pen = B.dep('19', 1.2, R=0.9); turn_icpt(B, pen, 1, 'L', T, 46); pen.go(omiya); B.put('m', pen)
    B.fix('OMIYA', '', at=omiya); done(B)


# ------------------------------------------------------------------ RJTL 下総
def rjtl(D):
    V = -7
    A = 'RJTL'
    fill_rw(D, A)
    reg(D, A, {'SHT': ('354807N', '1400035E'), 'JOBAN': ('355416.43N', '1400034.98E'), 'USIKU': ('355507.56N', '1400051.20E'),
               'JDT': ('363101N', '1395232E')})
    S = 'SHT'
    P0 = Proc(D, A, 'APP', '', var=V)
    aseki, tohne, tsuga = P0.rd(S, 9, 17.0), P0.rd(S, 346, 17.0), P0.rd(S, 155, 14.1)
    bando = dest(P0.p('JOBAN'), P0.t(6), 5.0)

    def iafs(B, join, crs):
        B.hold(aseki, 189, 'L', leg=5.0); B.hold(tohne, 166, 'R', leg=5.0)
        B.line('m', aseki, join)
        r = arc_to_line(B, 'm', S, 17.0, 346, 'R', join, crs)
        B.line('m', B.rd(S, r, 17.0), join)
        B.fix('ASEKI', 'IAF 4000', at=aseki); B.fix('TOHNE', 'IAF 3000', at=tohne)

    def ma_tohne(B, start, hdg, nm):
        pen = B.pen(start, hdg); pen.R = 1.0; pen.straight(nm); pen.direct(B.rd(S, 346, 3.0), 'R'); pen.go(tohne); B.put('x', pen)

    def ma_tsuga(B, start, hdg, nm):
        pen = B.pen(start, hdg); pen.R = 1.0; pen.straight(nm); turn_icpt(B, pen, 100, 'L', S, 155); pen.go(tsuga); B.put('x', pen)
        B.hold(tsuga, 335, 'R', leg=4.9); B.fix('TSUGA', '1700', at=tsuga)

    for nm in ('ILS Y or LOC Y RWY19', 'ILS Z or LOC Z  RWY19'):
        B = Proc(D, A, 'APP', nm, var=V)
        iafs(B, bando, 186)
        B.line('m', bando, 'JOBAN', 'RW19'); B.fix('BANDO', 'IF 1600', at=bando); B.fix('JOBAN', 'FAF 2000'); B.fix('MAPt(LOC)', 'D1.0 SHT', at=B.rd(S, 9, 1.0))
        if 'Y' in nm.split()[1]: ma_tsuga(B, B.thr('19'), 186, 1.0)
        else: ma_tohne(B, B.thr('19'), 186, 1.0)
        done(B)
    B = Proc(D, A, 'APP', 'TACAN RWY19', var=V)
    iafs(B, aseki, 189)
    B.line('m', aseki, 'USIKU', S); B.fix('USIKU', 'FAF 2232'); B.fix('MAPt', 'SHT', at=B.p(S))
    ma_tohne(B, S, 189, 1.0); done(B)

    def dep19(B, nm):
        pen = B.dep('19', 0.6, R=1.0); go_dme(B, pen, S, nm); return pen

    def dep01(B, nm):
        pen = B.dep('01', 0.6, R=1.0); go_dme(B, pen, S, nm); return pen

    def to_016(B, d_end):
        pen = dep01(B, 2.0); pen.direct(B.rd(S, 16, 4.0), None); pen.go(B.rd(S, 16, d_end)); B.put('m', pen)
        pen = dep19(B, 2.5); turn_icpt(B, pen, 331, 'L', S, 16); pen.go(B.rd(S, 16, d_end)); B.put('m', pen)

    B = Proc(D, A, 'SID', 'KOGAR', var=V)
    to_016(B, 24.6); B.arc('m', S, 24.6, 16, 329, 'L')
    B.fix('D23.5', '≥5000', at=B.rd(S, 16, 23.5)); B.fix('KOGAR', '', at=B.rd(S, 329, 24.6)); done(B)
    B = Proc(D, A, 'SID', 'UTSUNOMIYA', var=V)
    gamar = B.rd(S, 16, 23.5)
    to_016(B, 23.5); B.line('m', gamar, 'JDT')
    B.fix('GAMAR', '≥5000', at=gamar); B.fix('JDT', ''); done(B)
    B = Proc(D, A, 'SID', 'TSUGA', var=V)
    pen = dep01(B, 2.0); turn_icpt(B, pen, 200, 'R', S, 155); pen.go(tsuga); B.put('m', pen)
    pen = B.dep('19', 1.0, R=1.0); turn_icpt(B, pen, 120, 'L', S, 155); pen.go(tsuga); B.put('m', pen)
    B.fix('TSUGA', '≥3000', at=tsuga); done(B)
    B = Proc(D, A, 'SID', 'WEST', var=V)
    omiya = B.rd(S, 297, 21.3)
    pen = B.dep('01', 3.0, R=1.0); turn_icpt(B, pen, 252, 'L', S, 297); pen.go(omiya); B.put('m', pen)
    pen = dep19(B, 2.5); pen.direct(B.p(S), 'L'); pen.go(omiya); B.put('m', pen)
    B.fix('OMIYA', '', at=omiya); B.fix('SHT', '≥2000', at=B.p(S)); done(B)


# ------------------------------------------------------------------ RJTK 木更津
def rjtk(D):
    V = -7
    A = 'RJTK'
    fill_rw(D, A)
    reg(D, A, {'KZT': ('352349N', '1395416E'), 'TET': ('345815N', '1395017E')})
    K = 'KZT'
    B = Proc(D, A, 'APP', 'TACAN RWY02', var=V)
    amaha, kruri, m = B.rd(K, 188, 11.0), B.rd(K, 120, 10.0), B.rd(K, 188, 1.0)
    B.hold(amaha, 8, 'L', leg=4.0); B.line('m', amaha, B.rd(K, 188, 6.0), m)
    pen = B.pen(m, 8); pen.R = 1.0; pen.straight(0.8); pen.direct(B.rd(K, 120, 3.0), 'R'); pen.go(kruri); B.put('x', pen)
    B.hold(kruri, 300, 'L', leg=4.0)
    B.fix('AMAHA', 'IF 2500', at=amaha); B.fix('EGAWA', 'FAF 1400', at=B.rd(K, 188, 6.0)); B.fix('MAPt', 'D1.0 KZT', at=m); B.fix('KRURI', '2500', at=kruri)
    done(B)

    def d02(B):
        pen = B.dep('02', 0.4, R=1.2); x = B.rd(K, 35, 1.1); pen.go(x); pen.go(B.rd(K, 35, 7.8)); return pen

    B = Proc(D, A, 'SID', 'KOSKA', var=V)
    koska = B.rd(K, 248, 17.7)
    pen = d02(B); pen.direct(B.p(K), 'R'); pen.go(koska); B.put('m', pen)
    B.fix('D7.8 KZT', '≥2000', at=B.rd(K, 35, 7.8)); B.fix('KOSKA', '', at=koska); done(B)
    B = Proc(D, A, 'SID', 'TSUGA', var=V)
    tsuga = B.rd(K, 53, 17.8)
    pen = d02(B); turn_icpt(B, pen, 100, 'R', K, 53); pen.go(tsuga); B.put('m', pen)
    pen = B.dep('20', 0.4, R=1.2); pen.go(B.rd(K, 188, 7.4)); pen.direct(B.p(K), 'R'); pen.go(tsuga); B.put('m', pen)
    B.fix('D7.8 KZT', '≥2000', at=B.rd(K, 35, 7.8)); B.fix('D7.4 KZT', '≥2000', at=B.rd(K, 188, 7.4)); B.fix('TSUGA', '', at=tsuga); done(B)
    B = Proc(D, A, 'STAR', 'TATEYAMA', var=V)
    amaha = B.rd(K, 188, 11.0)
    B.line('m', 'TET', amaha); B.fix('TET', '≥4000'); B.fix('AMAHA', '2500', at=amaha); done(B)


# ------------------------------------------------------------------ RJTU 宇都宮
def rjtu(D):
    V = -8
    A = 'RJTU'
    fill_rw(D, A)
    reg(D, A, {'JDT': ('363101N', '1395232E'), 'RINTU': ('362728.33N', '1395130.90E')})
    J = 'JDT'
    B = Proc(D, A, 'APP', 'TACAN RWY01', var=V)
    ipnax, obmap, m = B.rd(J, 174, 8.7), B.rd(J, 201, 8.7), B.rd(J, 201, 0.6)
    B.hold(ipnax, 354, 'R', leg=3.3); B.arc('m', J, 8.7, 174, 201, 'R'); B.line('m', obmap, 'RINTU', m)
    pen = B.pen(m, 21); pen.R = 1.0; pen.straight(0.6); pen.direct(B.rd(J, 174, 2.0), 'R'); pen.go(ipnax); B.put('x', pen)
    B.fix('IPNAX', 'IAF 3000', at=ipnax); B.fix('OBMAP', 'IF 2000', at=obmap); B.fix('RINTU', 'FAF 1313'); B.fix('MAPt', 'D0.6 JDT', at=m); done(B)

    B = Proc(D, A, 'SID', 'KOGAR  MIKRA', var=V)
    kogar, mikra = B.rd(J, 209, 25.4), B.rd(J, 22, 33.0)
    pen = B.dep('01', 1.5, R=1.0); turn_icpt(B, pen, 164, 'L', J, 209); pen.go(kogar); B.put('m', pen)
    pen = B.dep('19', 1.0, R=1.0); pen.direct(B.rd(J, 209, 4.0), 'R'); pen.go(kogar); B.put('m', pen)
    pen = B.dep('01', 1.5, R=1.0); pen.direct(B.rd(J, 360, 3.0), 'L'); pen.go(B.rd(J, 360, 17.6)); B.put('m', pen)
    pen = B.dep('19', 1.0, R=1.2); turn_icpt(B, pen, 30, 'R', J, 360); pen.go(B.rd(J, 360, 17.6)); B.put('m', pen)
    B.arc('m', J, 17.6, 360, 22, 'R'); B.line('m', B.rd(J, 22, 17.6), mikra)
    B.fix('KOGAR', '', at=kogar); B.fix('MIKRA', '', at=mikra); B.fix('D7.0 JDT', '≤4000', at=B.rd(J, 360, 7.0)); done(B)
    B = Proc(D, A, 'SID', 'UTSUNOMIYA REVERSAL', var=V)
    d6 = B.rd(J, 30, 6.0)
    pen = B.dep('01', 1.5, R=1.0); pen.direct(B.rd(J, 30, 3.0), 'R'); pen.go(d6); pen.R = 1.5; pen.direct(B.p(J), 'R'); B.put('m', pen)
    pen = B.dep('19', 1.0, R=1.2); turn_icpt(B, pen, 345, 'L', J, 30); pen.go(d6); B.put('m', pen)
    B.fix('4000FT', 'R030', at=d6); B.fix('JDT', ''); done(B)
    B = Proc(D, A, 'STAR', 'IPNAX', var=V)
    ipnax = B.rd(J, 174, 8.7); B.line('m', J, ipnax); B.hold(ipnax, 354, 'R', leg=3.3); B.fix('IPNAX', '≥3000', at=ipnax); done(B)


# ------------------------------------------------------------------ RJTE 館山
def rjte(D):
    V = -8
    A = 'RJTE'
    fill_rw(D, A)
    reg(D, A, {'TET': ('345815N', '1395017E'), 'UKAKU': ('345255.22N', '1395337.94E')})
    T = 'TET'
    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    sapim, olsas, lulku, m = B.rd(T, 190, 11.0), B.rd(T, 160, 11.0), B.rd(T, 340, 10.0), B.rd(T, 340, 1.0)
    B.hold(sapim, 10, 'R', leg=4.0); B.arc('m', T, 11.0, 190, 160, 'L'); B.line('m', olsas, 'UKAKU', T, m)
    B.line('x', m, lulku); B.hold(lulku, 160, 'R', leg=3.0)
    B.fix('SAPIM', 'IAF 1500', at=sapim); B.fix('OLSAS', 'IF 1500', at=olsas); B.fix('UKAKU', 'FAF 1500'); B.fix('MAPt', 'D1.0 TET', at=m); B.fix('LULKU', '2400', at=lulku)
    done(B)
    B = Proc(D, A, 'SID', 'TATEYAMA REVERSAL', var=V)
    d64 = B.rd(T, 311, 6.4)
    pen = B.dep('09', 0.6, R=1.3); turn_icpt(B, pen, 266, 'L', T, 311); pen.go(d64); B.put('m', pen)
    pen = B.dep('27', 0.6, R=1.0); turn_icpt(B, pen, 340, 'R', T, 311); pen.go(d64); B.put('m', pen)
    pen = Pen(d64, B.t(311), R=1.3); pen.direct(B.p(T), 'L'); B.put('m', pen)
    B.fix('D6.4 TET', '≤3000', at=d64); B.fix('TET', ''); done(B)


def proc_turn(B, nav, out_mag, nm, turn, inb_mag, through, R=1.3):
    """nav から out_mag で nm 出て、turn の向きに回り、through を通る inb_mag のコースに乗る（ベースターン・方式旋回）"""
    pen = B.pen(nav, out_mag); pen.R = R; pen.straight(nm)
    pen.turn_to_hdg(B.t(inb_mag + (30 if turn == 'R' else -30)), turn)
    x = intercept_course(pen.p, pen.h, B.p(through), B.t(inb_mag))
    if x and gc(pen.p, x) < 12:
        pen.pts.append(x); pen.p = x; pen.h = B.t(inb_mag)
    return pen


# ------------------------------------------------------------------ RJTO 大島
def rjto(D):
    V = -8
    A = 'RJTO'
    fill_rw(D, A)
    reg(D, A, {'OSE': ('344716N', '1392153E'), 'OPETA': ('344232.63N', '1391940.33E'), 'NONIV': ('344239.72N', '1391943.48E'),
               'HOLNI': ('344319.00N', '1391821.84E'), 'SCOLI': ('345207.74N', '1392320.34E'), 'SUNOD': ('345344.9N', '1392820.4E'),
               'TO350': ('344257.1N', '1391201.9E'), 'TO351': ('344003.3N', '1391103.7E'), 'TO352': ('343915.2N', '1391434.0E'),
               'GOMIM': ('343913.9N', '1391812.2E'), 'TO353': ('345211.7N', '1392357.8E'), 'TO354': ('345400.9N', '1391756.2E'),
               'TO355': ('344907.0N', '1391545.7E')})
    O = 'OSE'

    def h_ose(B, inb=65, t='R'):
        B.hold(O, inb, t, leg=4.0); B.fix('OSE', 'IAF 4000')

    def to_ose(B, pen, turn):
        pen.direct(B.p(O), turn); B.put('x', pen)

    B = Proc(D, A, 'APP', 'LOC Y RWY03', var=V)
    h_ose(B); pen = proc_turn(B, O, 230, 6.0, 'L', 27, 'OPETA'); B.put('m', pen)
    m = dest(B.p('OPETA'), B.t(27), 3.0)
    B.line('m', pen.p, 'OPETA', m); B.fix('OPETA', 'FAF 1515'); B.fix('MAPt', 'D2.3 IOS', at=m)
    pen = B.pen(m, 27); pen.R = 1.0; pen.straight(1.5); to_ose(B, pen, 'L'); done(B)
    B = Proc(D, A, 'APP', 'LOC Z RWY03', var=V)
    m = dest(B.p('NONIV'), B.t(27), 3.0)
    B.line('m', 'SUNOD', 'TO350'); B.line('m', O, 'TO350'); B.line('m', 'TO355', O)
    B.line('m', 'TO350', 'TO351', 'TO352', 'GOMIM', 'NONIV', m)
    B.line('x', m, 'TO353', 'TO354', 'TO355', O); B.hold(O, 294, 'L', leg=3.5)
    for n, l in {'SUNOD': 'IAF 5000', 'OSE': 'IAF/MAHF 4000', 'TO350': '1900', 'TO351': '', 'TO352': '', 'GOMIM': 'IF 1500', 'NONIV': 'FAF 1475', 'TO353': 'MATF', 'TO354': '', 'TO355': ''}.items():
        B.fix(n, l)
    B.fix('MAPt', 'D2.1 IOS', at=m); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    h_ose(B); pen = proc_turn(B, O, 246, 6.0, 'L', 44, 'HOLNI'); B.put('m', pen)
    m = B.rd(O, 224, 1.9)
    B.line('m', pen.p, 'HOLNI', m); B.fix('HOLNI', 'FAF 1200'); B.fix('MAPt', 'D1.9 OSE', at=m)
    pen = B.pen(m, 44); pen.R = 1.0; pen.go(B.p(O)); pen.go(B.rd(O, 44, 4.8)); to_ose(B, pen, 'L'); done(B)
    B = Proc(D, A, 'APP', 'VOR B', var=V)
    B.hold(O, 62, 'L', leg=4.0); B.fix('OSE', 'IAF 4000')
    pen = proc_turn(B, O, 33, 6.0, 'R', 201, 'SCOLI'); B.put('m', pen)
    m = B.rd(O, 21, 0.9)
    B.line('m', pen.p, 'SCOLI', m); B.fix('SCOLI', 'FAF 1200'); B.fix('MAPt', 'D0.9 OSE', at=m)
    pen = B.pen(m, 201); pen.R = 1.0; pen.direct(B.rd(O, 271, 2.0), 'R'); pen.go(B.rd(O, 271, 6.0)); to_ose(B, pen, 'R'); done(B)
    B = Proc(D, A, 'SID', 'OSHIMA REVERSAL', var=V)
    pen = B.dep('03', 1.5, R=1.2); pen.direct(B.p(O), 'L'); B.put('m', pen)
    pen = B.dep('21', 2.5, R=1.3); pen.direct(B.p(O), 'R'); B.put('m', pen)
    B.fix('OSE', '≥4000', at=B.p(O)); done(B)


# ------------------------------------------------------------------ RJTQ 三宅島
def rjtq(D):
    V = -7
    A = 'RJTQ'
    fill_rw(D, A)
    reg(D, A, {'MOE': ('340416N', '1393341E')})
    M = 'MOE'
    P0 = Proc(D, A, 'APP', '', var=V)
    rasya, scott, canon = P0.rd(M, 134, 17.0), P0.rd(M, 25, 20.0), P0.rd(M, 25, 10.0)

    def ma_rasya(B, m, hdg, turn):
        pen = B.pen(m, hdg); pen.R = 1.0; pen.direct(B.rd(M, 134, 3.0), turn); pen.go(rasya); B.put('x', pen)
        B.hold(rasya, 314, 'R', leg=5.0); B.fix('RASYA', '4000', at=rasya)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(M, 25, 4.0)
    B.hold(canon, 205, 'R', leg=5.0)
    B.line('m', scott, canon, m)
    B.line('m', rasya, B.rd(M, 134, 15.0)); B.arc('m', M, 15.0, 134, 33, 'L'); B.line('m', B.rd(M, 33, 15.0), canon)
    B.fix('SCOTT', '5000', at=scott); B.fix('CANON', '2500', at=canon); B.fix('MAPt', 'R025/D4.0', at=m)
    ma_rasya(B, m, 205, 'L'); done(B)
    B = Proc(D, A, 'APP', 'VOR B', var=V)
    m = B.rd(M, 207, 3.5)
    B.hold(M, 222, 'R', leg=4.0); B.fix('MOE', '4000')
    pen = proc_turn(B, M, 222, 9.0, 'L', 27, m); B.put('m', pen); B.line('m', pen.p, m); B.fix('MAPt', 'R207/D3.5', at=m)
    ma_rasya(B, m, 27, 'R'); done(B)
    B = Proc(D, A, 'SID', 'MIYAKE REVERSAL', var=V)
    pen = B.dep('02', 0.3, R=0.9); pen.direct(B.rd(M, 46, 2.0), 'R'); pen.go(B.rd(M, 46, 9.0)); pen.R = 2.0; pen.direct(B.p(M), 'R'); B.put('m', pen)
    pen = B.dep('20', 0.3, R=0.9); pen.direct(B.rd(M, 151, 2.0), 'L'); pen.go(B.rd(M, 151, 9.0)); pen.R = 2.0; pen.direct(B.p(M), 'L'); B.put('m', pen)
    B.fix('MOE', '≥5000', at=B.p(M)); done(B)


# ------------------------------------------------------------------ RJTH 八丈島
def rjth(D):
    V = -7
    A = 'RJTH'
    fill_rw(D, A)
    reg(D, A, {'HCE': ('330652N', '1394719E'), 'AKBEN': ('330909.53N', '1395329.25E')})
    H = 'HCE'

    def ma_loc(B, m):
        # Climb via HCE R254 to HCE 8.0DME, turn left, direct to HCE
        pen = B.pen(m, 254); pen.R = 1.2; pen.go(B.rd(H, 254, 8.0)); pen.direct(B.p(H), 'L'); B.put('x', pen)
        B.hold(H, 57, 'R', leg=4.0); B.fix('HCE', '5000')

    m26 = None
    for nm in ('LOC Y RWY26', 'LOC Z RWY26'):
        B = Proc(D, A, 'APP', nm, var=V)
        m = dest(B.p('AKBEN'), B.t(254), 4.5)
        if 'Y' in nm.split()[1]:
            B.hold(H, 57, 'R', leg=4.0)
            pen = proc_turn(B, H, 57, 8.0, 'R', 254, 'AKBEN', R=1.5); B.put('m', pen); B.line('m', pen.p, 'AKBEN', m)
            B.fix('HCE', 'IAF 5000')
        else:
            shell = dest(B.p('AKBEN'), B.t(74), 6.1)
            B.hold(shell, 254, 'R', leg=6.0); B.line('m', shell, 'AKBEN', m); B.fix('SHELL', 'IF 2000', at=shell)
        B.fix('AKBEN', 'FAF 2000'); B.fix('MAPt', 'D1.4 IHC', at=m)
        ma_loc(B, m); done(B)
    # 待機は HCE へのインバウンドが出発方向と同じ向き（A：065°右旋回、B：228°左旋回）。
    # B の基礎旋回は右回り。MAPt はチャートの位置（A は R050、B は R228 の約1NM北側＝R240）
    for nm, out, inb, mrad, turn, hold in (('VOR A  For RWY26', 65, 230, 50, 'L', (65, 'R')), ('VOR B  For RWY08', 228, 63, 240, 'R', (228, 'L'))):
        B = Proc(D, A, 'APP', nm, var=V)
        m = B.rd(H, mrad, 5.0)
        B.hold(H, hold[0], hold[1], leg=4.0); B.fix('HCE', 'IAF 5000')
        pen = proc_turn(B, H, out, 9.0, turn, inb, m, R=1.5); B.put('m', pen); B.line('m', pen.p, m); B.fix('MAPt', 'D5.0 HCE', at=m)
        # Turn right, climb via HCE R050/R228, turn right, proceed to HCE
        mr = 50 if mrad == 50 else 228
        pen = B.pen(m, inb); pen.R = 1.0; pen.direct(B.rd(H, mr, 7.0), 'R'); pen.go(B.rd(H, mr, 10.0)); pen.R = 1.5; pen.direct(B.p(H), 'R'); B.put('x', pen)
        done(B)
    B = Proc(D, A, 'SID', 'HACHIJO REVERSAL', var=V)
    pen = B.dep('08', 0.3, R=1.0); go_dme(B, pen, H, 3.0); turn_icpt(B, pen, 27, 'L', H, 57); pen.go(B.rd(H, 57, 9.0)); pen.R = 2.0; pen.direct(B.p(H), 'R'); B.put('m', pen)
    pen = B.dep('26', 0.3, R=1.0); go_dme(B, pen, H, 3.0); turn_icpt(B, pen, 211, 'L', H, 241); pen.go(B.rd(H, 241, 9.0)); pen.R = 2.0; pen.direct(B.p(H), 'L'); B.put('m', pen)
    B.fix('D9.0 R057', '≥3000', at=B.rd(H, 57, 9.0)); B.fix('D9.0 R241', '≥3000', at=B.rd(H, 241, 9.0)); B.fix('HCE', '≥5000', at=B.p(H)); done(B)


# ------------------------------------------------------------------ RJAN 新島・RJAZ 神津島・RJTF 調布（RNP）
def rjan(D):
    V = -8
    A = 'RJAN'
    fill_rw(D, A)
    reg(D, A, {'XAC': ('344244N', '1392450E')})
    B = Proc(D, A, 'SID', 'OSHIMA', var=V)
    pen = B.dep('11', 3.5, R=1.3); pen.direct(B.rd('XAC', 185, 12.0), 'L'); pen.go(B.p('XAC')); B.put('m', pen)
    pen = B.dep('29', 3.5, R=1.3); turn_icpt(B, pen, 80, 'R', 'XAC', 215, 40); pen.go(B.p('XAC')); B.put('m', pen)
    B.fix('XAC', 'OSHIMA'); done(B)


def rjaz(D):
    V = -7
    A = 'RJAZ'
    fill_rw(D, A)
    reg(D, A, {'KOUGA': ('342053.16N', '1391616.51E'), 'TENJO': ('341657.65N', '1391926.48E'), 'AZ950': ('341056.99N', '1391924.99E'),
               'TAKOU': ('341057.88N', '1391323.34E'), 'AZ951': ('341058.27N', '1390946.36E'), 'AZ952': ('341058.66N', '1390420.90E')})
    B = Proc(D, A, 'APP', 'RNP RWY29', var=V)
    B.line('m', 'KOUGA', 'TENJO', 'AZ950', 'TAKOU', 'AZ951')
    pen = B.pen('AZ951', 277); pen.go(B.p('AZ952')); pen.R = 1.5; pen.direct(B.p('KOUGA'), 'R'); B.put('x', pen)
    B.hold('KOUGA', 25, 'R', leg=3.0)
    for n, l in {'KOUGA': 'IAF/MAHF 5000', 'TENJO': '', 'AZ950': 'IF 2200', 'TAKOU': 'FAF 1890', 'AZ951': 'MAPt', 'AZ952': 'MATF'}.items():
        B.fix(n, l)
    done(B)


def rjtf(D):
    V = -8
    A = 'RJTF'
    reg(D, A, {'KOSKA': ('351520.97N', '1393515.08E'), 'ARENA': ('353025.64N', '1393658.73E'), 'DROMP': ('353616.02N', '1393508.39E'),
               'TF550': ('353921.64N', '1393201.24E')})
    B = Proc(D, A, 'APP', '', var=V)    # チャート名が空欄（RNP RWY35）
    B.line('m', 'KOSKA', 'ARENA', 'DROMP', 'TF550')
    pen = B.pen('TF550', 329); pen.R = 1.2; pen.straight(0.8); pen.direct(B.p('ARENA'), 'R'); pen.go(B.p('KOSKA')); B.put('x', pen)
    B.hold('KOSKA', 33, 'R', leg=3.0)
    for n, l in {'KOSKA': 'IAF/MAHF 3000', 'ARENA': 'IF 2000', 'DROMP': 'FAF 1701', 'TF550': 'MAPt'}.items():
        B.fix(n, l)
    done(B)


# ------------------------------------------------------------------ RJAW 硫黄島
def rjaw(D):
    V = -4
    A = 'RJAW'
    reg(D, A, {'IJT': ('244704N', '1411857E'), 'SASGA': ('244419.44N', '1411305.02E'), 'IKELU': ('244859.70N', '1412512.11E')})
    for r in D['DB'][A]['rw']:
        D['PCD'][A]['RW' + r['id']] = r['t']
    J = 'IJT'
    P0 = Proc(D, A, 'APP', '', var=V)
    topon, igori = P0.rd(J, 246, 11.0), P0.rd(J, 75, 11.0)

    def h_topon(B):
        B.hold(topon, 66, 'R', leg=6.0); B.fix('TOPON', '3000', at=topon)

    def h_igori(B):
        B.hold(igori, 255, 'R', leg=6.0); B.fix('IGORI', '3000', at=igori)

    B = Proc(D, A, 'APP', 'TACAN RWY07', var=V)
    m = B.rd(J, 246, 1.0)
    h_topon(B); B.line('m', topon, 'SASGA', m); B.line('x', m, J, igori); h_igori(B)
    B.fix('SASGA', 'FAF 2232'); B.fix('MAPt', 'D1.0 IJT', at=m); done(B)
    B = Proc(D, A, 'APP', 'TACAN RWY25', var=V)
    m = B.rd(J, 75, 1.9)
    h_igori(B); B.line('m', igori, 'IKELU', m); B.line('x', m, J, topon); h_topon(B)
    B.fix('IKELU', 'FAF 2043'); B.fix('MAPt', 'D1.9 IJT', at=m); done(B)

    nikop, vashu, kagun = P0.rd(J, 337, 50.0), P0.rd(J, 337, 80.5), P0.rd(J, 94, 42.3)
    B = Proc(D, A, 'SID', 'IWO  NIKOP', var=V)
    pen = B.dep('07', 1.0, R=1.2); turn_icpt(B, pen, 292, 'L', J, 337); pen.go(nikop); B.put('m', pen)
    pen = B.dep('25', 1.0, R=1.2); turn_icpt(B, pen, 22, 'R', J, 337); pen.go(nikop); B.put('m', pen)
    B.line('t', nikop, vashu); B.fix('NIKOP', '', at=nikop); B.fix('VASHU', '', at=vashu); done(B)
    B = Proc(D, A, 'SID', 'KAGUN', var=V)
    pen = B.dep('07', 1.0, R=1.2); x = intercept_course(pen.p, pen.h, B.p(J), B.t(94))
    if x and gc(pen.p, x) < 4: pen.pts.append(x); pen.p = x
    pen.go(kagun); B.put('m', pen)
    pen = B.dep('25', 1.0, R=1.2); turn_icpt(B, pen, 49, 'L', J, 94); pen.go(kagun); B.put('m', pen)
    B.fix('KAGUN', '', at=kagun); done(B)
    B = Proc(D, A, 'STAR', 'TOPON EAST  IGORI EAST', var=V)
    B.line('m', kagun, J, topon); B.line('t', B.rd(J, 94, 16.0), B.rd(J, 94, 16.0)); B.arc('t', J, 16.0, 94, 75, 'L'); B.line('t', B.rd(J, 75, 16.0), igori)
    B.fix('KAGUN', '', at=kagun); B.fix('TOPON', '≥3000', at=topon); B.fix('IGORI', '≥3000', at=igori); done(B)
    B = Proc(D, A, 'STAR', 'TOPON NORTH  IGORI NORTH', var=V)
    B.line('m', vashu, nikop, B.rd(J, 337, 11.0)); B.arc('m', J, 11.0, 337, 246, 'L'); B.arc('t', J, 11.0, 337, 75, 'R')
    B.fix('VASHU', '', at=vashu); B.fix('NIKOP', '', at=nikop); B.fix('TOPON', '≥3000', at=topon); B.fix('IGORI', '≥3000', at=igori); done(B)


REGION = [rjaf, rjtt, rjaa, rjah, rjty, rjta, rjtj, rjtc, rjtl, rjtk, rjtu, rjte, rjto, rjtq, rjth, rjan, rjaz, rjtf, rjaw]


def build(D):
    OUT.clear()
    for f in REGION:
        f(D)
    return OUT
