# 東北の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
# 位置は waypoint の座標（チャート・AIP）、VOR のラジアル／DME、滑走路の末端から作る。
from convlib import Proc
from geo import dest, brg, gc, Pen, intercept_course, adiff

OUT = []


def done(B):
    OUT.append(B.out())


# ------------------------------------------------------------------ RJSS 仙台
def rjss(D):
    V = -8   # SDE の局の偏差（チャートのOHSYU・BNCHOの座標から 7.5〜8.2°W）

    def mapt27(B):
        # MAPt = D0.6 ISD。ISD の DME は RWY27 末端から 0.2NM 内側（チャートの表：D0.2＝THR）→ 末端の手前 0.4NM、LOC の線上
        return dest(B.thr('27'), (B.rwy('27')['b'] + 180) % 360, 0.4)

    def loc27(B):
        return B.thr('27'), B.rwy('27')['b']          # ローカライザー（RWY27）の線

    def missed_r160(B, start, hdg_mag, climb_nm=1.8):
        # Climb to 600FT on HDG(または直進) → turn left, via SDE R160 to 3000FT, turn left direct to SDE
        pen = B.pen(start, hdg_mag); pen.straight(climb_nm)
        pen.turn_to_hdg(B.t(115), 'L')
        sde = B.p('SDE')
        x = intercept_course(pen.p, pen.h, sde, B.t(160))
        if x: pen.pts.append(x); pen.p = x; pen.h = B.t(160)
        # R160 上で 3000FT まで（チャートの破線は D7 付近で左旋回）
        d = gc(sde, pen.p)
        pen.straight(max(0.5, 6.5 - d))
        pen.direct(sde, 'L')
        B.put('x', pen)
        B.hold('SDE', 123, 'R')

    for name in ['ILS Y or LOC Y RWY27']:
        B = Proc(D, 'RJSS', 'APP', name, var=V)
        t27, b27 = loc27(B)
        # SDE から 112°で出て、D8.0 SDE までに左旋回し、LOC 270°に乗る
        pen = B.pen('SDE', 112); pen.straight(8.0)
        pen.turn_to_hdg(B.t(330), 'L')
        x = intercept_course(pen.p, pen.h, t27, (b27 + 180) % 360)
        if x: pen.pts.append(x); pen.p = x
        pen.go(B.p('SEKMO')); pen.go(mapt27(B))
        B.put('m', pen)
        B.line('m', mapt27(B), 'RW27')
        missed_r160(B, mapt27(B), 270, 1.2)
        B.fix('SDE', '3000'); B.fix('SEKMO', 'FAF 1500'); B.fix('MAPt', 'D0.6 ISD', at=mapt27(B))
        B.fix('D8.0 SDE', '旋回', at=B.rd('SDE', 112, 8.0))
        done(B)

    B = Proc(D, 'RJSS', 'APP', 'ILS Z or LOC Z RWY27', var=V)
    B.line('m', 'SNOOK', 'PULOM', 'OVRID', 'SEKMO', mapt27(B), 'RW27')
    pen = B.pen(mapt27(B), 271); pen.straight(1.8); pen.direct(B.p('SNOOK'), 'L'); B.put('x', pen)
    B.hold('SNOOK', 80, 'R'); B.hold('OVRID', 271, 'L')
    B.fix('SNOOK', 'IAF 4000'); B.fix('PULOM'); B.fix('OVRID', 'IF 1500'); B.fix('SEKMO', 'FAF 1500')
    B.fix('MAPt', 'D0.6 ISD', at=mapt27(B))
    done(B)

    for name, out, inb, faf, fafp, mapt in [
            ('VOR RWY27', 108, 265, 'OHSYU', [38.15650, 141.02470], ('rd', 'SDE', 85, 0.6)),
            ('VOR RWY30', 153, 311, 'BNCHO', [38.09346, 141.01035], ('rd', 'SDE', 131, 0.3))]:
        B = Proc(D, 'RJSS', 'APP', name, var=V)
        sde = B.p('SDE'); m = B.p(mapt)
        pen = B.pen('SDE', out); pen.straight(8.0)
        pen.turn_to_hdg(B.t(inb + 50), 'L')
        x = intercept_course(pen.p, pen.h, fafp, B.t(inb))
        if x: pen.pts.append(x); pen.p = x
        pen.go(fafp); pen.go(m)
        B.put('m', pen)
        missed_r160(B, m, inb, 1.0)
        B.fix('SDE', '3000'); B.fix(faf, 'FAF ' + ('1479' if inb == 265 else '1587'), at=fafp)
        B.fix('MAPt', '', at=m); B.fix('D8.0 SDE', '旋回', at=B.rd('SDE', out, 8.0))
        done(B)

    # ---- SID：RWY09／27／30 から SDE R120 に乗る（共通の出だし）
    def sid_start(B):
        sde = B.p('SDE'); r120 = B.t(120)
        # RWY09：D3.4 SDE まで滑走路方位、右旋回して R120 に乗る
        pen = B.pen(B.dep_end('09'), None); pen.h = B.rwy('09')['b']
        for _ in range(60):
            if gc(sde, pen.p) >= 3.4: break
            pen.straight(0.1)
        pen.turn_to_hdg(B.t(150), 'R')
        x = intercept_course(pen.p, pen.h, sde, r120)
        if x: pen.pts.append(x); pen.p = x; pen.h = r120
        B.put('m', pen)
        j09 = pen.p
        # RWY27・RWY30：500FT で左旋回して HDG 090、R120 に乗る
        ends = []
        for rid in ('27', '30'):
            pen = B.pen(B.dep_end(rid), None); pen.h = B.rwy(rid)['b']; pen.R = 0.9
            pen.straight(1.6)
            pen.turn_to_hdg(B.t(90), 'L')
            x = intercept_course(pen.p, pen.h, sde, r120)
            if x: pen.pts.append(x); pen.p = x
            B.put('m', pen); ends.append(pen.p)
        # RWY12：滑走路方位のまま SDE R120 に乗る（本文「Climb ... via SDE R120」）
        e12 = B.dep_end('12'); d12 = gc(sde, e12)
        q12 = B.rd('SDE', 120, d12 + 1.0)
        B.line('m', e12, q12); ends.append(q12)
        far = min([j09] + ends, key=lambda q: gc(sde, q))   # R120 は一番手前の合流点から描く
        return far

    B = Proc(D, 'RJSS', 'SID', 'IWAKI', var=V, R=1.7)
    j = sid_start(B)
    w = B.rd('SDE', 120, 19.6)
    B.line('m', j, w)
    pen = B.pen(w, 120); pen.direct(B.p('IXE'), 'R'); B.put('m', pen)
    B.fix('D19.6 SDE', '', at=w); B.fix('D46.7 IXE', '≥11000', at=B.rd('IXE', 24, 46.7)); B.fix('D28.0 IXE', '≥FL150', at=B.rd('IXE', 24, 28.0))
    B.fix('IXE', '指定高度'); B.fix('D3.4 SDE', '', at=B.rd('SDE', 82, 3.4))
    done(B)

    B = Proc(D, 'RJSS', 'SID', 'SENDAI', var=V, R=1.7)
    j = sid_start(B)
    w = B.rd('SDE', 120, 10.0)
    B.line('m', j, w)
    B.R = 2.2
    pen = B.pen(w, 120); pen.direct(B.p('SDE'), 'R'); B.put('m', pen)
    B.fix('D10.0 SDE', '', at=w); B.fix('SDE', '≥7000')
    done(B)




# ------------------------------------------------------------------ RJSN 新潟
def rjsn(D):
    V = -9   # GTC（AIBIS・BAJYO・OKESA の座標から 8.9〜9.1°W）
    A = 'RJSN'
    thr = lambda B: B.thr('28')
    mapt_loc = lambda B: dest(B.thr('28'), B.rwy('10')['b'], 0.5)     # D0.7 INC（THR から 0.5NM）

    def miss288(B, start):
        # Climb to 2000FT via GTC R288, turn right, direct to GTC and hold at 3000FT
        B.line('x', start, 'GTC')
        B.back('x', 'GTC', 288, 5.0, 'GTC', 'R', R=1.5)
        B.hold('GTC', 101, 'L')

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY28', var=V)
    m = mapt_loc(B)
    B.line('m', 'SHIUN', 'SIBAT'); B.line('m', [37.86361, 139.30714], 'SIBAT')
    B.line('m', 'KYOGA', [37.86361, 139.30714])
    B.line('m', 'SIBAT', 'RAISU', m, 'RW28'); miss288(B, m)
    # RNAV 待機（チャートの RNAV HLDG 枠）：SHIUN インバウンド 240° 右旋回、KYOGA インバウンド 326° 左旋回、どちらも 1 分
    B.hold('SHIUN', 240, 'R', 3.7); B.hold('KYOGA', 326, 'L', 3.5)
    for n, l, p in [('SHIUN', 'IAF 4000', None), ('KYOGA', 'IAF 6000', None), ('HYOKO', '4500', [37.86361, 139.30714]), ('SIBAT', 'IF 2000', [37.94861, 139.31239]), ('RAISU', 'FAF 1700', None), ('MAPt', 'D0.7 INC', m), ('GTC', '3000', None)]:
        B.fix(n, l, at=p)
    done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY28', var=V)
    m = mapt_loc(B)
    pen = B.tear('GTC', 82, 9.0, 'R', 281, 'RAISU', R=1.5); pen.go(B.p('RAISU')); pen.go(m); B.put('m', pen)
    B.line('m', m, 'RW28'); miss288(B, m)
    B.fix('GTC', '3000'); B.fix('D9.0 GTC', '旋回', at=B.rd('GTC', 82, 9.0)); B.fix('RAISU', 'FAF 1700'); B.fix('MAPt', 'D0.7 INC', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY28', var=V)
    m = B.rd('GTC', 108, 0.4)
    pen = B.tear('GTC', 87, 9.0, 'R', 288, 'BAJYO', R=1.5); pen.go(B.p('BAJYO')); pen.go(m); B.put('m', pen)
    miss288(B, m)
    B.fix('GTC', '3000'); B.fix('D9.0 GTC', '旋回', at=B.rd('GTC', 87, 9.0)); B.fix('BAJYO', 'FAF 1112'); B.fix('MAPt', 'D0.4 GTC', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY10', var=V)
    m = B.rd('GTC', 280, 0.9)
    pen = B.tear('GTC', 298, 10.0, 'L', 100, 'AIBIS', R=1.5); pen.go(B.p('AIBIS')); pen.go(m); B.put('m', pen)
    # Turn left, climb to 2000FT via GTC R028, turn left, direct to GTC and hold at 4000FT
    pen = B.pen(m, 100); pen.R = 1.0; pen.turn_to_hdg(B.t(60), 'L')
    x = intercept_course(pen.p, pen.h, B.p('GTC'), B.t(28))
    if x: pen.pts.append(x); pen.p = x; pen.h = B.t(28)
    pen.straight(max(0.5, 6.5 - gc(B.p('GTC'), pen.p))); pen.R = 1.5; pen.direct(B.p('GTC'), 'L'); B.put('x', pen)
    B.hold('GTC', 118, 'R')
    B.fix('GTC', '4000'); B.fix('D10.0 GTC', '旋回', at=B.rd('GTC', 298, 10.0)); B.fix('AIBIS', 'FAF 1658'); B.fix('MAPt', 'D0.9 GTC', at=m)
    done(B)

    # ---- SID
    B = Proc(D, A, 'SID', 'NIIGATA', var=V, R=1.0)
    for rid, nm, t in [('04', 0.3, 'L'), ('10', 1.6, 'L'), ('22', 2.6, 'L'), ('28', 2.3, 'R')]:
        pen = B.dep(rid, nm, R=1.0); pen.direct(B.p('GTC'), t); B.put('m', pen)
    B.fix('GTC', '≥3000')
    done(B)

    B = Proc(D, A, 'SID', 'OKESA', var=V, R=1.2)
    gtc, r290 = B.p('GTC'), B.t(290)
    joins = []
    for rid, nm, plan in [('04', 0.3, ('L', 245)), ('10', 1.6, ('L', 245)), ('22', 2.6, ('L', None)), ('28', 1.6, ('R', None))]:
        pen = B.dep(rid, nm, R=1.0)
        t, h = plan
        if h is not None:
            pen.turn_to_hdg(B.t(h), t); pen.straight(1.0); pen.turn_to_hdg(B.t(320), 'R')
        else:
            pen.turn_to_hdg(B.t(250 if t == 'L' else 320), t)
        x = intercept_course(pen.p, pen.h, gtc, r290)
        if x and gc(pen.p, x) < 15:
            pen.pts.append(x); pen.p = x
        B.put('m', pen); joins.append(pen.p)
    j = min(joins, key=lambda q: gc(gtc, q))
    ok = B.p('OKESA')
    B.line('m', j, ok)
    # NAEBA／HAKBA トランジション：OKESA から左旋回して GTC 32DME アークを反時計回り、R223／R244 で外へ
    for rad, dme, nm, lab in [(223, 50.5, 'NAEBA', 'NAEBA'), (244, 72.0, 'HAKBA', 'HAKBA')]:
        a0 = B.rd('GTC', 282, 32.0)
        pen = B.pen(ok, 290); pen.R = 2.0; pen.direct(a0, 'L'); B.put('t', pen)
        B.arc('t', 'GTC', 32.0, 282, rad + 2, 'L')
        B.line('t', B.rd('GTC', rad + 2, 32.0), B.rd('GTC', rad, 34.0), B.rd('GTC', rad, dme))
        B.fix(lab, '', at=B.rd('GTC', rad, dme))
    B.fix('OKESA', 'D25.0 GTC'); B.fix('GTC')
    done(B)


def build(D):
    OUT.clear()
    for f in (rjss, rjsn, rjsk, rjsa, rjsi, rjsc, rjsy, rjsr, rjsf, rjst, rjsh, rjso, rjsm):
        f(D)
    return OUT


# ------------------------------------------------------------------ RJSK 秋田
def rjsk(D):
    from convlib import dms
    V = -8.2   # UWE（YAESU・SEDMI の座標から 7.9〜8.4°W）
    A = 'RJSK'
    GAKKO, NYUTO, BIJIN, ENPES = dms('394338.9N', '1402411.8E'), dms('393950.3N', '1402547.6E'), dms('393052.6N', '1402425.6E'), dms('393550.9N', '1402511.0E')
    KYOWA, KAKNO = dms('393627.22N', '1401830.89E'), dms('393612.25N', '1402116.23E')
    YAESU, SEDMI = dms('393709.77N', '1400444.76E'), dms('393557.30N', '1402405.11E')
    mloc = lambda B: dest(B.thr('28'), B.rwy('10')['b'], 0.5)   # D0.7 IUW

    def miss_ils(B, m):
        # Climb to 800FT on HDG286°, via UWE R286 to UWE 4.8DME, turn right, direct to UWE, hold at 4000FT
        uwe = B.p('UWE')
        pen = B.pen(m, 286); pen.R = 1.2
        x = intercept_course(pen.p, pen.h, uwe, B.t(286))
        for _ in range(200):
            if gc(B.p('UWE'), pen.p) < 0.3 or pen.p[1] < uwe[1]: break
            pen.straight(0.1)
        pen.go(B.rd('UWE', 286, 4.8)); pen.direct(uwe, 'R'); B.put('x', pen)
        B.hold('UWE', 121, 'R')

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY28', var=V)
    m = mloc(B)
    B.line('m', GAKKO, NYUTO, ENPES); B.line('m', BIJIN, ENPES)
    B.line('m', ENPES, KYOWA, m, 'RW28'); miss_ils(B, m)
    B.hold(GAKKO, 249, 'R'); B.hold(BIJIN, 16, 'R')
    for n, l, p in [('GAKKO', 'IAF 5000', GAKKO), ('NYUTO', '3500', NYUTO), ('BIJIN', 'IAF 4200', BIJIN), ('ENPES', 'IF 2600', ENPES), ('KYOWA', 'FAF 1500', KYOWA), ('MAPt', 'D0.7 IUW', m), ('UWE', '4000', None)]:
        B.fix(n, l, at=p)
    done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY28', var=V)
    m = mloc(B)
    pen = B.tear('UWE', 121, 11.0, 'L', 286, KAKNO, R=1.5); pen.go(KAKNO); pen.go(m); B.put('m', pen)
    B.line('m', m, 'RW28'); miss_ils(B, m)
    B.fix('UWE', '4000'); B.fix('D11.0 UWE', '旋回', at=B.rd('UWE', 121, 11.0)); B.fix('KAKNO', 'FAF 2200', at=KAKNO); B.fix('MAPt', 'D0.7 IUW', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY10', var=V)
    m = B.rd('UWE', 280, 0.1)
    pen = B.tear('UWE', 263, 11.0, 'R', 100, YAESU, R=1.5); pen.go(YAESU); pen.go(m); B.put('m', pen)
    # Climb via UWE R100 to UWE 8.6DME, turn right, direct to UWE, hold at 4000FT
    pen = B.pen(m, 100); pen.go(B.rd('UWE', 100, 8.6)); pen.R = 1.5; pen.direct(B.p('UWE'), 'R'); B.put('x', pen)
    B.hold('UWE', 290, 'L')
    B.fix('UWE', '4000'); B.fix('D11.0 UWE', '旋回', at=B.rd('UWE', 263, 11.0)); B.fix('YAESU', 'FAF 2185', at=YAESU); B.fix('MAPt', '', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY28', var=V)
    m = B.rd('UWE', 104, 2.1)
    pen = B.tear('UWE', 118, 13.0, 'L', 284, SEDMI, R=1.5); pen.go(SEDMI); pen.go(m); B.put('m', pen)
    # Proceed to UWE, climb via UWE R284 to UWE 6.3DME, turn right, direct to UWE, hold at 4000FT
    pen = B.pen(m, 284); pen.go(B.p('UWE')); pen.go(B.rd('UWE', 284, 6.3)); pen.R = 1.3; pen.direct(B.p('UWE'), 'R'); B.put('x', pen)
    B.hold('UWE', 121, 'R')
    B.fix('UWE', '4000'); B.fix('D13.0 UWE', '旋回', at=B.rd('UWE', 118, 13.0)); B.fix('SEDMI', 'FAF 2864', at=SEDMI); B.fix('MAPt', 'D2.1 UWE', at=m)
    done(B)

    B = Proc(D, A, 'SID', 'YUWA REVERSAL', var=V)
    for rid, rad, t in [('10', 105, 'L'), ('28', 285, 'R')]:
        pen = B.dep(rid, 1.9, R=1.5)
        x = intercept_course(pen.p, B.t(rad), B.p('UWE'), B.t(rad))
        pen.go(B.rd('UWE', rad, 10.8)); pen.direct(B.p('UWE'), t); B.put('m', pen)
        B.fix('D10.8 UWE', '', at=B.rd('UWE', rad, 10.8))
    B.fix('UWE', '≥6000')
    done(B)


# ------------------------------------------------------------------ RJSA 青森
def rjsa(D):
    from convlib import dms
    V = -9   # MRE（NOLAG・BYOBU・NEBTA の座標から 8.8〜9.6°W）
    A = 'RJSA'
    P = {'BYOBU': dms('410009.54N', '1404414.25E'), 'LADUN': dms('405949.78N', '1404946.61E'), 'LUVIL': dms('405546.69N', '1404256.85E'),
         'RINGO': dms('405307.34N', '1405640.85E'), 'OHRIN': dms('404945.91N', '1405100.82E'), 'SA455': dms('404008.45N', '1403451.64E'),
         'YACHI': dms('402925.44N', '1404004.97E'), 'NEBTA': dms('404027.26N', '1403437.70E'), 'NOLAG': dms('404842.24N', '1404733.47E')}
    mloc = lambda B: dest(B.thr('24'), B.rwy('06')['b'], 0.1)   # D0.7 IMR（THR から 0.1NM）

    def miss_mre(B, m, rad, nm):
        pen = B.pen(m, 241); pen.go(B.rd('MRE', rad, nm)); pen.R = 1.3; pen.direct(B.p('MRE'), 'R'); B.put('x', pen)
        B.hold('MRE', 43, 'L')

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY24 (CAT II and III)', var=V)
    m = mloc(B)
    B.line('m', P['BYOBU'], P['LADUN'], P['RINGO']); B.line('m', 'MRE', P['LUVIL'], P['LADUN'])
    B.line('m', P['RINGO'], P['OHRIN'], m, 'RW24')
    pen = B.pen(m, 241); pen.direct(P['SA455']); pen.go(P['YACHI']); B.put('x', pen)
    B.hold(P['YACHI'], 16, 'L'); B.hold(P['BYOBU'], 195, 'R')
    for n, l in [('BYOBU', 'IAF 6000'), ('LADUN', ''), ('LUVIL', ''), ('RINGO', 'IF 3500'), ('OHRIN', 'FAF 3500'), ('SA455', 'MATF'), ('YACHI', 'MAHF 6000')]:
        B.fix(n, l, at=P[n])
    B.fix('AOMORI', 'IAF 6000', at=B.p('MRE')); B.fix('MAPt', 'D0.7 IMR', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY24 (CAT II and III)', var=V)
    m = mloc(B)
    pen = B.tear('MRE', 45, 12.0, 'R', 241, P['OHRIN'], R=1.5); pen.go(P['OHRIN']); pen.go(m); B.put('m', pen)
    B.line('m', m, 'RW24'); miss_mre(B, m, 241, 7.0)
    B.fix('MRE', '6000'); B.fix('D12.0 MRE', '旋回', at=B.rd('MRE', 45, 12.0)); B.fix('OHRIN', 'FAF 3500', at=P['OHRIN']); B.fix('MAPt', 'D0.7 IMR', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY06', var=V)
    m = B.rd('MRE', 246, 1.6)
    pen = B.tear('MRE', 262, 11.0, 'L', 66, P['NEBTA'], R=1.5); pen.go(P['NEBTA']); pen.go(m); B.put('m', pen)
    # Turn left, climb to 6000FT via MRE R014 to MRE 5.0DME, turn left, direct to MRE
    pen = B.pen(m, 66); pen.R = 1.0; pen.turn_to_hdg(B.t(330), 'L')
    x = intercept_course(pen.p, pen.h, B.p('MRE'), B.t(14))
    if x and gc(pen.p, x) < 6: pen.pts.append(x); pen.p = x; pen.h = B.t(14)
    pen.go(B.rd('MRE', 14, 5.0)); pen.R = 1.3; pen.direct(B.p('MRE'), 'L'); B.put('x', pen)
    B.hold('MRE', 243, 'R')
    B.fix('MRE', '6000'); B.fix('D11.0 MRE', '旋回', at=B.rd('MRE', 262, 11.0)); B.fix('NEBTA', 'FAF 2412', at=P['NEBTA']); B.fix('MAPt', 'D1.6 MRE', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY24', var=V)
    m = B.rd('MRE', 51, 0.9)
    a0 = B.rd('MRE', 14, 14.0)   # BYOBU（R014 D15.9）から194°でアークへ
    B.line('m', P['BYOBU'], a0); B.arc('m', 'MRE', 14.0, 14, 51, 'R')
    B.line('m', B.rd('MRE', 51, 14.0), P['NOLAG'], m)
    miss_mre(B, m, 231, 5.0)
    B.hold(P['BYOBU'], 194, 'R', leg=5.1)
    B.fix('BYOBU', 'IAF 6000', at=P['BYOBU']); B.fix('ALDET', 'IF 3400', at=B.rd('MRE', 51, 14.0)); B.fix('NOLAG', 'FAF 2589', at=P['NOLAG']); B.fix('MAPt', 'D0.9 MRE', at=m); B.fix('MRE', '6000')
    done(B)

    # ---- SID
    def r331(B, rid, hdg, t):
        pen = B.dep(rid, 1.5, R=1.0); pen.turn_to_hdg(B.t(hdg), t)
        x = intercept_course(pen.p, pen.h, B.p('MRE'), B.t(331))
        if x and gc(pen.p, x) < 12: pen.pts.append(x); pen.p = x; pen.h = B.t(331)
        return pen

    B = Proc(D, A, 'SID', 'AOMORI REVERSAL', var=V)
    for rid, h, t in [('06', 286, 'L'), ('24', 16, 'R')]:
        pen = r331(B, rid, h, t); pen.go(B.rd('MRE', 331, 10.0)); pen.R = 2.0; pen.direct(B.p('MRE'), 'L'); B.put('m', pen)
    B.fix('D8.0 MRE', '≥3600', at=B.rd('MRE', 331, 8.0)); B.fix('D10.0 MRE', '', at=B.rd('MRE', 331, 10.0)); B.fix('MRE', '≥6500')
    done(B)

    B = Proc(D, A, 'SID', 'IWAKI', var=V)
    G = B.p('GONOU')
    pen = r331(B, '06', 292, 'L'); pen.go(B.rd('MRE', 331, 12.0)); pen.R = 1.8
    hwe = B.p('HWE'); c208 = (208 - 8) % 360   # HWE R208（GONOU への真方位 199°）
    # D12.0 で左旋回して HWE R208 に乗り、GONOU へ（D8.0 MRE の 3600 は高度制限で、旋回点ではない）
    pen.turn_to_hdg(B.t(208), 'L')
    x = intercept_course(pen.p, pen.h, hwe, B.t(208))
    if x and gc(pen.p, x) < 15: pen.pts.append(x); pen.p = x
    else:
        pen.turn_to_hdg(B.t(178), 'L'); x = intercept_course(pen.p, pen.h, hwe, B.t(208))
        if x: pen.pts.append(x); pen.p = x
    pen.go(G); B.put('m', pen)
    pen = B.dep('24', 1.8, R=1.0); pen.go(G); B.put('m', pen)
    B.line('t', G, 'UWE'); B.line('t', G, 'NYUDO')
    B.fix('D8.0 MRE', '≥3600', at=B.rd('MRE', 331, 8.0)); B.fix('D12.0 MRE', '左旋回', at=B.rd('MRE', 331, 12.0))
    B.fix('D63.0 HWE', '≥7000', at=B.rd('HWE', 208, 63.0)); B.fix('GONOU', '≥9000'); B.fix('NYUDO', '≥FL210'); B.fix('UWE')
    done(B)


# ------------------------------------------------------------------ RJSI 花巻
def rjsi(D):
    from convlib import dms
    V = -9   # HPE（MASAH・SHIHO の座標から 8.6〜8.9°W）
    A = 'RJSI'
    P = {'HIZME': dms('393142.42N', '1410935.33E'), 'RYUHO': dms('393755.0N', '1410310.5E'), 'TAIHO': dms('393722.4N', '1410659.7E'),
         'APUSO': dms('393649.3N', '1411050.7E'), 'WANKO': dms('392809.0N', '1410019.6E'), 'SHIHO': dms('392005.53N', '1410711.95E'),
         'MASAH': dms('393052.04N', '1410931.09E')}

    def loc(B, nm):   # RWY20 のローカライザー上、THR から nm
        return dest(B.thr('20'), B.rwy('02')['b'], nm)

    def miss202(B, m):
        pen = B.pen(m, 199); pen.go(B.p('HPE')); pen.go(B.rd('HPE', 202, 8.0)); pen.R = 1.3; pen.direct(B.p('HPE'), 'L'); B.put('x', pen)
        B.hold('HPE', 6, 'R')

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY20', var=V)
    m = loc(B, 0.5)
    pen = B.tear('HPE', 6, 13.0, 'R', 199, P['HIZME'], R=1.5); pen.go(P['HIZME']); pen.go(m); B.put('m', pen)
    B.line('m', m, 'RW20'); miss202(B, m)
    B.fix('HPE', '4000'); B.fix('D13.0 HPE', '旋回', at=B.rd('HPE', 6, 13.0)); B.fix('HIZME', 'FAF 2100', at=P['HIZME']); B.fix('MAPt', 'D0.7 IHP', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY20', var=V)
    m = loc(B, 0.5); d168 = loc(B, 16.6)
    B.line('m', P['WANKO'], P['RYUHO'], P['TAIHO'], P['APUSO'])
    mor = B.p('MORIO'); r_m = (brg(B.p('HPE'), mor) - V) % 360
    a0 = B.rd('HPE', r_m, 17.0)
    B.line('m', mor, a0); B.arc('m', 'HPE', 17.0, r_m, 29, 'L'); B.line('m', B.rd('HPE', 29, 17.0), d168, P['APUSO'], P['HIZME'], m, 'RW20')
    miss202(B, m)
    B.hold(P['WANKO'], 119, 'L', leg=5.7)
    for n, l in [('RYUHO', 'IAF 4000'), ('TAIHO', ''), ('APUSO', 'IF 3200'), ('WANKO', 'IAF 5800'), ('HIZME', 'FAF 2100')]:
        B.fix(n, l, at=P[n])
    B.fix('MORIO', 'IAF 9000'); B.fix('D16.8 IHP', '3400', at=d168); B.fix('MAPt', 'D0.7 IHP', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY20', var=V)
    m = B.thr('20')
    pen = B.tear('HPE', 7, 12.0, 'R', 202, P['MASAH'], R=1.5); pen.go(P['MASAH']); pen.go(m); B.put('m', pen)
    miss202(B, m)
    B.fix('HPE', '4000'); B.fix('D12.0 HPE', '旋回', at=B.rd('HPE', 7, 12.0)); B.fix('MASAH', 'FAF 1805', at=P['MASAH']); B.fix('MAPt', 'D0.4 HPE', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY02', var=V)
    m = B.thr('02')
    pen = B.tear('HPE', 179, 11.0, 'R', 15, P['SHIHO'], R=1.5); pen.go(P['SHIHO']); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 15); pen.go(B.p('HPE')); pen.go(B.rd('HPE', 15, 6.0)); pen.R = 1.3; pen.direct(B.p('HPE'), 'R'); B.put('x', pen)
    B.hold('HPE', 179, 'L')
    B.fix('HPE', '4500'); B.fix('D11.0 HPE', '旋回', at=B.rd('HPE', 179, 11.0)); B.fix('SHIHO', 'FAF 1925', at=P['SHIHO']); B.fix('MAPt', 'D0.9 HPE', at=m)
    done(B)

    # ---- SID
    B = Proc(D, A, 'SID', 'HANAMAKI', var=V)
    for rid, rad, t in [('02', 22, 'R'), ('20', 195, 'L')]:
        pen = B.dep(rid, 1.0, R=1.3); pen.go(B.rd('HPE', rad, 6.0)); pen.direct(B.p('HPE'), t); B.put('m', pen)
        B.fix('D6.0 HPE', '', at=B.rd('HPE', rad, 6.0))
    B.fix('HPE', '≥6000')
    done(B)

    B = Proc(D, A, 'SID', 'NIIGATA', var=V)
    hpe = B.p('HPE')
    for rid, t in [('02', 'R'), ('20', 'L')]:
        pen = B.dep(rid, 0.1, R=1.2)
        for _ in range(80):
            if gc(hpe, pen.p) >= 3.5: break
            pen.straight(0.1)
        pen.direct(hpe, t); B.put('m', pen)
    w = B.rd('HPE', 236, 50.0)
    B.line('m', 'HPE', w, 'GTC')
    B.fix('HPE', '≥2200'); B.fix('R236/D50.0 HPE', '≥12000', at=w); B.fix('GTC')
    done(B)

    B = Proc(D, A, 'SID', 'OHSHU', var=V)
    hpe, r010 = B.p('HPE'), B.t(10)
    for rid, nm, h in [('02', 1.6, 340), ('20', 2.5, 325)]:
        pen = B.dep(rid, nm, R=1.0); pen.turn_to_hdg(B.t(h), 'L')
        x = intercept_course(pen.p, pen.h, hpe, r010)
        if x and gc(pen.p, x) < 12: pen.pts.append(x); pen.p = x
        B.put('m', pen)
    B.line('m', B.rd('HPE', 10, 3.0), B.rd('HPE', 10, 60.2))
    B.fix('OHSHU', 'D60.2 HPE', at=B.rd('HPE', 10, 60.2))
    done(B)


# ------------------------------------------------------------------ RJSC 山形
def rjsc(D):
    from convlib import dms
    V = -8   # YTE（ATERA・YOZAN の座標から 7.8〜8.0°W）
    A = 'RJSC'
    P = {'YOZAN': dms('380617.11N', '1400922.81E'), 'LAFRA': dms('380522.60N', '1401927.16E'), 'IBELU': dms('375905.65N', '1401638.49E'),
         'KAJYO': dms('381021.06N', '1402010.69E'), 'ATERA': dms('381553.81N', '1401739.23E')}

    def via_back(B, st, pen, out_rad, dme, in_rad, turn='L'):
        """R(out_rad) を dme まで出て、turn の向きに回り、R(in_rad) で YTE へ戻る"""
        yte = B.p('YTE')
        x = intercept_course(pen.p, pen.h, yte, B.t(out_rad))
        if x and gc(pen.p, x) < 8: pen.pts.append(x); pen.p = x
        pen.go(B.rd('YTE', out_rad, dme))
        pen.turn_to_hdg(B.t(in_rad + 180 + (-40 if turn == 'L' else 40)), turn)
        x = intercept_course(pen.p, pen.h, yte, B.t(in_rad + 180))
        if x and gc(pen.p, x) < 8: pen.pts.append(x); pen.p = x
        pen.go(yte); B.put(st, pen)

    def miss(B, m, rad):
        pen = B.pen(m, 15); pen.R = 1.5; pen.straight(1.5)
        via_back(B, 'x', pen, rad, 12.0, 3)
        B.hold('YTE', 222, 'R')

    for name in ['ILS Z RWY01', 'LOC Z RWY01']:
        B = Proc(D, A, 'APP', name, var=V)
        B.line('m', P['YOZAN'], P['LAFRA']); B.line('m', P['IBELU'], P['LAFRA']); B.line('m', P['LAFRA'], P['KAJYO'], 'RW01')
        miss(B, B.thr('01'), 17)
        B.hold(P['YOZAN'], 37, 'L', leg=5.5); B.hold(P['IBELU'], 17, 'L', leg=5.5)
        for n, l in [('YOZAN', 'IAF 9000'), ('IBELU', 'IAF 9000'), ('LAFRA', 'IF 5000'), ('KAJYO', 'FAF 5000')]:
            B.fix(n, l, at=P[n])
        B.fix('YTE', '7000')
        done(B)

    for name in ['ILS Y RWY01', 'LOC Y RWY01']:
        B = Proc(D, A, 'APP', name, var=V)
        pen = B.tear('YTE', 209, 17.0, 'L', 15, P['KAJYO'], R=1.5); pen.go(P['KAJYO']); pen.go(B.thr('01')); B.put('m', pen)
        miss(B, B.thr('01'), 17)
        B.fix('YTE', '7000'); B.fix('D17.0 YTE', '旋回', at=B.rd('YTE', 209, 17.0)); B.fix('KAJYO', 'FAF 5000', at=P['KAJYO'])
        done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    pen = B.tear('YTE', 232, 11.0, 'L', 30, P['ATERA'], R=1.5); pen.go(P['ATERA']); pen.go(B.p('YTE')); B.put('m', pen)
    pen = B.pen('YTE', 15); pen.R = 1.5
    via_back(B, 'x', pen, 15, 12.0, 3)
    B.hold('YTE', 222, 'R')
    B.fix('YTE', 'MAPt 7000'); B.fix('D11.0 YTE', '旋回', at=B.rd('YTE', 232, 11.0)); B.fix('ATERA', 'FAF 4400', at=P['ATERA'])
    done(B)

    B = Proc(D, A, 'SID', 'YAMAGATA', var=V)
    pen = B.dep('01', 4.5, R=1.6)
    via_back(B, 'm', pen, 17, 22.0, 3)
    pen = B.dep('19', 4.5, R=1.2); pen.direct(B.p('YTE'), 'R'); pen.R = 1.6
    via_back(B, 'm', pen, 17, 15.0, 354)
    B.fix('YTE', '≥4000'); B.fix('D22.0 YTE', '', at=B.rd('YTE', 17, 22.0)); B.fix('D15.0 YTE', '', at=B.rd('YTE', 17, 15.0))
    done(B)


# ------------------------------------------------------------------ RJSY 庄内
def rjsy(D):
    from convlib import dms
    V = -9   # YSE（ANCOU・AMARU の座標から 8.6〜9.0°W）
    A = 'RJSY'
    P = {'MADRA': dms('384727.44N', '1393827.52E'), 'ANCOU': dms('384803.21N', '1394012.41E'), 'AMARU': dms('384958.97N', '1395408.42E')}
    loc09 = lambda B, nm: dest(B.thr('09'), B.rwy('27')['b'], nm)

    def miss245(B, m, hdg):
        # Climb to 500FT on HDG, turn left HDG245° to intercept and proceed via YSE R290 to 4000FT, turn left, direct to YSE
        yse = B.p('YSE')
        pen = B.pen(m, hdg); pen.R = 1.0; pen.straight(1.2); pen.turn_to_hdg(B.t(245), 'L')
        x = intercept_course(pen.p, pen.h, yse, B.t(290))
        if x and gc(pen.p, x) < 12: pen.pts.append(x); pen.p = x; pen.h = B.t(290)
        pen.go(B.rd('YSE', 290, 10.0)); pen.R = 1.5; pen.direct(yse, 'L'); B.put('x', pen)

    for name, tear in [('ILS Z or LOC Z RWY09', False), ('ILS Y or LOC Y RWY09', True)]:
        B = Proc(D, A, 'APP', name, var=V)
        m = loc09(B, 0.5)
        if tear:
            pen = B.tear('YSE', 286, 11.0, 'L', 88, P['MADRA'], R=1.5); pen.go(P['MADRA']); pen.go(m); B.put('m', pen)
            B.fix('D11.0 YSE', '旋回', at=B.rd('YSE', 286, 11.0))
        else:
            B.line('m', loc09(B, 11.4), P['MADRA'], m); B.fix('YURAH', 'IF 2200', at=loc09(B, 11.4))
        B.line('m', m, 'RW09'); miss245(B, m, 88); B.hold('YSE', 106, 'R')
        B.fix('MADRA', 'FAF 2200', at=P['MADRA']); B.fix('MAPt', 'D0.6 IYS', at=m); B.fix('YSE', '4000')
        done(B)

    B = Proc(D, A, 'APP', 'VOR RWY09', var=V)
    m = B.thr('09')
    pen = B.tear('YSE', 290, 11.0, 'L', 93, P['ANCOU'], R=1.5); pen.go(P['ANCOU']); pen.go(m); B.put('m', pen)
    miss245(B, m, 93); B.hold('YSE', 106, 'R')
    B.fix('YSE', '4000'); B.fix('D11.0 YSE', '旋回', at=B.rd('YSE', 290, 11.0)); B.fix('ANCOU', 'FAF 1701', at=P['ANCOU']); B.fix('MAPt', 'D1.1 YSE', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'LOC RWY27', var=V)
    t27 = B.thr('27'); c = brg(P['AMARU'], t27); m = dest(t27, (c + 180) % 360, 0.6)
    pen = B.tear('YSE', 72, 12.0, 'R', (c - V) % 360, P['AMARU'], R=1.5); pen.go(P['AMARU']); pen.go(m); B.put('m', pen)
    # Turn right, climb to 4000FT via YSE R290, turn left, direct to YSE
    pen = B.pen(m, 265); pen.go(B.p('YSE')); pen.go(B.rd('YSE', 290, 10.0)); pen.R = 1.5; pen.direct(B.p('YSE'), 'L'); B.put('x', pen)
    B.hold('YSE', 72, 'L')
    B.fix('YSE', '4000'); B.fix('D12.0 YSE', '旋回', at=B.rd('YSE', 72, 12.0)); B.fix('AMARU', 'FAF 1727', at=P['AMARU']); B.fix('MAPt', 'D1.4 ISN', at=m)
    done(B)

    B = Proc(D, A, 'SID', 'SHONAI REVERSAL', var=V)
    yse = B.p('YSE')
    pen = B.dep('09', 1.0, R=1.0); pen.turn_to_hdg(B.t(286), 'L')
    x = intercept_course(pen.p, pen.h, yse, B.t(331))
    if x: pen.pts.append(x); pen.p = x
    pen.go(B.rd('YSE', 331, 8.5)); pen.R = 1.6; pen.direct(yse, 'L'); B.put('m', pen)
    pen = B.dep('27', 0.3, R=1.6); pen.go(B.rd('YSE', 279, 7.0)); pen.direct(yse, 'R'); B.put('m', pen)
    B.fix('R331/D8.5 YSE', '', at=B.rd('YSE', 331, 8.5)); B.fix('R279/D7.0 YSE', '', at=B.rd('YSE', 279, 7.0)); B.fix('YSE', '≥6000')
    done(B)


# ------------------------------------------------------------------ RJSR 大館能代
def rjsr(D):
    from convlib import dms
    V = -9   # ODE（NAKRA の座標から 9.0°W）
    A = 'RJSR'
    SAGOM, NAKRA = dms('401249.49N', '1401232.06E'), dms('401127.68N', '1401512.56E')

    def miss(B, m, hdg=None, rad=None):
        # Climb to 2200FT on HDG109°（または via ODE R094）, turn right, direct to ODE, hold at 4000FT
        pen = B.pen(m, hdg if hdg else rad); pen.R = 1.6
        if rad: pen.go(B.p('ODE')); pen.go(B.rd('ODE', rad, 6.0))
        else: pen.straight(6.0)
        pen.direct(B.p('ODE'), 'R'); B.put('x', pen)
        B.hold('ODE', 271, 'R')

    B = Proc(D, A, 'APP', 'ILS Y or LOC RWY11', var=V)
    m = dest(B.thr('11'), B.rwy('29')['b'], 0.5)
    pen = B.tear('ODE', 271, 11.0, 'R', 109, SAGOM, R=1.5); pen.go(SAGOM); pen.go(m); B.put('m', pen)
    B.line('m', m, 'RW11'); miss(B, m, hdg=109)
    B.fix('ODE', '4000'); B.fix('D11.0 ODE', '旋回', at=B.rd('ODE', 271, 11.0)); B.fix('SAGOM', 'FAF 2600', at=SAGOM); B.fix('MAPt', 'D0.6 IOD', at=m)
    done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    pen = B.tear('ODE', 257, 11.0, 'R', 94, NAKRA, R=1.5); pen.go(NAKRA); pen.go(B.p('ODE')); B.put('m', pen)
    miss(B, B.p('ODE'), rad=94)
    B.fix('ODE', 'MAPt 4000'); B.fix('D11.0 ODE', '旋回', at=B.rd('ODE', 257, 11.0)); B.fix('NAKRA', 'FAF 2600', at=NAKRA)
    done(B)

    B = Proc(D, A, 'SID', 'ODATE REVERSAL', var=V)
    ode = B.p('ODE')
    pen = B.dep('11', 3.0, R=1.5); pen.turn_to_hdg(B.t(332), 'R')
    x = intercept_course(pen.p, pen.h, ode, B.t(287))
    if x and gc(pen.p, x) < 12: pen.pts.append(x); pen.p = x
    pen.go(B.rd('ODE', 287, 6.0)); pen.direct(ode, 'L'); B.put('m', pen)
    pen = B.dep('29', 0.1, R=1.5)
    for _ in range(60):
        if gc(ode, pen.p) >= 3.0: break
        pen.straight(0.1)
    pen.go(B.rd('ODE', 287, 6.0)); pen.direct(ode, 'L'); B.put('m', pen)
    B.fix('D3.0 ODE', '', at=B.rd('ODE', 287, 3.0)); B.fix('D6.0 ODE', '', at=B.rd('ODE', 287, 6.0)); B.fix('ODE', '≥6000')
    done(B)


# ------------------------------------------------------------------ RJSF 福島
def rjsf(D):
    from convlib import dms
    V = -8   # FKE（ABKMA・MAHOK・FURAH の座標から 7.7〜8.5°W）
    A = 'RJSF'
    ABKMA, MAHOK = dms('370545.41N', '1402518.00E'), dms('372017.71N', '1402416.82E')
    loc = lambda B, nm: dest(B.thr('01'), B.rwy('19')['b'], nm)

    def miss_n(B, m, hdg=None, rad=None):
        # Climb to 3000FT on HDG010°（または via FKE R008）, turn left, direct to FKE, hold at 4700FT
        pen = B.pen(m, hdg if hdg else rad); pen.R = 1.4
        if rad: pen.go(B.p('FKE')); pen.go(B.rd('FKE', rad, 6.0))
        else: pen.straight(6.5)
        pen.direct(B.p('FKE'), 'L'); B.put('x', pen)
        B.hold('FKE', 209, 'R')

    for name, tear in [('ILS Z or LOC Z RWY01', True), ('ILS Y or LOC Y RWY01', False)]:
        B = Proc(D, A, 'APP', name, var=V)
        m = loc(B, 0.5)
        if tear:
            pen = B.tear('FKE', 209, 11.0, 'L', 10, ABKMA, R=1.5); pen.go(ABKMA); pen.go(m); B.put('m', pen)
            B.fix('D11.0 FKE', '旋回', at=B.rd('FKE', 209, 11.0))
        else:
            s = loc(B, 12.2); B.line('m', s, ABKMA, m); B.hold(s, 10, 'R', leg=5.6); B.fix('SOUMA', 'IF 4600', at=s)
        B.line('m', m, 'RW01'); miss_n(B, m, hdg=10)
        B.fix('ABKMA', 'FAF 3600', at=ABKMA); B.fix('MAPt', 'D0.6 IFK', at=m); B.fix('FKE', '4700')
        done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    pen = B.tear('FKE', 210, 11.0, 'L', 14, ABKMA, R=1.5); pen.go(ABKMA); pen.go(B.p('FKE')); B.put('m', pen)
    miss_n(B, B.p('FKE'), rad=8)
    B.fix('FKE', 'MAPt 4700'); B.fix('D11.0 FKE', '旋回', at=B.rd('FKE', 210, 11.0)); B.fix('ABKMA', 'FAF 3600', at=ABKMA)
    done(B)

    B = Proc(D, A, 'APP', 'VOR RWY19', var=V)
    m = B.rd('FKE', 355, 1.7)
    pen = B.tear('FKE', 11, 10.0, 'L', 175, MAHOK, R=1.4); pen.go(MAHOK); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 175); pen.go(B.p('FKE')); pen.go(B.rd('FKE', 175, 6.0)); pen.R = 1.4; pen.direct(B.p('FKE'), 'R'); B.put('x', pen)
    B.hold('FKE', 11, 'R')
    B.fix('FKE', '4700'); B.fix('D10.0 FKE', '旋回', at=B.rd('FKE', 11, 10.0)); B.fix('MAHOK', 'FAF 3400', at=MAHOK); B.fix('MAPt', 'D1.7 FKE', at=m)
    done(B)

    B = Proc(D, A, 'SID', 'FUKUSHIMA REVERSAL', var=V)
    fke = B.p('FKE')
    for rid, t in [('01', 'L'), ('19', 'R')]:
        pen = B.dep(rid, 1.6, R=1.0); pen.turn_to_hdg(B.t(160 if rid == '01' else 250), t)
        x = intercept_course(pen.p, pen.h, fke, B.t(208))
        if x and gc(pen.p, x) < 10: pen.pts.append(x); pen.p = x
        pen.go(B.rd('FKE', 208, 10.0)); pen.R = 1.5; pen.direct(fke, 'L'); B.put('m', pen)
    B.fix('FKE', '≥7000')
    done(B)

    B = Proc(D, A, 'SID', 'NASNO', var=V)
    for rid, t, h in [('01', 'L', 175), ('19', 'R', 250)]:
        pen = B.dep(rid, 1.6, R=1.0); pen.turn_to_hdg(B.t(h), t)
        x = intercept_course(pen.p, pen.h, fke, B.t(220))
        if x and gc(pen.p, x) < 10: pen.pts.append(x); pen.p = x
        pen.go(B.p('FURAH')); B.put('m', pen)
    B.line('m', 'FURAH', 'NASNO')
    B.fix('FURAH', 'D18.3 FKE'); B.fix('NASNO', '≥11000')
    done(B)

    B = Proc(D, A, 'STAR', 'OKUJI', var=V)
    j = B.rd('FKE', 192, 25.5)
    B.line('m', 'OKUJI', j, 'SOUMA')
    B.hold('OKUJI', 61, 'L', leg=5.4)
    B.fix('OKUJI', 'D37.6 IXE'); B.fix('D25.5 FKE', '', at=j); B.fix('SOUMA', '≥4600')
    done(B)


# ------------------------------------------------------------------ RJST 松島（航空自衛隊）
def rjst(D):
    from convlib import dms
    V = -8.7   # MXT（MOLLI・SEBRO・MATSU の座標から 8.6〜8.8°W）
    A = 'RJST'
    MXT = dms('382414N', '1411332E')
    D['PCD'].setdefault(A, {})['MXT'] = MXT
    SEBRO = dms('382919.86N', '1411939.06E')

    def miss(B, m):
        # Climb to 600FT on HDG232°, turn right HDG053° to intercept and proceed via MXT R008 to MOLLI and hold at 4000FT
        pen = B.pen(m, 232); pen.R = 1.2; pen.straight(1.2); pen.turn_to_hdg(B.t(53), 'R')
        x = intercept_course(pen.p, pen.h, MXT, B.t(8))
        if x and gc(pen.p, x) < 10: pen.pts.append(x); pen.p = x
        pen.go(B.p('MOLLI')); B.put('x', pen)
        B.hold('MOLLI', 188, 'L', leg=6.0)

    B = Proc(D, A, 'APP', 'TACAN Z RWY25', var=V)
    m = B.rd('MXT', 52, 1.0)
    B.line('m', 'MIHAR', 'OLKUN', SEBRO, m); miss(B, m)
    B.hold('MIHAR', 232, 'L', leg=6.0)
    B.fix('MIHAR', 'IAF 7000'); B.fix('OLKUN', 'IF 2400'); B.fix('SEBRO', 'FAF 2200', at=SEBRO); B.fix('MAPt', 'D1.0 MXT', at=m); B.fix('MOLLI', '4000')
    done(B)

    B = Proc(D, A, 'APP', 'TACAN Y RWY25', var=V)
    m = B.rd('MXT', 52, 1.0)
    B.line('m', 'MOLLI', B.rd('MXT', 8, 15.0)); B.arc('m', 'MXT', 15.0, 8, 52, 'R'); B.line('m', 'OLKUN', SEBRO, m); miss(B, m)
    B.fix('MOLLI', 'IAF 4000'); B.fix('OLKUN', 'IF 2900'); B.fix('SEBRO', 'FAF 2200', at=SEBRO); B.fix('MAPt', 'D1.0 MXT', at=m)
    done(B)

    def dep(B, rid, h, t, crs):
        """600FT まで滑走路方位、h（°M、None なら旋回だけ）で MXT の crs ラジアルに乗る"""
        if rid == '07':
            pen = Pen(B.rd('MXT', 52, 1.2), B.t(62), R=1.0)
        else:
            pen = Pen(MXT, B.t(242), R=1.0)
        pen.straight(1.2)
        pen.turn_to_hdg(B.t(h), t)
        x = intercept_course(pen.p, pen.h, MXT, B.t(crs))
        if x and gc(pen.p, x) < 15: pen.pts.append(x); pen.p = x
        return pen

    B = Proc(D, A, 'SID', 'MATSUSHIMA-REVERSAL  SOUTH', var=V)
    for rid, h, t in [('07', 182, 'R'), ('25', 92, 'L')]:
        pen = dep(B, rid, h, t, 137); B.put('m', pen)
    d20 = B.rd('MXT', 137, 20.0)
    B.line('m', B.rd('MXT', 137, 3.0), d20, 'MATSU')
    pen = B.pen(d20, 137); pen.R = 2.0; pen.direct(MXT, 'L'); B.put('t', pen)
    B.line('t', 'MATSU', 'HUC'); B.line('t', 'MATSU', 'GOT')
    B.fix('D20.0 MXT', 'REVERSAL', at=d20); B.fix('MATSU', '≥FL150/FL210'); B.fix('MXT', '指定高度', at=MXT)
    done(B)

    B = Proc(D, A, 'SID', 'NORTH  RIASU', var=V)
    for rid, h, t in [('07', 330, 'L'), ('25', 21, 'L')]:
        pen = dep(B, rid, h, t, 51); B.put('m', pen)
    B.line('m', B.rd('MXT', 51, 3.0), 'RIASU')
    for rid, h, t in [('07', 120, 'R'), ('25', 30, 'L')]:
        pen = dep(B, rid, h, t, 75); B.put('m', pen)
    B.line('m', B.rd('MXT', 75, 3.0), B.rd('MXT', 75, 30.0)); B.arc('m', 'MXT', 30.0, 75, 51, 'L')
    B.line('t', 'RIASU', 'MQE'); B.line('t', 'RIASU', 'MIS')
    B.fix('RIASU', '≥FL160/FL180')
    done(B)

    B = Proc(D, A, 'SID', 'WEST', var=V)
    for rid, h, t in [('07', 309, 'R'), ('25', 330, 'R')]:
        pen = dep(B, rid, h, t, 264); B.put('m', pen)
    B.line('m', MXT, 'DAIWA'); B.line('t', 'DAIWA', 'SDE')
    B.fix('DAIWA', '≥8000'); B.fix('SDE')
    done(B)


# ------------------------------------------------------------------ RJSH 八戸（海上自衛隊）
def rjsh(D):
    from convlib import dms
    V = -9.3   # HVT（GOGON・VABLU・ENBRY の座標から 9.2〜9.5°W）
    A = 'RJSH'
    HVT = dms('403321N', '1412812E'); D['PCD'].setdefault(A, {})['HVT'] = HVT
    ASUDA, VABLU = dms('403536.96N', '1413437.30E'), dms('403519.40N', '1413447.65E')

    def miss(B, m, hdg):
        # Climb on HDG253°（または via HVT R258）to 600FT, via HVT R252 to GOGON and hold at 3000FT
        pen = B.pen(m, hdg); pen.go(HVT); pen.go(B.p('GOGON')); B.put('x', pen)
        B.hold('GOGON', 252, 'R', leg=3.0)

    def enbry_arc(B, rad_to):
        B.arc('m', 'HVT', 11.0, 111, rad_to, 'L')
        B.hold('ENBRY', 291, 'R', leg=5.0)
        B.fix('ENBRY', 'IAF 3000')

    for name, arc in [('ILS Z RWY25', False), ('LOC Z RWY25', False), ('ILS Y RWY25', True), ('LOC Y RWY25', True)]:
        B = Proc(D, A, 'APP', name, var=V)
        if arc: enbry_arc(B, 73)
        B.line('m', 'OLSOX', ASUDA, 'RW25'); miss(B, B.thr('25'), 253)
        B.fix('OLSOX', 'IF 1500'); B.fix('ASUDA', 'FAF 1500', at=ASUDA); B.fix('GOGON', '3000')
        done(B)

    B = Proc(D, A, 'APP', 'TACAN RWY25', var=V)
    m = B.rd('HVT', 78, 1.1)
    enbry_arc(B, 78); B.line('m', 'LAPUL', VABLU, m); miss(B, m, 258)
    B.fix('LAPUL', 'IF 1500'); B.fix('VABLU', 'FAF 1738', at=VABLU); B.fix('MAPt', 'D1.1 HVT', at=m); B.fix('GOGON', '3000')
    done(B)

    B = Proc(D, A, 'SID', '', var=V)
    pen = B.dep('07', 2.0, R=1.6); pen.direct(HVT, 'R'); B.put('m', pen)
    pen = B.dep('25', 2.5, R=1.6); pen.direct(HVT, 'L'); B.put('m', pen)
    B.fix('HVT', '≥3000', at=HVT)
    done(B)


# ------------------------------------------------------------------ RJSO 大湊（海上自衛隊）
def rjso(D):
    from convlib import dms
    V = -9
    A = 'RJSO'
    OMT = dms('411351N', '1410809E'); D['PCD'].setdefault(A, {})['OMT'] = OMT
    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    battl = B.rd('OMT', 205, 11.0); m = B.rd('OMT', 230, 1.0)
    B.arc('m', 'OMT', 11.0, 205, 230, 'R'); B.line('m', B.rd('OMT', 230, 11.0), B.rd('OMT', 230, 6.0), m)
    # At 1.0DME prior to OMT TACAN, turn right, climb to 3000FT via OMT R205 to BATTL and hold
    pen = B.pen(m, 50); pen.R = 1.0; pen.turn_to_hdg(B.t(170), 'R')
    x = intercept_course(pen.p, pen.h, OMT, B.t(205))
    if x and gc(pen.p, x) < 6: pen.pts.append(x); pen.p = x
    pen.go(battl); B.put('x', pen)
    B.hold(battl, 25, 'L', leg=3.0)
    B.fix('BATTL', 'IAF 4000', at=battl); B.fix('R230/D11.0 OMT', '3000', at=B.rd('OMT', 230, 11.0)); B.fix('D6.0 OMT', '1500', at=B.rd('OMT', 230, 6.0)); B.fix('MAPt', 'D1.0 OMT', at=m)
    done(B)


# ------------------------------------------------------------------ RJSM 三沢（米軍・空自）
def rjsm(D):
    V = -9.1   # MIS（SHOJU・CHELL・KENII などの座標から 9.1°W）
    A = 'RJSM'
    MIS = 'MIS'
    P = lambda B, r, d: B.rd(MIS, r, d)

    def miss10(B, m):
        # Climb to 4000 on MIS VORTAC R-106 to STICK and hold
        stick = P(B, 106, 14)
        B.line('x', m, MIS, stick); B.hold(stick, 286, 'R', leg=4.0)
        B.fix('STICK', '4000', at=stick)

    def miss28(B, m):
        # Climb on MIS R-280 to KISSA, climbing left turn HDG150 to intercept MIS R-200 outbound to SHOJU and hold
        kissa = P(B, 280, 8)
        pen = B.pen(m); pen.go(B.p(MIS)); pen.go(kissa); pen.R = 1.3
        pen.turn_to_hdg(B.t(150), 'L')
        x = intercept_course(pen.p, pen.h, B.p(MIS), B.t(200))
        if x and gc(pen.p, x) < 25: pen.pts.append(x); pen.p = x
        pen.go(B.p('SHOJU')); B.put('x', pen)
        B.hold('SHOJU', 20, 'R', leg=4.0)
        B.fix('KISSA', 'D8', at=kissa); B.fix('SHOJU', '7000')

    def shoju_arc(B, rad_to, turn):
        B.line('m', 'SHOJU', 'CHELL')
        B.arc('m', MIS, 15.0, 200, rad_to, turn)
        B.fix('SHOJU', 'IAF FL200/7000'); B.fix('CHELL', '7000')

    # ---- RWY10
    for name in ('HI-ILS Y or LOC Y RWY10',):
        B = Proc(D, A, 'APP', name, var=V)
        B.hold('WEASL', 102, 'L', leg=5.0)
        B.line('m', 'WEASL', 'NADDY', 'HOSHI', 'RW10'); miss10(B, B.thr('10'))
        B.fix('WEASL', 'IAF FL140/7000'); B.fix('NADDY', '2600'); B.fix('HOSHI', 'FAF 1500')
        done(B)
    B = Proc(D, A, 'APP', 'HI-ILS Z or LOC Z RWY10', var=V)
    shoju_arc(B, 283, 'R')
    B.line('m', 'UBESE', 'LIFTY', 'KASHH', 'KLYBR', 'RW10'); miss10(B, B.thr('10'))
    B.fix('UBESE', '4700'); B.fix('LIFTY', '3200'); B.fix('KASHH', 'IF'); B.fix('KLYBR', 'FAF 1300')
    done(B)
    B = Proc(D, A, 'APP', 'HI-VOR Y or TACAN Y RWY10', var=V)
    shoju_arc(B, 281, 'R')
    B.line('m', 'KENII', 'HAMAV', 'HABIX', 'RW10'); miss10(B, B.thr('10'))
    B.fix('KENII', 'IF 4700'); B.fix('HAMAV', '2800'); B.fix('HABIX', 'FAF 2200')
    done(B)
    B = Proc(D, A, 'APP', 'RNAV(GPS) RWY10', var=V)
    baxil = dest(B.p('DUKER'), B.t(13), 10.0)
    B.hold(baxil, 193, 'R', leg=7.0)
    B.line('m', baxil, 'DUKER'); B.line('m', 'ELKID', 'DUKER', 'MESAL', 'RW10')
    stick = P(B, 106, 14)
    pen = B.pen(B.thr('10'), 103); pen.straight(2.5); pen.direct(stick, None); B.put('x', pen)
    B.hold(stick, 286, 'R', leg=7.0)
    B.fix('BAXIL', 'IAF 4000', at=baxil); B.fix('ELKID', 'IAF 4000'); B.fix('DUKER', 'IF 2300'); B.fix('MESAL', 'FAF 1400'); B.fix('STICK', '4000', at=stick)
    done(B)

    # ---- RWY28
    B = Proc(D, A, 'APP', 'HI-ILS Y or LOC Y RWY28', var=V)
    shoju_arc(B, 103, 'L')
    B.line('m', 'DEVLS', 'GABII', 'RW28'); miss28(B, B.thr('28'))
    B.fix('BITPY', '7000'); B.fix('DEVLS', '4000'); B.fix('GABII', 'FAF 2000')
    done(B)
    B = Proc(D, A, 'APP', 'HI-VOR Y or TACAN Y RWY28', var=V)
    shoju_arc(B, 110, 'L')
    m = P(B, 110, 0.9)
    B.line('m', 'KUJII', 'TAZWA', m); miss28(B, m)
    B.fix('BITPY', '7000'); B.fix('KUJII', 'IF 4000'); B.fix('TAZWA', 'FAF 2000'); B.fix('VASUC', 'MAPt', at=m)
    done(B)
    B = Proc(D, A, 'APP', 'VOR Z or TACAN Z RWY28', var=V)
    m = P(B, 110, 0.9)
    B.hold('KUJII', 290, 'R', leg=4.0)
    B.line('m', 'KUJII', 'TAZWA', m); miss28(B, m)
    B.fix('KUJII', 'IAF 4000'); B.fix('TAZWA', 'FAF 2000'); B.fix('VASUC', 'MAPt', at=m)
    done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY28', var=V)
    # GABII から 103° で出て（15NM 以内）、DEVLS で 283° のローカライザーに戻る
    o = dest(B.p('GABII'), B.t(106), 7.8)
    B.line('m', 'GABII', o, 'DEVLS', 'GABII', 'RW28')
    B.line('t', dest(B.p('DEVLS'), B.t(58), 6.0), 'DEVLS')
    miss28(B, B.thr('28'))
    B.fix('GABII', 'IAF 10000/4000 FAF 2000'); B.fix('DEVLS', '4000')
    done(B)
    B = Proc(D, A, 'APP', 'RNAV(GPS) RWY28', var=V)
    B.hold('DEVLS', 283, 'R', leg=5.0)
    B.line('m', 'DEVLS', 'GABII', 'RW28')
    pen = B.pen(B.thr('28'), 283); pen.straight(5.0); pen.direct(B.p('SHOJU'), 'L'); B.put('x', pen)
    B.hold('SHOJU', 20, 'R', leg=8.0)
    B.fix('DEVLS', 'IAF/IF 4000'); B.fix('GABII', 'FAF 2000'); B.fix('SHOJU', '7000')
    done(B)

    # ---- SID（ENKAI THREE・KOSUI THREE・MISAWA SEVEN・REIWA TWO）
    B = Proc(D, A, 'SID', '', var=V)
    enkai, kosui = P(B, 105, 10), P(B, 282, 10)
    pen = B.dep('10', 1.0); pen.go(enkai); B.put('m', pen)
    pen = B.dep('28', 1.0); pen.go(kosui); B.put('m', pen)
    B.fix('ENKAI', '≥3500', at=enkai); B.fix('KOSUI', '≥3600', at=kosui)

    def seven(rid, hdg, turn, radial, to, nav=None):
        pen = B.dep(rid, 3.0 if rid == '10' else 2.5, R=1.5)
        pen.turn_to_hdg(B.t(hdg), turn)
        x = intercept_course(pen.p, pen.h, B.p(MIS), B.t(radial))
        if x and gc(pen.p, x) < 40: pen.pts.append(x); pen.p = x
        B.put('m', pen)
        B.line('t', pen.p, to, *( [nav] if nav else []))

    hpe, mqe = B.p('HPE'), B.p('MQE')
    ombo, sese, olsa, samb, jyon = P(B, 196, 40), P(B, 161, 29), P(B, 233, 40), P(B, 221, 36.7), P(B, 310, 12)
    for rid, hd, tn in (('10', 226, 'R'), ('28', 167, 'L')): seven(rid, hd, tn, 196, ombo, hpe)
    for rid, hd, tn in (('10', 191, 'R'), ('28', 131, 'L')): seven(rid, hd, tn, 161, sese, mqe)
    for rid, hd, tn in (('10', 267, 'R'), ('28', 203, 'L')): seven(rid, hd, tn, 233, olsa)
    for rid, hd, tn in (('10', 257, 'R'), ('28', 189, 'L')): seven(rid, hd, tn, 221, samb)
    # JYONA：RWY10 は右旋回で MIS を経て R-310、RWY28 は右旋回 HDG358 で R-310 へ
    pen = B.dep('10', 3.0, R=1.5); pen.direct(B.p(MIS), 'R'); B.put('m', pen); B.line('t', MIS, jyon)
    seven('28', 358, 'R', 310, jyon)
    B.fix('OMBOE', '≥10000', at=ombo); B.fix('SESEA', '≥8000', at=sese); B.fix('OLSAE', '≥9000', at=olsa)
    B.fix('SAMBO', '≥13000', at=samb); B.fix('JYONA', '≥3500', at=jyon); B.fix('HPE', '', at=hpe); B.fix('MQE', '', at=mqe)
    # REIWA TWO
    hese, show = P(B, 109, 6), P(B, 282, 7)
    tasho, taika, reiwa = P(B, 169, 14), P(B, 169, 18), P(B, 169, 32.9)
    pen = B.dep('10', 1.0, R=1.2); pen.go(hese); pen.turn_to_hdg(B.t(212), 'R')
    x = intercept_course(pen.p, pen.h, B.p(MIS), B.t(169))
    if x: pen.pts.append(x); pen.p = x
    B.put('m', pen)
    pen = B.dep('28', 1.0, R=2.5); pen.go(show); pen.turn_to_hdg(B.t(132), 'L')
    x = intercept_course(pen.p, pen.h, B.p(MIS), B.t(169))
    if x: pen.pts.append(x); pen.p = x
    B.put('m', pen)
    B.line('t', P(B, 169, 10), tasho, taika, reiwa)
    B.fix('HESEI', 'D6', at=hese); B.fix('SHOWA', 'D7', at=show); B.fix('TASHO', '≤4000', at=tasho); B.fix('TAIKA', '≥5200', at=taika); B.fix('REIWA', '≥10000', at=reiwa)
    done(B)
