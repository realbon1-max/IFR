# ヘリコプター用計器飛行方式（試行運用。AIP SUP 2026-12-24 版の各空港の SUP）を、チャートを1枚ずつ読んで線にする
# 対象：秋田・帯広・釧路・福島・南紀白浜・鳥取・花巻・宮崎・旭川・静岡・青森（CAT H）
# 位置は SUP に書かれた FAF の座標、VOR のラジアル／DME、滑走路の末端から作る。
# ティアドロップの旋回の向きは、FAF がアウトバウンドの線の右か左かで決める（チャートの絵と合わせて確かめた）。
from convlib import Proc
from geo import dest, gc, intercept_course
from conv_kanto import reg, go_dme, xtrack
from conv_kinki import icpt, hdg_icpt, labs

OUT = []


def done(B):
    OUT.append(B.out())


def ctear(B, nav, out, dme, inb, faf, R=1.4):
    """nav から out（°M）で dme まで出て、FAF のある側へ旋回し、FAF を通る inb（°M）のコースに乗る"""
    side = xtrack(B.p(faf), B.p(nav), B.t(out))
    return B.tear(nav, out, dme, 'R' if side > 0 else 'L', inb, faf, R=R)


def onthr(B, rid, nm):
    """滑走路 rid の末端から、進入側へ nm 手前（ILS／LOC の線上）"""
    r = B.rwy(rid)
    return dest(r['t'], (r['b'] + 180) % 360, nm)


def appr(B, nav, out, dme, inb, faf, m, rid=None):
    pen = ctear(B, nav, out, dme, inb, faf); pen.go(B.p(faf)); pen.go(m); B.put('m', pen)
    if rid: B.line('m', m, 'RW' + rid)
    B._tp = ('D%.1f %s' % (dme, nav), B.rd(nav, out, dme))


def fixes(B, nav, iaf, faf, faflab, m, mlab=''):
    """IAF（VOR）→ 旋回点 → FAF → MAPt の順に印を付ける（FMS はこの順で waypoint にする）"""
    B.fix(nav, iaf); B.fix(B._tp[0], '旋回', at=B._tp[1]); B.fix(faf, faflab); B.fix('MAPt', mlab, at=m)


# ------------------------------------------------------------------ RJSK 秋田（NR035/24）
def rjsk(D):
    V, A, N = -8.2, 'RJSK', 'UWE'
    reg(D, A, {'BONGA': ('393704.95N', '1400837.69E'), 'KYOWA': ('393627.22N', '1401830.89E')})

    def miss_ils(B, m):   # Climb to 800FT on HDG286°, via UWE R286 to UWE 4.8DME, turn right, direct to UWE, hold 4000FT
        uwe = B.p(N); pen = B.pen(m, 286); pen.R = 1.2
        for _ in range(200):
            if gc(uwe, pen.p) < 0.3 or pen.p[1] < uwe[1]: break
            pen.straight(0.1)
        pen.go(B.rd(N, 286, 4.8)); pen.direct(uwe, 'R'); B.put('x', pen); B.hold(N, 121, 'R')

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY28', var=V)
    m = onthr(B, '28', 0.5)          # MAPt D0.7 IUW（THR から 0.5NM）
    appr(B, N, 112, 8.5, 286, 'KYOWA', m, '28'); miss_ils(B, m)
    fixes(B, N, 'IAF 4000', 'KYOWA', 'FAF 1500', m, 'D0.7 IUW'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR Y RWY10', var=V)
    m = B.rd(N, 280, 0.1)            # MAPt は UWE（線の都合で 0.1NM 手前）
    appr(B, N, 269, 6.0, 100, 'BONGA', m)
    pen = B.pen(m, 100); pen.go(B.rd(N, 100, 5.0)); pen.R = 1.3; pen.direct(B.p(N), 'R'); B.put('x', pen); B.hold(N, 290, 'L')
    fixes(B, N, 'IAF 4000', 'BONGA', 'FAF 1305', m, ''); done(B)

    B = Proc(D, A, 'SID', 'COPTER KOMACHI REVERSAL', var=V)
    for rid, rd, t, nm in [('10', 105, 'L', 8.0), ('28', 285, 'R', 7.0)]:
        pen = B.dep(rid, 1.9, R=1.3); pen.go(B.rd(N, rd, nm)); pen.direct(B.p(N), t); B.put('m', pen)
        B.fix('D%.1f %s' % (nm, N), '', at=B.rd(N, rd, nm))
    B.fix(N, '≥6000'); done(B)


# ------------------------------------------------------------------ RJCB 帯広（NR036/24）
def rjcb(D):
    V, A, O = -10, 'RJCB', 'OBE'
    reg(D, A, {'ATAKU': ('424038.51N', '1431446.42E'), 'ENSIS': ('424639.83N', '1431115.39E')})

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY35', var=V)
    m = onthr(B, '35', 0.5)          # MAPt D0.6 IOB
    appr(B, O, 160, 6.6, 349, 'ATAKU', m, '35')
    # Climb to 900FT on HDG349°, turn right, via OBE R176 to OBE 5.4DME, turn right, direct to OBE, hold 3000FT
    pen = B.pen(m, 349); pen.straight(0.4); pen.R = 0.8; hdg_icpt(B, pen, 221, 'R', O, 176, 10)
    go_dme(B, pen, O, 5.4); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('x', pen); B.hold(O, 161, 'R', 3.5)
    fixes(B, O, 'IAF 3000', 'ATAKU', 'FAF 1500', m, 'D0.6 IOB'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR Y RWY17', var=V)
    m = B.rd(O, 341, 0.1)            # MAPt は OBE（線の都合で 0.1NM 手前）
    appr(B, O, 329, 6.0, 161, 'ENSIS', m)
    pen = B.pen(m, 176); go_dme(B, pen, O, 7.3); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('x', pen); B.hold(O, 301, 'L', 3.5)
    fixes(B, O, 'IAF 3000', 'ENSIS', 'FAF 1404', m, ''); done(B)


# ------------------------------------------------------------------ RJCK 釧路（NR050/24）
def rjck(D):
    V, A, T = -9, 'RJCK', 'TCE'
    reg(D, A, {'APOKA': ('430638.05N', '1440923.17E')})
    B = Proc(D, A, 'APP', 'COPTER ILS W or LOC W RWY17', var=V)
    m = onthr(B, '17', 0.5)          # MAPt D0.6 IKS
    appr(B, T, 337, 7.0, 168, 'APOKA', m, '17')
    pen = B.pen(m, 168); go_dme(B, pen, T, 5.5); pen.R = 1.4; pen.direct(B.p(T), 'L'); B.put('x', pen); B.hold(T, 328, 'R', 3.5)
    fixes(B, T, 'IAF 3500', 'APOKA', 'FAF 1600', m, 'D0.6 IKS'); done(B)


# ------------------------------------------------------------------ RJSF 福島（NR111/24）
def rjsf(D):
    V, A, F = -8, 'RJSF', 'FKE'
    reg(D, A, {'ASINA': ('371623.31N', '1402523.54E'), 'HATTO': ('371036.27N', '1402502.97E'), 'YASSI': ('370906.07N', '1402527.63E')})

    def miss_n(B, m, crs):   # Climb via FKE R008 to 3000FT, turn left, direct to FKE, hold 4200FT
        pen = B.pen(m, crs); pen.go(B.p(F)); pen.go(B.rd(F, 8, 5.0)); pen.R = 1.4; pen.direct(B.p(F), 'L'); B.put('x', pen)
        B.hold(F, 205, 'R')

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY01', var=V)
    m = onthr(B, '01', 0.5)          # MAPt D0.6 IFK
    appr(B, F, 205, 6.4, 10, 'YASSI', m, '01'); miss_n(B, m, 10)
    fixes(B, F, 'IAF 4200', 'YASSI', 'FAF 2500', m, 'D0.6 IFK'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR RWY01', var=V)
    m = B.rd(F, 206, 0.6)            # MAPt D0.6 FKE（インバウンド 026°）
    appr(B, F, 217, 6.0, 26, 'HATTO', m); miss_n(B, m, 26)
    fixes(B, F, 'IAF 4200', 'HATTO', 'FAF 2011', m, 'D0.6 FKE'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR Y RWY19', var=V)
    m = B.rd(F, 355, 0.9)            # MAPt D0.9 FKE（インバウンド 175°）
    appr(B, F, 7, 6.0, 175, 'ASINA', m)
    # Climb via FKE R175 to 3000FT, turn right, direct to FKE, hold 4000FT
    pen = B.pen(m, 175); pen.go(B.p(F)); pen.go(B.rd(F, 175, 4.5)); pen.R = 1.4; pen.direct(B.p(F), 'R'); B.put('x', pen); B.hold(F, 7, 'R')
    fixes(B, F, 'IAF 4000', 'ASINA', 'FAF 1912', m, 'D0.9 FKE'); done(B)


# ------------------------------------------------------------------ RJBD 南紀白浜（NR112/24）
def rjbd(D):
    V, A, N = -8, 'RJBD', 'NKE'
    reg(D, A, {'TEPAK': ('334210.77N', '1351926.19E'), 'VENEK': ('333709.28N', '1352524.16E')})

    B = Proc(D, A, 'APP', 'COPTER LOC Y RWY15', var=V)
    m = onthr(B, '15', 0.7)          # MAPt D1.8 INK（THR から 0.7NM）
    appr(B, N, 316, 5.1, 146, 'TEPAK', m, '15')
    pen = B.pen(m, 146); go_dme(B, pen, N, 3.0); pen.R = 1.2; pen.direct(B.p(N), 'R'); B.put('x', pen); B.hold(N, 305, 'L', 4.0)
    fixes(B, N, 'IAF 3000', 'TEPAK', 'FAF 1171', m, 'D1.8 INK'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR RWY33', var=V)
    m = B.rd(N, 135, 1.1)            # MAPt D1.1 NKE（インバウンド 315°）
    appr(B, N, 146, 6.1, 315, 'VENEK', m)
    pen = B.pen(m, 315); pen.go(B.p(N)); pen.go(B.rd(N, 315, 3.0)); pen.R = 1.2; pen.direct(B.p(N), 'L'); B.put('x', pen); B.hold(N, 176, 'L', 4.0)
    fixes(B, N, 'IAF 3000', 'VENEK', 'FAF 2331', m, 'D1.1 NKE'); done(B)


# ------------------------------------------------------------------ RJOR 鳥取（NR113/24）
def rjor(D):
    V, A, T = -8, 'RJOR', 'TRE'
    reg(D, A, {'IKEBA': ('353205.23N', '1340437.05E')})

    B = Proc(D, A, 'APP', 'COPTER ILS Y or LOC Y RWY10', var=V)
    m = onthr(B, '10', 0.5)          # MAPt D0.6 ITR
    appr(B, T, 292, 7.4, 101, 'IKEBA', m, '10')
    # Climb on HDG101° to 600FT, turn left, via TRE R030 to TRE 5.0DME, turn left, direct to TRE, hold 3000FT
    pen = B.pen(m, 101); pen.straight(1.0); pen.R = 1.0; hdg_icpt(B, pen, 0, 'L', T, 30, 5)
    go_dme(B, pen, T, 5.0); pen.R = 1.2; pen.direct(B.p(T), 'L'); B.put('x', pen); B.hold(T, 275, 'R', 3.5)
    fixes(B, T, 'IAF 3000', 'IKEBA', 'FAF 1300', m, 'D0.6 ITR'); done(B)

    B = Proc(D, A, 'SID', 'COPTER KURAYOSHI REVERSAL', var=V)
    for rid, h, t in [('10', 345, 'L'), ('28', 75, 'R')]:
        pen = B.dep(rid, 0.6, R=1.2); pen.turn_to_hdg(B.t(h), t); icpt(B, pen, T, 30, 8); go_dme(B, pen, T, 7.9)
        pen.R = 1.3; pen.direct(B.p(T), 'L'); B.put('m', pen)
    B.fix('D7.9 TRE', '', at=B.rd(T, 30, 7.9)); B.fix(T, '≥7000'); done(B)


# ------------------------------------------------------------------ RJSI 花巻（NR137/24）
def rjsi(D):
    V, A, H = -9, 'RJSI', 'HPE'
    reg(D, A, {'DUDEM': ('392917.65N', '1410859.83E'), 'ESNAK': ('392345.86N', '1410748.78E')})

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY20', var=V)
    m = onthr(B, '20', 0.5)          # MAPt D0.7 IHP
    appr(B, H, 10, 6.3, 199, 'DUDEM', m, '20')
    pen = B.pen(m, 199); pen.go(B.p(H)); pen.go(B.rd(H, 197, 3.5)); pen.R = 1.2; pen.direct(B.p(H), 'L'); B.put('x', pen); B.hold(H, 10, 'R')
    fixes(B, H, 'IAF 3000', 'DUDEM', 'FAF 1300', m, 'D0.7 IHP'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR Y RWY02', var=V)
    m = B.rd(H, 193, 0.9)            # MAPt D0.9 HPE（インバウンド 013°）
    appr(B, H, 178, 4.7, 13, 'ESNAK', m)
    pen = B.pen(m, 13); pen.go(B.p(H)); pen.go(B.rd(H, 13, 3.5)); pen.R = 1.2; pen.direct(B.p(H), 'R'); B.put('x', pen); B.hold(H, 187, 'L')
    fixes(B, H, 'IAF 3000', 'ESNAK', 'FAF 1107', m, 'D0.9 HPE'); done(B)

    B = Proc(D, A, 'SID', 'COPTER KITAKAMI REVERSAL', var=V)
    for rid, t in [('02', 'R'), ('20', 'L')]:   # 滑走路方位で 2800FT まで（チャートで約 4NM）→ HPE へ直行
        pen = B.dep(rid, 4.0, R=1.0); pen.direct(B.p(H), t); B.put('m', pen)
    B.fix(H, '≥6000'); done(B)


# ------------------------------------------------------------------ RJFM 宮崎（NR053/25）
def rjfm(D):
    V, A, M = -8, 'RJFM', 'MZE'
    reg(D, A, {'AKDAN': ('315258.59N', '1313147.46E')})
    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY27', var=V)
    m = onthr(B, '27', 0.5)          # MAPt D0.6 IMZ
    appr(B, M, 103, 6.8, 272, 'AKDAN', m, '27')
    # Climb to 500FT on HDG272°, turn right, via MZE R138 to MZE 6.8DME, turn right, direct to MZE, hold 4500FT
    pen = B.pen(m, 272); pen.straight(1.2); pen.R = 1.0; hdg_icpt(B, pen, 160, 'R', M, 138, 10)
    go_dme(B, pen, M, 6.8); pen.R = 1.4; pen.direct(B.p(M), 'R'); B.put('x', pen); B.hold(M, 109, 'L', 3.5)
    fixes(B, M, 'IAF 4500', 'AKDAN', 'FAF 1200', m, 'D0.6 IMZ'); done(B)


# ------------------------------------------------------------------ RJEC 旭川（NR098/25）
def rjec(D):
    V, A, W = -10, 'RJEC', 'AWE'
    reg(D, A, {'OMLEP': ('434230.18N', '1422454.52E'), 'BOUZU': ('433522.72N', '1423005.63E')})

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY34', var=V)
    m = onthr(B, '34', 0.5)          # MAPt D0.7 IAW
    appr(B, W, 175, 7.1, 344, 'BOUZU', m, '34')
    # Climb on HDG344° to 1200FT, turn right to intercept and proceed via AWE R040 to 7.0DME, turn right, direct to AWE, hold 5000FT
    pen = B.pen(m, 344); pen.straight(0.8); pen.R = 1.2; hdg_icpt(B, pen, 85, 'R', W, 40, 8)
    go_dme(B, pen, W, 7.0); pen.R = 1.8; pen.direct(B.p(W), 'R'); B.put('x', pen); B.hold(W, 175, 'L', 3.5)
    fixes(B, W, 'IAF 5000', 'BOUZU', 'FAF 2300', m, 'D0.7 IAW'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR RWY16', var=V)
    m = B.rd(W, 333, 1.1)            # MAPt D1.1 AWE（インバウンド 153°）
    appr(B, W, 346, 5.1, 153, 'OMLEP', m)
    # Climb via AWE R153 to 3000FT, turn right, direct to AWE, hold 5000FT（3000FT はチャートで約 D5）
    pen = B.pen(m, 153); pen.go(B.p(W)); pen.go(B.rd(W, 153, 5.0)); pen.R = 1.3; pen.direct(B.p(W), 'R'); B.put('x', pen); B.hold(W, 346, 'L', 3.5)
    fixes(B, W, 'IAF 5000', 'OMLEP', 'FAF 2295', m, 'D1.1 AWE'); done(B)

    B = Proc(D, A, 'SID', 'COPTER HIGUMA REVERSAL', var=V)
    pen = B.dep('16', 5.0, R=1.3); pen.direct(B.p(W), 'L'); B.put('m', pen)           # 3500FT まで滑走路方位（約 5NM）
    pen = B.dep('34', 1.0, R=1.0); hdg_icpt(B, pen, 40, 'R', W, 5, 10); go_dme(B, pen, W, 8.0); pen.R = 1.3; pen.direct(B.p(W), 'R'); B.put('m', pen)
    B.fix('D8.0 AWE', '', at=B.rd(W, 5, 8.0)); B.fix(W, '≥5000'); done(B)


# ------------------------------------------------------------------ RJNS 静岡（NR119/25）
def rjns(D):
    V, A, S = -8, 'RJNS', 'SZE'
    reg(D, A, {'RUPIX': ('344610.94N', '1381605.57E')})

    def r161(B, pen, nm):
        hdg_icpt(B, pen, 116, 'L', S, 161, 8); go_dme(B, pen, S, nm); return pen

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY30', var=V)
    m = onthr(B, '30', 0.5)          # MAPt D0.6 ISZ
    appr(B, S, 130, 8.0, 300, 'RUPIX', m, '30')
    # Climb to 1200FT on HDG300°, turn left HDG116° to intercept SZE R161 to 7.0DME, turn left, direct to SZE, hold 7000FT
    pen = B.pen(m, 300); pen.straight(1.0); pen.R = 1.2; r161(B, pen, 7.0); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen)
    B.hold(S, 103, 'L', 3.5)
    fixes(B, S, 'IAF 7000', 'RUPIX', 'FAF 1600', m, 'D0.6 ISZ'); done(B)

    B = Proc(D, A, 'SID', 'COPTER MAKINOHARA REVERSAL', var=V)
    pen = B.dep('12', 1.0, R=1.2); hdg_icpt(B, pen, 200, 'R', S, 161, 8); go_dme(B, pen, S, 10.0); pen.R = 1.8; pen.direct(B.p(S), 'L'); B.put('m', pen)
    pen = B.dep('30', 1.3, R=1.2); r161(B, pen, 10.0); pen.R = 1.8; pen.direct(B.p(S), 'L'); B.put('m', pen)
    B.fix('D10.0 SZE', '', at=B.rd(S, 161, 10.0)); B.fix(S, '≥7000'); done(B)


# ------------------------------------------------------------------ RJSA 青森（NR014/26）
def rjsa(D):
    V, A, M = -9, 'RJSA', 'MRE'
    reg(D, A, {'OSULO': ('404245.31N', '1403906.74E'), 'PONJA': ('404645.83N', '1404557.77E')})

    B = Proc(D, A, 'APP', 'COPTER ILS X or LOC X RWY24', var=V)
    m = onthr(B, '24', 0.5)          # MAPt D0.7 IMR
    appr(B, M, 50, 6.3, 241, 'PONJA', m, '24')
    pen = B.pen(m, 241); go_dme(B, pen, M, 3.0); pen.R = 1.2; pen.direct(B.p(M), 'R'); B.put('x', pen); B.hold(M, 43, 'L')
    fixes(B, M, 'IAF 3500', 'PONJA', 'FAF 1900', m, 'D0.7 IMR'); done(B)

    B = Proc(D, A, 'APP', 'COPTER VOR X RWY06', var=V)
    m = B.rd(M, 246, 1.6)            # MAPt D1.6 MRE（R246 上）
    appr(B, M, 259, 5.5, 66, 'OSULO', m)
    # Climb to 3000FT, via MRE R246 to MRE, turn left, via MRE R014 to MRE 2.0DME, turn left, direct to MRE and hold
    pen = B.pen(m, 66); pen.go(B.p(M)); pen.R = 0.8; hdg_icpt(B, pen, 330, 'L', M, 14, 4); pen.go(B.rd(M, 14, 2.0))
    pen.R = 0.8; pen.direct(B.p(M), 'L'); B.put('x', pen); B.hold(M, 180, 'R')
    fixes(B, M, 'IAF 3000', 'OSULO', 'FAF 1456', m, 'D1.6 MRE'); done(B)

    B = Proc(D, A, 'SID', 'COPTER TSUGARU REVERSAL', var=V)
    for rid, h, t in [('06', 286, 'L'), ('24', 16, 'R')]:
        pen = B.dep(rid, 1.5, R=1.0); pen.turn_to_hdg(B.t(h), t)
        x = intercept_course(pen.p, pen.h, B.p(M), B.t(331))
        if x and gc(pen.p, x) < 12: pen.pts.append(x); pen.p = x; pen.h = B.t(331)
        pen.go(B.rd(M, 331, 7.0)); pen.R = 1.5; pen.direct(B.p(M), 'L'); B.put('m', pen)
    B.fix('D7.0 MRE', '', at=B.rd(M, 331, 7.0)); B.fix(M, '≥6000'); done(B)


def build(D):
    del OUT[:]
    for f in (rjsk, rjcb, rjck, rjsf, rjbd, rjor, rjsi, rjfm, rjec, rjns, rjsa):
        f(D)
    return OUT
