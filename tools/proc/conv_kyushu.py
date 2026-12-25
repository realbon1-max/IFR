# 九州・奄美の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
# 位置はチャートに書かれた waypoint の座標、VOR のラジアル／DME、滑走路の末端から作る。
import math
from convlib import Proc, dms
from geo import dest, brg, gc, Pen, intercept_course, adiff
from conv_kanto import reg, turn_icpt, go_dme, arc_to_line, fill_rw, xtrack
from conv_kinki import icpt, hdg_icpt, inb_icpt, cross, labs, ma_direct
from conv_hokkaido import tear as tear1

OUT = []


def done(B):
    OUT.append(B.out())


def rad(B, nav, fix):
    """nav から見た fix のラジアル（°M）"""
    p = fix if isinstance(fix, (list, tuple)) else B.p(fix)
    return (brg(B.p(nav), p) - B.var) % 360


def xr(B, n1, r1, n2, r2):
    """n1 のラジアル r1 と n2 のラジアル r2（どちらも°M）の交点"""
    return intercept_course(B.p(n1), B.t(r1), B.p(n2), B.t(r2))


def via(B, pen, X, turn, nxt):
    """今の針路で X に向かい、手前から turn の向きに回って nxt へ（X で針路が変わる区間の角を丸める）"""
    h1 = brg(X, B.p(nxt)); d = abs(adiff(h1, pen.h))
    lead = min(pen.R * math.tan(math.radians(d / 2)), gc(pen.p, X) * 0.9)
    pen.go(dest(X, (pen.h + 180) % 360, lead)); pen.direct(B.p(nxt), turn)
    return pen


def mapt(B, rid, nm):
    """滑走路 rid の末端から、進入側へ nm 手前の点"""
    r = B.rwy(rid)
    return dest(r['t'], (r['b'] + 180) % 360, nm)


def mit(D, apt):
    """見島 TACAN（MIT）はチャートに座標がない。築城 SID の『MINNE = MIT R180/35.0DME』から、MINNE の真北（磁方位360°）35NM に置く"""
    f = D['NAV']['F']['MINNE']
    D['PCD'].setdefault(apt, {})['MIT'] = dest([f[0], f[1]], 352, 35.0)


# ------------------------------------------------------------------ RJFF 福岡
def rjff(D):
    V = -8
    A = 'RJFF'
    G, K = 'DGC', 'IKE'

    def h_ike(B): B.hold(K, 74, 'L', 4.0)              # IKE の西、インバウンド 074 左旋回
    def h_aktib(B): B.hold('AKTIB', 158, 'R', 5.9)     # D11.1→D17.0 IFO
    def h_bixab(B): B.hold('BIXAB', 158, 'R', 6.5)     # D12.5→D19.0 IFN
    def h_adpar(B): B.hold('ADPAR', 338, 'L', 5.9)     # D17.1→D23.0 IFF
    def h_bubti(B): B.hold('BUBTI', 338, 'L', 6.4)     # D18.6→D25.0 IFW
    def h_lager(B): B.hold('LAGER', 158, 'R', 6.1)     # D13.9→D20.0 DGC

    def ma16(B, m, hdg=True):
        # HDG158 で 1600FT → DGC R160 で YAMEK → 右旋回 HDG353 で IKE R128 に乗り IKE
        pen = B.pen(m, 158)
        if hdg: pen.straight(1.5)
        pen.go(B.p('YAMEK')); pen.R = 1.5; inb_icpt(B, pen, 353, 'R', K, 128); pen.go(B.p(K)); B.put('x', pen); h_ike(B)

    def ma34(B, m):
        # DGC へ直行 → 左旋回 IKE R106 で IKE
        pen = B.pen(m, 338); pen.go(B.p(G)); pen.R = 1.2; pen.direct(B.p(K), 'L'); B.put('x', pen); h_ike(B)

    B = Proc(D, A, 'APP', 'ILS or LOC RWY16L', var=V)
    m = mapt(B, '16L', 0.7)
    h_aktib(B); B.line('m', 'ENTIX', 'AKTIB', 'ADMUB', B.thr('16L')); ma16(B, m)
    labs(B, {'ENTIX': 'IAF 2000', 'AKTIB': 'IF 2000', 'ADMUB': 'FAF 1960', 'MAPt': ('D0.9 IFO', m), 'YAMEK': '≥5000', K: 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'LOC RWY16R', var=V)
    m = mapt(B, '16R', 0.5)
    h_bixab(B); B.line('m', 'ENTIX', 'BIXAB', 'BIVUK', m); ma16(B, m)
    labs(B, {'ENTIX': 'IAF 2000', 'BIXAB': 'IF 2000', 'BIVUK': 'FAF 1960', 'MAPt': ('D2.1 IFN', m), 'YAMEK': '≥5000', K: 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS or LOC RWY34R', var=V)
    m = mapt(B, '34R', 0.5)
    h_adpar(B); B.line('m', 'DAZAI', 'ADPAR'); B.line('m', 'KIGUS', 'ADPAR', 'ANGAG', B.thr('34R')); ma34(B, m)
    labs(B, {'DAZAI': 'IAF 5000', 'KIGUS': 'IAF 5000', 'ADPAR': 'IF 4000', 'ANGAG': 'FAF 3870', 'MAPt': ('D0.6 IFF', m), K: 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'LOC RWY34L', var=V)
    m = B.thr('34L')
    h_bubti(B); B.line('m', 'DAZAI', 'BUBTI'); B.line('m', 'KIGUS', 'BUBTI', 'BEGNI', m); ma34(B, m)
    labs(B, {'DAZAI': 'IAF 5000', 'KIGUS': 'IAF 5000', 'BUBTI': 'IF 4000', 'BEGNI': 'FAF 3923', 'MAPt': ('D1.5 IFW', m), K: 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN RWY16L', var=V)
    m = B.rd(G, 158, 5.4)
    h_lager(B); B.line('m', 'LAGER', G, m)
    # R158 で D12.0 → 右旋回 → 13.9DME 時計回り ARC で LAGER
    B.line('x', m, B.rd(G, 158, 12.0), B.rd(G, 172, 13.9)); B.arc('x', G, 13.9, 172, rad(B, G, 'LAGER'), 'R')
    labs(B, {'LAGER': 'IF/MAHF 3000', G: 'FAF 1750', 'MAPt': ('D5.4', m), 'D12.0': ('', B.rd(G, 158, 12.0))}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY16L', var=V)
    m = B.rd(G, 158, 5.4)
    B.hold(G, 322, 'L', 3.5)                             # DGC の南東、インバウンド 322 左旋回
    pen = tear1(B, G, 322, 10.0, 158); pen.go(B.p(G)); pen.go(m); B.put('m', pen); ma16(B, m, hdg=False)
    labs(B, {G: 'IAF 5000 / FAF 1750', 'D11.0': ('1800', B.rd(G, 322, 10.0)), 'MAPt': ('D5.4', m), 'YAMEK': '≥5000', K: 'MAHF'}); done(B)

    # ---- SID
    def dep16(B, rid):
        pen = B.dep(rid, 1.0, R=0.9); pen.direct(B.rd(G, 160, 9.0), 'R'); return pen

    def dep34(B, rid):     # 滑走路方位で 3000FT → 右旋回 HDG176 で DGC R146 に乗る
        pen = B.dep(rid, 10.0, R=0.9); hdg_icpt(B, pen, 176, 'R', G, 146, 20); return pen

    B = Proc(D, A, 'SID', 'FUKUOKA', var=V)
    for r in ('16L', '16R'):
        pen = dep16(B, r); pen.go(B.p('YAMEK')); pen.R = 2.0; inb_icpt(B, pen, 320, 'R', G, 179, 30); pen.go(B.p(G)); B.put('m', pen)
    for r in ('34R', '34L'):
        pen = B.dep(r, 0.5, R=0.9); pen.direct(B.p(G), 'R'); B.put('m', pen)
    labs(B, {'YAMEK': '≥5000', G: 'MRA 7000'}); done(B)

    B = Proc(D, A, 'SID', 'OGUNI', var=V)
    for r in ('16L', '16R'):
        pen = dep16(B, r); pen.go(B.rd(G, 160, 30.0)); pen.R = 1.5; pen.direct(B.p('OGUNI'), 'L'); B.put('m', pen)
    for r in ('34R', '34L'):
        pen = dep34(B, r); pen.go(B.p('OGUNI')); B.put('m', pen)
    B.line('t', 'OGUNI', 'TFE')
    labs(B, {'D28.0': ('FL150-200', B.rd(G, 160, 28.0)), 'OGUNI': '≥FL150', 'TFE': 'MUSASHI'}); done(B)

    B = Proc(D, A, 'SID', 'YAMEK', var=V)
    for r in ('16L', '16R'):
        pen = dep16(B, r); pen.go(B.p('YAMEK')); B.put('m', pen)
    for r in ('34R', '34L'):
        pen = dep34(B, r); pen.go(B.rd(G, 146, 17.6)); pen.R = 1.5; pen.direct(B.p('YAMEK'), 'R'); B.put('m', pen)
    B.line('t', 'YAMEK', 'MIZMA', 'SGE')
    labs(B, {'YAMEK': '≥5000', 'MIZMA': '≥8000', 'SGE': 'SAGA'}); done(B)

    B = Proc(D, A, 'SID', 'YAMGA', var=V)
    for r in ('16L', '16R'):
        pen = dep16(B, r); pen.go(B.p('YAMGA')); B.put('m', pen)
    for r in ('34R', '34L'):
        pen = dep34(B, r); pen.go(B.p('YURRY')); pen.R = 1.0; pen.direct(B.p('YAMGA'), 'R'); B.put('m', pen)
    B.line('t', 'YAMGA', 'ABECK', 'KUE')
    labs(B, {'YURRY': '', 'YAMGA': '≥13000', 'ABECK': '', 'KUE': 'KUMAMOTO'}); done(B)

    # ---- STAR
    B = Proc(D, A, 'STAR', 'EBISU-A_B  IKI-A_B', var=V)
    h_ike(B); B.hold('EBISU', 254, 'L', 8.8); h_lager(B)
    for crs, end in ((338, 'AKTIB'), (336, 'BIXAB')):
        X = xr(B, K, 74, G, crs)
        pen = B.pen(K, 74); pen.R = 1.5; via(B, pen, X, 'R', end); B.put('m', pen)
        pen = B.pen('EBISU', 254); pen.R = 1.5; via(B, pen, X, 'L', end); B.put('m', pen)
    labs(B, {K: 'IKI', 'EBISU': 'EBISU', 'LAGER': '≥3000', 'AKTIB': '≥2000（A）', 'BIXAB': '≥2000（B）'}); done(B)

    B = Proc(D, A, 'STAR', 'EBISU-E_W  IKI-E_W', var=V)
    h_ike(B); B.hold('EBISU', 254, 'L', 8.8); B.hold('IGDER', 173, 'R', 5.8)
    X1 = xr(B, K, 74, 'SGE', 353)
    pen = B.pen(K, 74); pen.R = 1.5; via(B, pen, X1, 'R', 'IGDER'); B.put('m', pen)
    pen = B.pen('EBISU', 254); pen.R = 1.5; via(B, pen, X1, 'L', 'IGDER'); B.put('m', pen)
    X2 = xr(B, 'KUE', 329, 'SGE', 64)
    pen = B.pen('IGDER', 149); pen.R = 1.5; via(B, pen, X2, 'L', 'ADPAR'); B.put('m', pen)
    labs(B, {K: 'IKI', 'EBISU': 'EBISU', 'D36.0': ('7000-10000', B.rd('SGE', 353, 36.0)), 'IGDER': '',
             'D35.0 KUE': ('≥6000', B.rd('KUE', 329, 35.0)), 'ADPAR': '≥4000（E）', 'BUBTI': '≥4000（W）'}); done(B)


# ------------------------------------------------------------------ RJFR 北九州
def rjfr(D):
    V = -8
    A = 'RJFR'
    S = 'SWE'

    def h_asari(B): B.hold('ASARI', 264, 'R', 6.0)    # D9.5→D15.5 SWE
    def h_swe(B): B.hold(S, 77, 'L', 3.5)             # SWE の西、インバウンド 077 左旋回

    def ma_l(B, pen):   # 左旋回で SWE R084 に乗り ASARI
        pen.R = 1.0; hdg_icpt(B, pen, 50, 'L', S, 84, 15); pen.go(B.p('ASARI')); B.put('x', pen); h_asari(B)

    t18 = Proc(D, A, 'APP', '', var=V).thr('18')
    m = mapt(Proc(D, A, 'APP', '', var=V), '18', 0.5)   # MAPt D0.7 IKQ（目安：末端の 0.5NM 手前）

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY18', var=V)
    h_swe(B); pen = tear1(B, S, 18, 9.5, 178); pen.go(t18); B.put('m', pen)
    pen = B.pen(m, 178); pen.straight(0.8); ma_l(B, pen)
    labs(B, {S: 'IAF 4500', 'D9.7': ('3100', B.rd(S, 18, 9.5)), 'MAPt': ('D0.7 IKQ', m), 'ASARI': 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'LOC Y RWY18', var=V)
    h_swe(B); pen = tear1(B, S, 22, 8.0, 178); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 178); ma_l(B, pen)
    labs(B, {S: 'IAF 4500', 'D2400': ('2400', B.rd(S, 22, 8.0)), 'MAPt': ('D0.7 IKQ', m), 'ASARI': 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m1 = B.rd(S, 84, 1.0)
    h_asari(B); B.line('m', 'ASARI', m1)
    pen = B.pen(m1, 264); ma_l(B, pen)
    labs(B, {'ASARI': 'IAF/MAHF 4000', 'MAPt': ('D1.0', m1)}); done(B)

    B = Proc(D, A, 'APP', 'VOR B', var=V)
    m1 = B.rd(S, 94, 1.0)
    h_swe(B); pen = tear1(B, S, 74, 9.0, 274); pen.go(m1); B.put('m', pen)
    pen = B.pen(m1, 274); ma_l(B, pen)
    labs(B, {S: 'IAF 4500', 'D1600': ('1600', B.rd(S, 74, 9.0)), 'MAPt': ('D1.0', m1), 'ASARI': 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY18', var=V)
    h_swe(B); pen = tear1(B, S, 36, 8.0, 196); pen.go(B.p(S)); B.put('m', pen)
    pen = B.pen(S, 196); pen.straight(0.3); ma_l(B, pen)
    labs(B, {S: 'IAF 4500 / MAPt', 'D2000': ('2000', B.rd(S, 36, 8.0)), 'ASARI': 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'SID', 'ASARI', var=V)
    pen = B.dep('18', 0.6, R=0.8); hdg_icpt(B, pen, 39, 'L', S, 84, 15); pen.go(B.p('ASARI')); B.put('m', pen)
    pen = B.dep('36', 0.6, R=0.8); hdg_icpt(B, pen, 129, 'R', S, 84, 15); pen.go(B.p('ASARI')); B.put('m', pen)
    X1 = xr(B, S, 84, 'UBE', 133); X2 = xr(B, 'UBE', 133, 'MYE', 257)
    pen = B.pen('ASARI', 84); pen.R = 2.0; via(B, pen, X1, 'R', 'HIMEH'); pen.R = 2.0; via(B, pen, X2, 'L', 'MYE'); B.put('t', pen)
    B.line('t', 'HIMEH', 'TFE')
    labs(B, {'D8.0': ('≥3000', B.rd(S, 84, 8.0)), 'ASARI': '', 'HIMEH': '', 'MYE': 'MATSUYAMA', 'TFE': 'MUSASHI'}); done(B)

    B = Proc(D, A, 'SID', 'ONGHA', var=V)
    pen = B.dep('18', 0.6, R=0.8); pen.direct(B.p(S), 'L'); B.put('m', pen)
    pen = B.dep('36', 0.6, R=0.8); pen.direct(B.p(S), 'R'); B.put('m', pen)
    B.line('m', S, 'ONGHA')
    labs(B, {S: '≥3000', 'ONGHA': ''}); done(B)


# ------------------------------------------------------------------ RJFS 佐賀
def rjfs(D):
    V = -8
    A = 'RJFS'
    S = 'SGE'

    def h_s(B): B.hold(S, 142, 'L', 3.5)              # SGE の北西、インバウンド 142 左旋回
    def h_milep(B): B.hold('MILEP', 14, 'R', 4.8)     # D16.2→D21.0 SGE

    def ma29(B, pen):   # 左 HDG090 で SGE R135 → 9.0DME → 左旋回 SGE
        pen.R = 1.2; hdg_icpt(B, pen, 90, 'L', S, 135, 15); go_dme(B, pen, S, 9.0)
        pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen); h_s(B)

    def ma194(B, m):    # 左旋回で SGE R194 → 左旋回 SGE（9.0DME 以内）
        pen = B.pen(m, 14); pen.R = 1.0; hdg_icpt(B, pen, 220, 'L', S, 194, 10); go_dme(B, pen, S, 7.5)
        pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen); h_s(B)

    B = Proc(D, A, 'APP', 'ILS or LOC RWY29', var=V)
    m = mapt(B, '29', 0.5)
    h_s(B); pen = tear1(B, S, 122, 9.0, 286); pen.go(B.p('SASSY')); pen.go(B.thr('29')); B.put('m', pen)
    pen = B.pen(m, 286); pen.straight(1.2); ma29(B, pen)
    labs(B, {S: 'IAF 5000', 'D2400': ('2400', B.rd(S, 122, 9.0)), 'SASSY': 'FAF 1769', 'MAPt': ('D0.6 ISG', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY29', var=V)
    m = B.thr('29')
    h_s(B); pen = tear1(B, S, 118, 9.0, 282); pen.go(B.p('MOSSA')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 282); pen.straight(1.2); ma29(B, pen)
    labs(B, {S: 'IAF 5000', 'D2400': ('2400', B.rd(S, 118, 9.0)), 'MOSSA': 'FAF 1648', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY11', var=V)
    B.hold(S, 300, 'L', 3.5)                         # SGE の南東、インバウンド 300 左旋回
    pen = tear1(B, S, 274, 10.0, 110); pen.go(B.p('MITCH')); pen.go(B.p(S)); B.put('m', pen)
    pen = B.pen(S, 110); pen.straight(1.2); pen.R = 1.2; hdg_icpt(B, pen, 288, 'R', S, 243, 15); go_dme(B, pen, S, 7.0)
    pen.R = 1.5; pen.direct(B.p(S), 'R'); B.put('x', pen)
    labs(B, {S: 'IAF 5000 / MAPt', 'D2500': ('2500', B.rd(S, 274, 10.0)), 'MITCH': 'FAF 1617'}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(S, 194, 1.2)
    h_milep(B); B.line('m', 'MILEP', 'UGAMU', m); ma194(B, m)
    labs(B, {'MILEP': 'IAF 6000', 'UGAMU': '5000', 'D9.3': ('1600', B.rd(S, 194, 9.3)), 'MAPt': ('D1.2', m), S: 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR B', var=V)
    m = B.rd(S, 250, 1.3)
    h_milep(B); B.line('m', 'MILEP', 'UGAMU', 'OHKOK'); B.arc('m', S, 9.3, rad(B, S, 'OHKOK'), rad(B, S, 'GATAL'), 'R'); B.line('m', 'GATAL', 'NEKKY', m)
    pen = B.pen(m, 70); pen.R = 1.0; hdg_icpt(B, pen, 239, 'R', S, 194, 10); go_dme(B, pen, S, 7.0)
    pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen); h_s(B)
    labs(B, {'MILEP': 'IAF 6000', 'UGAMU': '5000', 'OHKOK': '4000', 'GATAL': 'IF 2800', 'NEKKY': 'FAF', 'MAPt': ('D1.3', m), S: 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR C', var=V)
    m = B.rd(S, 194, 1.2)
    h_s(B); pen = tear1(B, S, 214, 7.0, 14); pen.go(m); B.put('m', pen); ma194(B, m)
    labs(B, {S: 'IAF 5000', 'D6.0': ('4000', B.rd(S, 214, 6.0)), 'MAPt': ('D1.2', m)}); done(B)

    B = Proc(D, A, 'SID', 'SAGA  ARIAKE', var=V)
    # SAGA REVERSAL：R135 → 9.0DME → 左旋回 SGE
    pen = B.dep('11', 0.6, R=1.0); hdg_icpt(B, pen, 150, 'R', S, 135, 10)
    go_dme(B, pen, S, 9.0); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('m', pen)
    pen = B.dep('29', 0.6, R=1.0); hdg_icpt(B, pen, 90, 'L', S, 135, 10)
    go_dme(B, pen, S, 9.0); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('m', pen)
    # ARIAKE REVERSAL：R243 → 7.0DME → 右旋回 SGE
    pen = B.dep('11', 0.6, R=1.0); hdg_icpt(B, pen, 288, 'R', S, 243, 10)
    go_dme(B, pen, S, 7.0); pen.R = 1.3; pen.direct(B.p(S), 'R'); B.put('m', pen)
    pen = B.dep('29', 0.6, R=1.0); hdg_icpt(B, pen, 198, 'L', S, 243, 10)
    go_dme(B, pen, S, 7.0); pen.R = 1.3; pen.direct(B.p(S), 'R'); B.put('m', pen)
    # トランジション：R195 で 18.0DME → 左 KUE R271 で KUE ／ 右 OLE 直行
    d18 = B.rd(S, 195, 18.0)
    pen = B.pen(S, 195); pen.go(d18); pen.R = 2.0; inb_icpt(B, pen, 120, 'L', 'KUE', 271, 30); pen.go(B.p('KUE')); B.put('t', pen)
    pen = B.pen(S, 195); pen.go(d18); pen.R = 2.0; pen.direct(B.p('OLE'), 'R'); B.put('t', pen)
    labs(B, {S: '6000', 'D9.0': ('', B.rd(S, 135, 9.0)), 'D7.0': ('', B.rd(S, 243, 7.0)), 'D6.0': ('6000', B.rd(S, 195, 6.0)),
             'D18.0': ('≥10000', d18), 'KUE': 'KUMAMOTO', 'OLE': 'NAGASAKI'}); done(B)

    B = Proc(D, A, 'STAR', 'IRPIN NORTH  IRPIN SOUTH', var=V)
    h_milep(B); B.line('m', 'IRPIN', 'MILEP'); pen = B.pen('IRPIN', 282); pen.R = 1.3
    pen.go(dest(B.p('MILEP'), B.t(102), 1.4)); pen.direct(B.p('UGAMU'), 'R'); pen.go(B.p(S)); B.put('m', pen)
    labs(B, {'IRPIN': '', 'MILEP': '6000', 'UGAMU': '', S: '≥5000'}); done(B)


# ------------------------------------------------------------------ RJFO 大分
def rjfo(D):
    V = -8
    A = 'RJFO'
    T = 'TFE'

    def h_t(B): B.hold(T, 225, 'L', 3.5)               # TFE の北東、インバウンド 225 左旋回
    def h_jewel(B): B.hold('JEWEL', 218, 'L', 5.0)     # D11.0→D16.0 TFE

    def ma01(B, m):     # HDG007 で TFE 2.0DME → 右 HDG136 で R091 → 左旋回 TFE
        pen = B.pen(m, 7); go_dme(B, pen, T, 2.0); pen.R = 1.0; hdg_icpt(B, pen, 136, 'R', T, 91, 15)
        go_dme(B, pen, T, 10.5); pen.R = 1.6; pen.direct(B.p(T), 'L'); B.put('x', pen); h_t(B)

    t01 = Proc(D, A, 'APP', '', var=V).thr('01')
    B = Proc(D, A, 'APP', 'ILS Y or LOC RWY01', var=V)
    m = mapt(B, '01', 0.5)
    h_t(B); pen = tear1(B, T, 203, 9.0, 7); pen.go(B.p('SONIC')); pen.go(t01); B.put('m', pen); ma01(B, m)
    labs(B, {T: 'IAF 3000', 'D1900': ('1900', B.rd(T, 203, 9.0)), 'SONIC': 'FAF 1770', 'MAPt': ('D0.6 ITF', m)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z RWY01', var=V)
    h_t(B); B.line('m', 'NOLEL', 'SONIC', t01); ma01(B, m)
    labs(B, {'NOLEL': 'IF 1800', 'SONIC': 'FAF 1800', T: 'MAHF 3000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(T, 38, 1.7)
    h_jewel(B); B.line('m', 'JEWEL', 'IGMAN', m)
    # R218 で 1.1DME → 左 HDG046 で R091 → 13.0DME → 反時計回り ARC で R038 → JEWEL
    pen = B.pen(m, 218); pen.go(B.rd(T, 218, 1.1)); pen.R = 1.0; hdg_icpt(B, pen, 46, 'L', T, 91, 10); go_dme(B, pen, T, 13.0); B.put('x', pen)
    B.arc('x', T, 13.0, 91, 38, 'L'); B.line('x', B.rd(T, 38, 13.0), 'JEWEL')
    labs(B, {'JEWEL': 'IF/MAHF 3000', 'IGMAN': 'FAF', 'MAPt': ('D1.7', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY01', var=V)
    m = B.rd(T, 177, 2.5)
    h_t(B); pen = tear1(B, T, 195, 9.0, 357); pen.go(B.p('PATRO')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 357); pen.R = 1.0; pen.direct(B.rd(T, 91, 3.0), 'R'); pen.h = B.t(91); go_dme(B, pen, T, 9.0)
    pen.R = 1.5; pen.direct(B.p(T), 'L'); B.put('x', pen)
    labs(B, {T: 'IAF/MAHF 3000', 'D1900': ('1900', B.rd(T, 195, 9.0)), 'PATRO': 'FAF 1986', 'MAPt': ('D2.5', m)}); done(B)

    B = Proc(D, A, 'SID', 'MUSASHI', var=V)
    pen = B.dep('01', 0.8, R=0.8); hdg_icpt(B, pen, 177, 'R', T, 132, 10); go_dme(B, pen, T, 10.0)
    pen.R = 1.3; pen.direct(B.p(T), 'R'); B.put('m', pen)
    pen = B.dep('19', 0.3, R=0.8); pen.direct(B.rd(T, 132, 3.0), 'L'); pen.h = B.t(132); go_dme(B, pen, T, 10.0)
    pen.R = 1.3; pen.direct(B.p(T), 'R'); B.put('m', pen)
    labs(B, {T: '≥4000', 'D10.0': ('', B.rd(T, 132, 10.0))}); done(B)

    B = Proc(D, A, 'STAR', 'JEWEL', var=V)
    h_jewel(B); B.line('m', 'DONKO', 'JEWEL')
    labs(B, {'DONKO': '≥5000', 'JEWEL': '≥3000'}); done(B)


# ------------------------------------------------------------------ RJFA 芦屋
def rjfa(D):
    V = -8
    A = 'RJFA'
    H = 'AHT'
    fill_rw(D, A)
    mit(D, A)

    def h_heiwa(B): B.hold('HEIWA', 230, 'R', 6.0)     # D12.0→D18.0 AHT

    B = Proc(D, A, 'APP', 'TACAN RWY12', var=V)
    m = B.rd(H, 294, 1.0)
    h_heiwa(B); B.arc('m', H, 12.0, 50, 294, 'L'); B.line('m', B.rd(H, 294, 12.0), B.rd(H, 294, 6.0), m)
    pen = B.pen(m, 114); pen.go(B.p(H)); pen.R = 1.0; pen.direct(B.p('HEIWA'), 'L'); B.put('x', pen)
    labs(B, {'HEIWA': 'IAF/MAHF 5000', 'IF': ('IF 1800', B.rd(H, 294, 12.0)), 'FAF': ('FAF D6.0', B.rd(H, 294, 6.0)), 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'ASHIYA REVERSAL  ASHIYA EAST  MISHIMA', var=V)
    for r, t in (('12', 'L'), ('30', 'R')):
        pen = B.dep(r, 0.5, R=1.0); pen.direct(B.rd(H, 30, 4.0), t); pen.h = B.t(30); go_dme(B, pen, H, 35.0); B.put('m', pen)
    # REVERSAL：R030 から左旋回で R030 を AHT へ（35DME 以内）
    pen = B.pen(B.rd(H, 30, 30.0), 30); pen.R = 2.0; inb_icpt(B, pen, 240, 'L', H, 30, 10); pen.go(B.p(H)); B.put('t', pen)
    # EAST：D23.0 で右旋回 IWT R287 で IWT ／ MISHIMA：D35.0 で右旋回 MIT R216 で MIT
    pen = B.pen(B.rd(H, 30, 23.0), 30); pen.R = 2.0; pen.direct(B.p('IWT'), 'R'); B.put('t', pen)
    pen = B.pen(B.rd(H, 30, 35.0), 30); pen.R = 2.0; pen.direct(B.p('MIT'), 'R'); B.put('t', pen)
    labs(B, {H: '', 'D23.0': ('≥8000', B.rd(H, 30, 23.0)), 'D35.0': ('≥FL170', B.rd(H, 30, 35.0)), 'IWT': 'KUGA', 'MIT': 'MISHIMA'}); done(B)

    B = Proc(D, A, 'STAR', 'KANMO  AKLIP  ASHIYA', var=V)
    h_heiwa(B)
    B.line('m', 'KANMO', B.rd(H, 110, 12.0)); B.arc('m', H, 12.0, 110, 50, 'L')
    pen = B.pen('AKLIP', 266); pen.R = 1.0; pen.go(B.rd(H, 86, 12.0)); B.put('m', pen)
    B.line('m', H, 'HEIWA')
    labs(B, {'KANMO': '≥5000', 'AKLIP': '≥7000', H: '', 'HEIWA': '≥5000'}); done(B)


# ------------------------------------------------------------------ RJFZ 築城
def rjfz(D):
    V = -8
    A = 'RJFZ'
    T = 'TQT'
    mit(D, A)

    def h_sanko(B): B.hold('SANKO', 311, 'R', 7.0)     # D14.1→D21.1 TQT
    def h_sarba(B): B.hold('SARBA', 241, 'R', 7.0)     # D26.1→D33.1 TQT
    def h_ussah(B): B.hold('USSAH', 266, 'L', 7.0)     # D16.1→D23.1 TQT

    def ma25(B, m):     # 左旋回で TQT R131 に乗り SANKO
        pen = B.pen(m, 266); pen.straight(0.5); pen.R = 1.0; hdg_icpt(B, pen, 160, 'L', T, 131, 10)
        pen.go(B.p('SANKO')); B.put('x', pen); h_sanko(B)

    B = Proc(D, A, 'APP', 'TACAN RWY07', var=V)
    m = B.rd(T, 247, 1.5)
    h_sanko(B); B.line('m', 'SANKO', B.rd(T, 131, 13.0)); B.arc('m', T, 13.0, 131, 247, 'R'); B.line('m', 'IPDIM', 'ENLUG', m)
    pen = B.pen(m, 67); pen.go(B.p(T)); pen.R = 1.0; hdg_icpt(B, pen, 160, 'R', T, 131, 10); pen.go(B.p('SANKO')); B.put('x', pen)
    labs(B, {'SANKO': 'IAF/MAHF 6000', 'IPDIM': 'IF 2600', 'ENLUG': 'FAF 2200', 'MAPt': ('D1.5', m)}); done(B)

    B = Proc(D, A, 'APP', 'TACAN X RWY25', var=V)
    m = B.rd(T, 86, 1.4)
    h_sarba(B); h_sanko(B); B.line('m', 'SARBA', B.rd(T, 61, 20.0)); B.arc('m', T, 20.0, 61, 86, 'R')
    B.line('m', B.rd(T, 86, 20.0), B.rd(T, 86, 6.0), m); ma25(B, m)
    labs(B, {'SARBA': 'IAF 6000', 'D10.0': ('2000', B.rd(T, 86, 10.0)), 'FAF': ('FAF D6.0', B.rd(T, 86, 6.0)), 'MAPt': ('D1.4', m), 'SANKO': 'MAHF'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN Y RWY25', var=V)
    m = B.rd(T, 86, 1.4)
    h_ussah(B); h_sanko(B); B.line('m', 'USSAH', B.rd(T, 86, 6.0), m); ma25(B, m)
    labs(B, {'USSAH': 'IAF 4000-8000', 'D10.0': ('2000', B.rd(T, 86, 10.0)), 'FAF': ('FAF D6.0', B.rd(T, 86, 6.0)), 'MAPt': ('D1.4', m), 'SANKO': 'MAHF'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN Z RWY25', var=V)
    m = B.rd(T, 86, 1.4)
    h_sanko(B); B.line('m', 'SANKO', B.rd(T, 131, 12.0)); B.arc('m', T, 12.0, 131, 86, 'L'); B.line('m', B.rd(T, 86, 12.0), B.rd(T, 86, 6.0), m); ma25(B, m)
    labs(B, {'SANKO': 'IAF/MAHF 6000', 'D10.0': ('2000', B.rd(T, 86, 10.0)), 'FAF': ('FAF D6.0', B.rd(T, 86, 6.0)), 'MAPt': ('D1.4', m)}); done(B)

    # SID（4 本のチャートが同じ名前「SID」で載っているため、1 つにまとめる）
    B = Proc(D, A, 'SID', '', var=V)
    for r, t in (('07', 'R'), ('25', 'L')):
        pen = B.dep(r, 0.5 if r == '07' else 1.0, R=0.9); pen.direct(B.rd(T, 150, 4.0), t); pen.h = B.t(150); go_dme(B, pen, T, 15.0); B.put('m', pen)
        pen = B.dep(r, 0.5 if r == '07' else 1.0, R=0.9); pen.direct(B.rd(T, 92, 4.0), t); pen.h = B.t(92); pen.go(B.p('HIMEH')); B.put('m', pen)
    d15 = B.rd(T, 150, 15.0)
    # MISHIMA：15DME 反時計回り ARC で R092 → MIT R180 で MINNE → MIT
    B.arc('m', T, 15.0, 150, 92, 'L'); B.line('m', B.rd(T, 92, 15.0), 'MINNE', 'MIT')
    # KUGA：D15.0 で左旋回 IWT R240 に乗り HIMEH → IWT
    pen = B.pen(d15, 150); pen.R = 1.5; inb_icpt(B, pen, 40, 'L', 'IWT', 240, 30); pen.go(B.p('HIMEH')); pen.go(B.p('IWT')); B.put('m', pen)
    # REVERSAL（R092 / R150 の 20NM 以内で折り返して TQT）
    for r in (92, 150):
        pen = B.pen(B.rd(T, r, 12.0), r); pen.R = 1.5; inb_icpt(B, pen, r + 180 + 40, 'R', T, r, 10); pen.go(B.p(T)); B.put('t', pen)
    # トランジション
    B.line('t', 'HIMEH', 'TFE'); B.line('t', T, 'KANMO'); B.line('t', T, 'MINNE'); B.line('t', T, 'OGORI')
    labs(B, {T: '', 'D15.0': ('MRA 5000', d15), 'HIMEH': 'HIMESHIMA', 'MINNE': 'FL150', 'MIT': 'MISHIMA', 'IWT': 'KUGA',
             'TFE': 'MUSASHI', 'KANMO': 'KANMO', 'OGORI': 'OGORI'}); done(B)

    B = Proc(D, A, 'STAR', '', var=V)
    h_sanko(B)
    pen = B.pen('HIMEH', 240); pen.h = brg(B.p('IWT'), B.p('HIMEH')); go_dme(B, pen, T, 24.0); B.put('m', pen)
    r0 = rad(B, T, pen.p); B.arc('m', T, 24.0, r0, 131, 'R'); B.line('m', B.rd(T, 131, 24.0), 'SANKO')
    labs(B, {'HIMEH': '', 'SANKO': '≥6000'}); done(B)


# ------------------------------------------------------------------ RJFU 長崎
def rjfu(D):
    V = -8
    A = 'RJFU'
    O = 'OLE'
    reg(D, A, {'NOBAK': ('325028.74N', '1300737.67E'), 'MEKOK': ('324420.62N', '1295932.64E'), 'FUBKI': ('324707.85N', '1300312.75E'),
               'TEKIK': ('325007.81N', '1300001.15E'), 'FU250': ('325228.70N', '1295731.02E'), 'RW32': ('325424.91N', '1295527.04E'),
               'FU251': ('325820.62N', '1295115.19E')})

    def h_o(B): B.hold(O, 157, 'R', 3.0)               # OLE の北西、インバウンド 157 右旋回

    def ma_ils(B, m):   # HDG325 で 2500FT → 左旋回 OLE
        pen = B.pen(m, 325); pen.straight(4.0); pen.R = 1.5; pen.direct(B.p(O), 'L'); B.put('x', pen); h_o(B)

    t32 = Proc(D, A, 'APP', '', var=V).thr('32')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY 32', var=V)
    m = mapt(B, '32', 0.5)
    h_o(B); pen = tear1(B, O, 160, 10.0, 325); pen.go(B.p('CHARA')); pen.go(t32); B.put('m', pen); ma_ils(B, m)
    labs(B, {O: 'IAF 4000', 'D2600': ('2600', B.rd(O, 160, 10.0)), 'CHARA': 'FAF 2541', 'MAPt': ('D0.6 IOL', m)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY 32', var=V)
    h_o(B); B.line('m', 'FUBKI', 'CHARA', t32); ma_ils(B, m)
    labs(B, {'FUBKI': 'IF 2600', 'CHARA': 'FAF 2541', 'MAPt': ('D0.6 IOL', m), O: 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY 32', var=V)
    h_o(B); B.hold('MEKOK', 91, 'L', 3.0)
    B.line('m', 'NOBAK', 'FUBKI'); B.line('m', 'MEKOK', 'FUBKI', 'TEKIK', 'FU250', 'RW32')
    pen = B.pen('RW32', 326); pen.go(B.p('FU251')); pen.R = 1.3; pen.direct(B.p(O), 'L'); B.put('x', pen)
    labs(B, {'NOBAK': 'IAF 2600', 'MEKOK': 'IAF 4000', 'FUBKI': 'IF 2600', 'TEKIK': 'FAF 1900', 'FU250': '', 'RW32': 'MAPt', 'FU251': 'MATF', O: 'MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY 14', var=V)
    m = B.rd(O, 333, 2.3)
    B.hold(O, 341, 'L', 3.5)                          # OLE の南、インバウンド 341 左旋回
    pen = tear1(B, O, 317, 10.0, 153); pen.go(B.p('HARIO')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 153); pen.go(B.p(O)); go_dme(B, pen, O, 6.0); pen.R = 1.3; pen.direct(B.p(O), 'L'); B.put('x', pen)
    labs(B, {O: 'IAF/MAHF 4000', 'D2100': ('2100', B.rd(O, 317, 10.0)), 'HARIO': 'FAF 1896', 'MAPt': ('D2.3', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY 32', var=V)
    m = B.rd(O, 132, 1.0)
    h_o(B); pen = tear1(B, O, 148, 10.0, 312); pen.go(B.p('INASA')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 312); pen.go(B.p(O)); go_dme(B, pen, O, 6.0); pen.R = 1.3; pen.direct(B.p(O), 'R'); B.put('x', pen)
    labs(B, {O: 'IAF/MAHF 4000', 'D2600': ('2600', B.rd(O, 148, 10.0)), 'INASA': 'FAF 2106', 'MAPt': ('D1.0', m)}); done(B)

    def d14(B):     # 14：滑走路方位 → OLE R144
        pen = B.dep('14', 0.3, R=0.8); icpt(B, pen, O, 144, 5); return pen

    B = Proc(D, A, 'SID', 'NAGASAKI REVERSAL', var=V)
    pen = d14(B); go_dme(B, pen, O, 6.0); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('m', pen)
    pen = B.dep('32', 0.3, R=0.8); icpt(B, pen, O, 331, 5); go_dme(B, pen, O, 6.3); pen.R = 1.5; pen.direct(B.p(O), 'L'); B.put('m', pen)
    labs(B, {O: '≥5000', 'D6.0': ('', B.rd(O, 144, 6.0)), 'D6.3': ('', B.rd(O, 331, 6.3))}); done(B)

    B = Proc(D, A, 'SID', 'NORTH', var=V)
    pen = d14(B); go_dme(B, pen, O, 6.0); pen.R = 1.2; pen.turn_to_hdg(B.t(324), 'R')
    cross(B, pen, O, 258); pen.R = 1.2; hdg_icpt(B, pen, 16, 'R', O, 331, 15); pen.go(B.p('PEARL')); B.put('m', pen)
    pen = B.dep('32', 0.3, R=0.8); icpt(B, pen, O, 331, 5); pen.go(B.p('PEARL')); B.put('m', pen)
    B.line('t', 'PEARL', 'DGC'); B.line('t', 'PEARL', 'IKE')
    labs(B, {'PEARL': '≥6000', 'DGC': 'FUKUOKA', 'IKE': 'IKI'}); done(B)

    B = Proc(D, A, 'SID', 'WEST', var=V)
    pen = d14(B); go_dme(B, pen, O, 5.0); pen.R = 1.2; hdg_icpt(B, pen, 292, 'R', O, 247, 15); pen.go(B.p('SUMOU')); B.put('m', pen)
    pen = B.dep('32', 3.5, R=1.2); hdg_icpt(B, pen, 202, 'L', O, 247, 15); pen.go(B.p('SUMOU')); B.put('m', pen)
    pen = B.pen('SUMOU', 247); pen.R = 1.8; inb_icpt(B, pen, 20, 'R', O, 279, 20); pen.go(B.p(O)); B.put('t', pen)
    pen = B.pen('SUMOU', 247); pen.R = 1.2; hdg_icpt(B, pen, 308, 'R', O, 263, 20); pen.go(B.p('CARCO')); B.put('t', pen)
    labs(B, {'SUMOU': '≥4000', 'D13.0': ('≥9000', B.rd(O, 279, 13.0)), O: 'OMURA', 'CARCO': 'CARCO'}); done(B)


# ------------------------------------------------------------------ RJFT 熊本
def rjft(D):
    V = -8
    A = 'RJFT'
    K = 'KUE'
    reg(D, A, {'POPEV': ('324715.64N', '1304353.42E'), 'FT760': ('324937.97N', '1304947.51E'), 'FT761': ('325056.53N', '1305303.40E'),
               'FT762': ('325505.19N', '1303851.61E'), 'ADRAG': ('325006.63N', '1303550.52E'), 'FT752': ('324540.47N', '1303525.74E')})

    def h_mismi(B, leg=5.5): B.hold('MISMI', 71, 'R', leg)   # D10.5→D16.0 KUE
    def h_takas(B): B.hold('TAKAS', 117, 'L', 5.0)           # D9.0→D14.0 KUE

    def ma_arc(B, pen):  # 左 HDG252 で R297 → 12.0DME → 左 14.0DME 反時計回り ARC → R251 → MISMI
        pen.R = 1.0; hdg_icpt(B, pen, 252, 'L', K, 297, 15); go_dme(B, pen, K, 12.0); B.put('x', pen)
        B.line('x', B.rd(K, 297, 12.0), B.rd(K, 291, 14.0)); B.arc('x', K, 14.0, 291, 251, 'L'); B.line('x', B.rd(K, 251, 14.0), 'MISMI'); h_mismi(B)

    t07 = Proc(D, A, 'APP', '', var=V).thr('07')
    B = Proc(D, A, 'APP', 'ILS or LOC RWY07 CAT II & III', var=V)
    m = mapt(B, '07', 0.5)
    h_mismi(B); B.line('m', 'MISMI', 'HINOK', t07)
    pen = B.pen(m, 72); pen.straight(1.2); ma_arc(B, pen)
    labs(B, {'MISMI': 'IF/MAHF 3400', 'HINOK': 'FAF 3331', 'MAPt': ('D0.6 IKU', m)}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY07', var=V)
    h_mismi(B, 3.0); B.line('m', 'MISMI', 'POPEV', 'FT760')
    pen = B.pen('FT760', 72); pen.go(B.p('FT761')); pen.R = 1.5; pen.direct(B.p('FT762'), 'L'); B.put('x', pen)
    B.line('x', 'FT762', 'ADRAG', 'FT752', 'MISMI')
    labs(B, {'MISMI': 'IF/MAHF 3400', 'POPEV': 'FAF 2600', 'FT760': 'MAPt', 'FT761': 'MATF', 'FT762': '', 'ADRAG': '', 'FT752': ''}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=-7)
    m = B.rd(K, 297, 1.0)
    h_takas(B); h_mismi(B); B.line('m', 'TAKAS', 'MASAT', m)
    pen = B.pen(m, 117); pen.R = 1.0; hdg_icpt(B, pen, 296, 'R', K, 251, 15); pen.go(B.p('MISMI')); B.put('x', pen)
    labs(B, {'TAKAS': 'IF 3400', 'MASAT': 'FAF', 'MAPt': ('D1.0', m), 'MISMI': 'MAHF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY07', var=-7)
    m = B.rd(K, 247, 0.7)
    B.hold(K, 21, 'R', 3.5); h_mismi(B)                # KUE の南南西、インバウンド 021 右旋回
    pen = tear1(B, K, 230, 10.0, 67); pen.go(B.p('KENGU')); pen.go(m); B.put('m', pen); B.line('m', 'MISMI', 'KENGU')
    pen = B.pen(m, 67); pen.go(B.rd(K, 67, 1.0)); ma_arc(B, pen)
    labs(B, {K: 'IAF 5500', 'MISMI': 'IAF/MAHF 3400', 'D2700': ('2700', B.rd(K, 230, 10.0)), 'KENGU': 'FAF 2421', 'MAPt': ('D0.7', m)}); done(B)

    # ---- SID（25：R251 で 3.0DME → 左旋回 ／ 07：左旋回で KUE へ）
    def deps(B, radial):
        pen = B.dep('25', 0.2, R=0.9); icpt(B, pen, K, 251, 3); go_dme(B, pen, K, 3.0)
        pen.R = 1.0; pen.direct(B.rd(K, radial, 6.0), 'L'); pen.h = B.t(radial); B.put('m', pen)
        pen = B.dep('07', 0.5, R=0.8); pen.direct(B.p(K), 'L'); B.put('m', pen)
        return B.rd(K, radial, 6.0)

    B = Proc(D, A, 'SID', 'IRUKA', var=V)
    p = deps(B, 228); B.line('m', K, p, 'IRUKA')
    labs(B, {'D3.0': ('', B.rd(K, 251, 3.0)), 'IRUKA': '≥4000'}); done(B)

    B = Proc(D, A, 'SID', 'KUMAMOTO  RINDO  HINAG', var=V)
    p = deps(B, 206); B.line('m', K, p, 'RINDO')
    pen = B.pen('RINDO', 206); pen.R = 1.3; inb_icpt(B, pen, 120, 'L', K, 186, 10); pen.go(B.p(K)); B.put('m', pen)
    p = deps(B, 219); B.line('m', K, p, 'HINAG')
    # トランジション（RINDO から左旋回）
    B.line('t', 'RINDO', B.rd(K, 200, 25.0)); r = arc_to_line(B, 't', K, 25.0, 200, 'L', 'MZE', 339); B.line('t', B.rd(K, r, 25.0), 'MZE')
    # TFE R211 の線は 25DME の円の外を通るため、チャートの図の位置（R143 付近）で ARC を離れて TFE へ（目安）
    r = 143
    B.arc('t', K, 25.0, 200, r, 'L'); B.line('t', B.rd(K, r, 25.0), 'TFE')
    r0 = rad(B, 'HKC', 'RINDO'); B.line('t', 'RINDO', B.rd('HKC', r0 + 3, 45.0)); B.arc('t', 'HKC', 45.0, r0 + 3, 39, 'R'); B.line('t', B.rd('HKC', 39, 45.0), 'HKC')
    labs(B, {'RINDO': '≥7000', 'D8.0': ('≥FL140', B.rd(K, 186, 8.0)), 'HINAG': '≥8000', 'MZE': 'MIYAZAKI', 'HKC': 'KAGOSHIMA', 'TFE': 'MUSASHI'}); done(B)

    # ---- STAR
    B = Proc(D, A, 'STAR', 'MISMI EAST  TAKAS EAST', var=V)
    h_mismi(B); h_takas(B)
    B.line('m', K, B.rd(K, 297, 12.0), B.rd(K, 291, 14.0)); B.arc('m', K, 14.0, 291, 251, 'L'); B.line('m', B.rd(K, 251, 14.0), 'MISMI')
    B.line('m', K, B.rd(K, 251, 12.0), B.rd(K, 257, 14.0)); B.arc('m', K, 14.0, 257, 297, 'R'); B.line('m', B.rd(K, 297, 14.0), 'TAKAS')
    labs(B, {K: '≥6000', 'MISMI': '≥3400', 'TAKAS': '≥3400'}); done(B)

    B = Proc(D, A, 'STAR', 'MISMI SOUTH  TAKAS SOUTH', var=V)
    h_mismi(B); h_takas(B)
    X = xr(B, 'HKC', 3, K, 251)
    pen = B.pen('HINAG', 3); pen.R = 1.0; via(B, pen, X, 'R', 'MISMI'); B.put('m', pen)
    d71 = B.rd('HKC', 3, 71.0)
    pen = B.pen('HINAG', 3); pen.go(d71); pen.R = 1.5; inb_icpt(B, pen, 100, 'R', K, 297, 15); pen.go(B.p('TAKAS')); B.put('m', pen)
    labs(B, {'HINAG': '', 'D71.0': ('≥7000', d71), 'MISMI': '≥3400', 'TAKAS': '≥3400'}); done(B)


# ------------------------------------------------------------------ RJFM 宮崎
def rjfm(D):
    V = -8
    A = 'RJFM'
    M = 'MZE'

    def h_m(B): B.hold(M, 109, 'L', 3.5)                # MZE の西、インバウンド 109 左旋回
    def h_oyodo(B): B.hold('OYODO', 272, 'L', 6.0)      # D12.0→D18.0 IMZ

    def ma(B, m, hdg):  # HDG で 500FT → 右旋回で R138 → 4500FT → 右旋回 MZE
        pen = B.pen(m, hdg); pen.straight(1.2); pen.R = 1.0; hdg_icpt(B, pen, 160, 'R', M, 138, 10)
        go_dme(B, pen, M, 11.0); pen.R = 1.6; pen.direct(B.p(M), 'R'); B.put('x', pen); h_m(B)

    t27 = Proc(D, A, 'APP', '', var=V).thr('27')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY27', var=V)
    m = mapt(B, '27', 0.5)
    h_m(B); pen = tear1(B, M, 109, 10.0, 272); pen.go(B.p('SINWA')); pen.go(t27); B.put('m', pen); ma(B, m, 272)
    labs(B, {M: 'IAF/MAHF 4500', 'D2000': ('2000', B.rd(M, 109, 10.0)), 'SINWA': 'FAF 1963', 'MAPt': ('D0.6 IMZ', m)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY27', var=V)
    h_oyodo(B); B.line('m', 'OYODO', 'SINWA', t27); ma(B, m, 272)
    labs(B, {'OYODO': 'IF 2000', 'SINWA': 'FAF 1963', 'MAPt': ('D0.6 IMZ', m), M: 'MAHF 4500'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY27', var=V)
    m = B.rd(M, 96, 2.0)
    h_m(B); pen = tear1(B, M, 112, 10.0, 276); pen.go(B.p('PEKAN')); pen.go(m); B.put('m', pen); ma(B, m, 276)
    labs(B, {M: 'IAF/MAHF 4500', 'D1200': ('1200', B.rd(M, 112, 10.0)), 'PEKAN': 'FAF 1902', 'MAPt': ('D2.0', m)}); done(B)

    def d27(B, nm):     # 27：R275 で nm DME
        pen = B.dep('27', 0.2, R=0.9); icpt(B, pen, M, 275, 3); go_dme(B, pen, M, nm); return pen

    def d09_138(B):     # 09：右旋回 R138
        pen = B.dep('09', 0.5, R=0.9); pen.direct(B.rd(M, 138, 3.0), 'R'); pen.h = B.t(138); return pen

    B = Proc(D, A, 'SID', 'MIYAZAKI-REVERSAL  JACKY', var=V)
    pen = d27(B, 10.0); pen.R = 1.8; pen.direct(B.p(M), 'R'); B.put('m', pen)
    pen = d09_138(B); go_dme(B, pen, M, 12.0); pen.R = 1.8; pen.direct(B.p(M), 'L'); B.put('m', pen)
    pen = d27(B, 2.0); pen.R = 0.9; pen.direct(B.p(M), 'R'); B.put('t', pen); B.line('t', M, 'JACKY')
    pen = d09_138(B); pen.go(B.p('JACKY')); B.put('t', pen)
    labs(B, {M: 'REVERSAL', 'D10.0': ('', B.rd(M, 275, 10.0)), 'D12.0': ('', B.rd(M, 138, 12.0)), 'JACKY': 'JACKY'}); done(B)

    B = Proc(D, A, 'SID', 'SIIBA  LALAG', var=V)
    pen = d27(B, 6.0); pen.R = 1.3; hdg_icpt(B, pen, 60, 'R', M, 15, 25); pen.go(B.p('SIIBA')); B.put('m', pen)
    pen = B.dep('09', 0.2, R=0.9); icpt(B, pen, M, 91, 3); go_dme(B, pen, M, 8.0); pen.R = 1.3; hdg_icpt(B, pen, 330, 'L', M, 15, 25); pen.go(B.p('SIIBA')); B.put('m', pen)
    pen = d27(B, 10.0); pen.R = 1.3; hdg_icpt(B, pen, 350, 'R', M, 305, 20); pen.go(B.p('TORIK')); pen.go(B.p('LALAG')); B.put('t', pen)
    pen = B.dep('09', 2.0, R=1.0); hdg_icpt(B, pen, 275, 'L', M, 305, 20); pen.go(B.p('TORIK')); B.put('t', pen)
    labs(B, {'SIIBA': 'SIIBA', 'TORIK': '', 'LALAG': 'LALAG'}); done(B)

    B = Proc(D, A, 'STAR', 'OTOHIME', var=V)
    h_oyodo(B); B.line('m', 'RYUGU', 'CHAGA', 'OYODO')
    labs(B, {'RYUGU': '', 'CHAGA': '≥5000', 'OYODO': '≥2000'}); done(B)


# ------------------------------------------------------------------ RJFK 鹿児島
def rjfk(D):
    V = -7
    A = 'RJFK'
    K, H = 'KGE', 'HKC'
    reg(D, A, {'ZAIHO': ('313801.81N', '1305001.86E'), 'SIMAZ': ('314038.10N', '1304816.54E'), 'URGAT': ('314343.65N', '1304611.35E'),
               'FK450': ('315006.28N', '1304152.71E')})

    def h_h(B): B.hold(H, 114, 'R', 3.0)               # HKC の西、インバウンド 114 右旋回
    def h_k(B): B.hold(K, 124, 'R', 3.5)               # KGE の北西、インバウンド 124 右旋回

    def ma_hkc(B, m, hdg=337, nm=1.5):   # HDG で 1300FT → 左旋回 HKC
        pen = B.pen(m, hdg); pen.straight(nm); pen.R = 1.5; pen.direct(B.p(H), 'L'); B.put('x', pen); h_h(B)

    t34 = Proc(D, A, 'APP', '', var=V).thr('34')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY34', var=V)
    m = mapt(B, '34', 0.5)
    h_k(B); pen = tear1(B, K, 141, 10.5, 337); pen.go(B.p('MORII')); pen.go(t34); B.put('m', pen); ma_hkc(B, m)
    labs(B, {K: 'IAF 4000', 'D3300': ('3300', B.rd(K, 141, 10.5)), 'MORII': 'FAF 3245', 'MAPt': ('D0.6 IKG', m), H: 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY34', var=V)
    B.line('m', 'ZAIHO', 'SIMAZ', 'RYUMO', t34); ma_hkc(B, m)
    labs(B, {'ZAIHO': 'IAF 3300', 'SIMAZ': 'IF 2800', 'RYUMO': 'FAF 2471', 'MAPt': ('D0.6 IKG', m), H: 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY34', var=V)
    B.line('m', 'ZAIHO', 'SIMAZ', 'URGAT', t34)
    pen = B.pen(t34, 338); pen.go(B.p('FK450')); pen.R = 1.8; pen.direct(B.p(H), 'L'); B.put('x', pen); h_h(B)
    labs(B, {'ZAIHO': 'IAF 3300', 'SIMAZ': 'IF 2800', 'URGAT': 'FAF 2300', 'RW34': ('MAPt', t34), 'FK450': 'MATF', H: 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    h_h(B); h_k(B); B.line('m', H, 'TESAB', K)
    pen = B.pen(K, 58); pen.R = 1.0; pen.direct(B.rd(K, 348, 3.0), 'L'); pen.h = B.t(348); go_dme(B, pen, K, 7.0)
    pen.R = 1.5; pen.direct(B.p(K), 'L'); B.put('x', pen)
    labs(B, {H: 'IF 5000', 'TESAB': 'FAF', K: 'MAPt / MAHF 4000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY34', var=V)
    h_k(B); pen = tear1(B, K, 145, 10.5, 340); pen.go(B.p(K)); B.put('m', pen)
    pen = B.pen(K, 340); pen.R = 0.9; pen.direct(B.rd(K, 354, 3.0), 'R'); pen.h = B.t(354); go_dme(B, pen, K, 7.0)
    pen.R = 1.5; pen.direct(B.p(H), 'L'); B.put('x', pen); h_h(B)
    labs(B, {K: 'IAF 4000 / MAPt', 'D3300': ('3300', B.rd(K, 145, 10.5)), 'D6.5': ('2500', B.rd(K, 160, 6.5)), H: 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'SID', 'OVSID', var=V)
    pen = B.dep('16', 0.2, R=1.0); go_dme(B, pen, K, 2.0); hdg_icpt(B, pen, 303, 'L', K, 348, 15); pen.go(B.p('OVSID')); B.put('m', pen)
    pen = B.dep('34', 2.0, R=1.0); pen.direct(B.rd(K, 348, 5.0), 'R'); pen.go(B.p('OVSID')); B.put('m', pen)
    B.line('t', 'OVSID', 'SASIK')
    pen = B.pen('OVSID', 348); pen.R = 1.5; pen.direct(B.p(K), 'L'); B.put('t', pen)
    pen = B.pen('OVSID', 348); pen.R = 1.5; inb_icpt(B, pen, 240, 'L', H, 3, 20); pen.go(B.p(H)); B.put('t', pen)
    labs(B, {'OVSID': '', 'SASIK': 'SASIK', K: 'KAJIKI ≥7000', H: 'KAGOSHIMA'}); done(B)


# ------------------------------------------------------------------ RJFN 新田原
def rjfn(D):
    V = -7
    A = 'RJFN'
    N = 'NHT'
    fill_rw(D, A)
    reg(D, A, {'PAKMU': ('320400.71N', '1313524.44E')})
    P = D['PCD'].setdefault(A, {})
    P['HYUGA'] = Proc(D, A, 'APP', '', var=V).rd(N, 91, 30.0)

    def h_zaron(B): B.hold('ZARON', 246, 'L', 7.0)       # D21→D28 NHT
    def h_ubsol(B): B.hold('UBSOL', 266, 'L', 6.0)       # D30→D36 NHT
    def h_hyuga(B): B.hold('HYUGA', 271, 'L', 8.0)       # D30→D38 NHT

    def ma_ils(B, m):   # 700FT → 右旋回 R066 で ZARON
        pen = B.pen(m, 289); pen.straight(0.6); pen.R = 1.0; pen.direct(B.rd(N, 66, 3.0), 'R'); pen.h = B.t(66)
        pen.go(B.p('ZARON')); B.put('x', pen); h_zaron(B)

    def ma_tac(B, m):   # HDG284 で 700FT → 右 HDG111 で R066 → ZARON
        pen = B.pen(m, 284); pen.straight(0.8); pen.R = 1.0; hdg_icpt(B, pen, 111, 'R', N, 66, 10)
        pen.go(B.p('ZARON')); B.put('x', pen); h_zaron(B)

    m = Proc(D, A, 'APP', '', var=V).rd(N, 109, 1.3)
    faf = Proc(D, A, 'APP', '', var=V).rd(N, 109, 5.9)

    B = Proc(D, A, 'APP', 'ILS X or LOC X RWY28', var=V)
    h_zaron(B); B.line('m', B.rd(N, 109, 12.0), faf, m); ma_ils(B, m)
    labs(B, {'FAF': ('FAF D5.9 2000', faf), 'MAPt': ('D1.3', m), 'ZARON': 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY28', var=V)
    h_hyuga(B); h_zaron(B)
    pen = B.pen('HYUGA', 271); pen.go(B.rd(N, 94, 23.0)); pen.R = 1.2; inb_icpt(B, pen, 260, 'L', N, 109, 15); pen.go(faf); pen.go(m); B.put('m', pen)
    ma_ils(B, m)
    labs(B, {'HYUGA': 'IAF FL150-10000', 'D23.0': ('10000', B.rd(N, 94, 23.0)), 'D15.0': ('7000', B.rd(N, 109, 15.0)),
             'FAF': ('FAF D5.9 2000', faf), 'MAPt': ('D1.3', m), 'ZARON': 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY28', var=V)
    h_zaron(B); B.arc('m', N, 21.0, 66, 109, 'R'); B.line('m', B.rd(N, 109, 21.0), faf, m); ma_ils(B, m)
    labs(B, {'ZARON': 'IAF/MAHF 5000-6000', 'D8.0': ('', B.rd(N, 109, 8.0)), 'FAF': ('FAF D5.9 2000', faf), 'MAPt': ('D1.3', m)}); done(B)

    mt = Proc(D, A, 'APP', '', var=V).rd(N, 104, 1.5)
    B = Proc(D, A, 'APP', 'TACAN Y RWY28', var=V)
    h_ubsol(B); B.line('m', 'UBSOL', B.rd(N, 86, 21.0)); B.arc('m', N, 21.0, 86, 104, 'R'); B.line('m', B.rd(N, 104, 21.0), 'AKBOX', 'PAKMU', mt); ma_tac(B, mt)
    labs(B, {'UBSOL': 'IAF 10000', 'AKBOX': 'IF 3000', 'PAKMU': 'FAF 2325', 'MAPt': ('D1.5', mt), 'ZARON': 'MAHF 5000'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN Z RWY28', var=V)
    h_zaron(B); B.arc('m', N, 21.0, 66, 104, 'R'); B.line('m', B.rd(N, 104, 21.0), 'AKBOX', 'PAKMU', mt); ma_tac(B, mt)
    labs(B, {'ZARON': 'IAF/MAHF 5000', 'AKBOX': 'IF 3000', 'PAKMU': 'FAF 2325', 'MAPt': ('D1.5', mt)}); done(B)

    B = Proc(D, A, 'SID', 'NIPPO', var=V)
    pen = B.dep('10', 0.5, R=0.9); hdg_icpt(B, pen, 351, 'L', N, 36, 15); pen.go(B.p('NIPPO')); B.put('m', pen)
    pen = B.dep('28', 0.5, R=1.0); pen.direct(B.rd(N, 36, 4.0), 'L'); pen.go(B.p('NIPPO')); B.put('m', pen)
    labs(B, {'NIPPO': 'NIPPO'}); done(B)

    B = Proc(D, A, 'SID', 'SAITO', var=V)
    pen = B.dep('28', 0.5, R=1.0); hdg_icpt(B, pen, 81, 'R', N, 36, 15); pen.go(B.p('NIPPO')); B.put('m', pen)
    labs(B, {'NIPPO': 'NIPPO'}); done(B)

    B = Proc(D, A, 'SID', 'TENSO', var=V)
    for r in ('10', '28'):
        pen = B.dep(r, 0.5, R=1.0); pen.direct(B.rd(N, 66, 5.0), 'L'); pen.h = B.t(66); go_dme(B, pen, N, 35.0); B.put('m', pen)
    B.arc('m', N, 35.0, 66, 86, 'R'); B.line('m', B.rd(N, 86, 35.0), 'TENSO')
    labs(B, {'R076': ('≥13000', B.rd(N, 76, 35.0)), 'TENSO': 'TENSO'}); done(B)

    B = Proc(D, A, 'SID', 'TRANSITION', var=V)
    B.line('t', 'NIPPO', 'SUC'); B.line('t', 'NIPPO', 'TFE')
    pen = B.pen('NIPPO', 36); pen.R = 1.5; pen.direct(B.p(N), 'R'); B.put('t', pen)
    labs(B, {'NIPPO': '', 'SUC': 'ASHIZURI', 'TFE': 'MUSASHI', N: 'NOBEOKA'}); done(B)

    B = Proc(D, A, 'STAR', 'TENSO', var=V)
    h_ubsol(B); B.line('m', 'TENSO', 'UBSOL')
    labs(B, {'TENSO': '', 'UBSOL': '≥10000'}); done(B)


# ------------------------------------------------------------------ RJFY 鹿屋
def rjfy(D):
    V = -6
    A = 'RJFY'
    J = 'JAT'

    def h_tilan(B): B.hold('TILAN', 92, 'R', 3.0)       # D18→D21 JAT
    def h_airah(B): B.hold('AIRAH', 305, 'L', 3.0)      # D16→D19 JAT
    def h_dagri(B): B.hold('DAGRI', 260, 'L', 3.0)      # D15→D18 JAT

    def ma_tilan(B, m, hdg):
        pen = B.pen(m, hdg); pen.go(B.p(J)); pen.h = B.t(272); pen.go(B.p('TILAN')); B.put('x', pen); h_tilan(B)

    t26 = Proc(D, A, 'APP', '', var=V).thr('26L')
    faf = Proc(D, A, 'APP', '', var=V).rd(J, 85, 7.2)

    B = Proc(D, A, 'APP', 'ILS X or LOC X RWY 26L', var=V)
    h_airah(B); B.arc('m', J, 16.0, 125, 85, 'L'); B.line('m', B.rd(J, 85, 16.0), faf, t26); ma_tilan(B, t26, 265)
    labs(B, {'AIRAH': 'IAF 6000', 'D14.0': ('2200', B.rd(J, 85, 14.0)), 'FAF': ('FAF D7.2 2200', faf), 'TILAN': 'MAHF 3200'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY 26L', var=V)
    h_dagri(B); pen = B.pen('DAGRI', 235); pen.R = 1.2; inb_icpt(B, pen, 235, 'R', J, 85, 10); pen.go(faf); pen.go(t26); B.put('m', pen)
    ma_tilan(B, t26, 265)
    labs(B, {'DAGRI': 'IAF 3000', 'FAF': ('FAF D7.2 2200', faf), 'TILAN': 'MAHF 3200'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY 26L', var=V)
    B.line('m', B.rd(J, 85, 12.0), faf, t26); ma_tilan(B, t26, 265)
    labs(B, {'FAF': ('FAF D7.2 2200', faf), 'TILAN': 'MAHF 3200'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN RWY 08R', var=V)
    m = B.rd(J, 272, 1.0)
    h_tilan(B); h_dagri(B); B.line('m', 'TILAN', B.rd(J, 272, 13.0), B.rd(J, 272, 6.0), m)
    pen = B.pen(m, 92); pen.go(B.p(J)); pen.h = B.t(80); pen.go(B.p('DAGRI')); B.put('x', pen)
    labs(B, {'TILAN': 'IAF 3200', 'IF': ('IF D13.0', B.rd(J, 272, 13.0)), 'FAF': ('FAF D6.0 1500', B.rd(J, 272, 6.0)), 'MAPt': ('D1.0', m), 'DAGRI': 'MAHF 3000'}); done(B)

    m = Proc(D, A, 'APP', '', var=V).rd(J, 80, 1.0)
    B = Proc(D, A, 'APP', 'TACAN Y RWY 26L', var=V)
    h_airah(B); h_dagri(B); B.arc('m', J, 16.0, 125, 80, 'L'); B.line('m', B.rd(J, 80, 16.0), 'DAGRI', B.rd(J, 80, 8.0), m); ma_tilan(B, m, 260)
    labs(B, {'AIRAH': 'IAF 6000', 'DAGRI': 'IAF 3000', 'FAF': ('FAF D8.0 1900', B.rd(J, 80, 8.0)), 'MAPt': ('D1.0', m), 'TILAN': 'MAHF 3200'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN Z RWY 26L', var=V)
    h_dagri(B); B.line('m', 'DAGRI', B.rd(J, 80, 8.0), m); ma_tilan(B, m, 260)
    labs(B, {'DAGRI': 'IAF 3000', 'FAF': ('FAF D8.0 1900', B.rd(J, 80, 8.0)), 'MAPt': ('D1.0', m), 'TILAN': 'MAHF 3200'}); done(B)

    def d26_back(B):    # 26L：滑走路方位で 3.5NM → 左旋回で JAT へ
        pen = B.dep('26L', 3.5, R=1.0); pen.direct(B.p(J), 'L'); return pen

    B = Proc(D, A, 'SID', 'EAST REVERSAL', var=V)
    pen = B.dep('08R', 0.3, R=1.0); icpt(B, pen, J, 83, 3); go_dme(B, pen, J, 12.0); pen.R = 1.8; pen.direct(B.p(J), 'R'); B.put('m', pen)
    labs(B, {'D14.0': ('≥4000', B.rd(J, 83, 14.0))}); done(B)

    B = Proc(D, A, 'SID', 'EKORU', var=V)
    pen = B.dep('08R', 0.3, R=1.0); icpt(B, pen, J, 84, 3); pen.go(B.p('EKORU')); B.put('m', pen)
    pen = d26_back(B); pen.h = B.t(84); pen.go(B.p('EKORU')); B.put('m', pen)
    labs(B, {'D3.6': ('≥1000', B.rd(J, 259, 3.6)), 'EKORU': 'EKORU'}); done(B)

    B = Proc(D, A, 'SID', 'MAKRA', var=V)
    pen = B.dep('26L', 1.0, R=1.0); icpt(B, pen, J, 263, 3); pen.go(B.p('MAKRA')); B.put('m', pen)
    labs(B, {'MAKRA': 'MAKRA'}); done(B)

    B = Proc(D, A, 'SID', 'QUEEN', var=V)
    X = xr(B, J, 83, 'HKC', 127)
    pen = B.dep('08R', 0.3, R=1.0); icpt(B, pen, J, 83, 3); pen.R = 1.0; via(B, pen, X, 'R', 'QUEEN'); B.put('m', pen)
    pen = d26_back(B); pen.h = B.t(83); pen.R = 1.0; via(B, pen, X, 'R', 'QUEEN'); B.put('m', pen)
    labs(B, {'QUEEN': 'QUEEN'}); done(B)

    B = Proc(D, A, 'SID', 'WEST REVERSAL', var=V)
    pen = B.dep('26L', 0.3, R=1.0); icpt(B, pen, J, 270, 3); go_dme(B, pen, J, 11.5); pen.R = 1.8; pen.direct(B.p(J), 'L'); B.put('m', pen)
    labs(B, {'D13.0': ('≥4000', B.rd(J, 270, 13.0))}); done(B)

    B = Proc(D, A, 'STAR', 'AIRAH', var=V)
    h_airah(B); B.line('m', J, 'AIRAH')
    labs(B, {J: '', 'AIRAH': '≥6000'}); done(B)


# ------------------------------------------------------------------ RJDA 天草
def rjda(D):
    V = -8
    A = 'RJDA'
    K = 'AKE'
    reg(D, A, {'IRUKA': ('322736.48N', '1302715.00E'), 'DATEK': ('322256.04N', '1301949.13E'), 'GOSKI': ('322448.78N', '1301636.64E'),
               'DZ150': ('322653.19N', '1301303.94E'), 'DZ151': ('322835.54N', '1301008.71E'), 'DZ152': ('322817.10N', '1301040.29E'),
               'DZ153': ('323106.88N', '1300549.18E')})

    def h_iruka(B): B.hold('IRUKA', 282, 'L', 3.0)
    def h_k(B): B.hold(K, 102, 'R', 3.5)                 # AKE の西、インバウンド 102 右旋回

    # AIRAC 2026-12-24：RNP X RWY31（LP のみ）を廃止して RNP Y RWY31（FAF は OBDAX）
    B = Proc(D, A, 'APP', 'RNP Y RWY31', var=V)
    h_iruka(B); B.line('m', 'IRUKA', 'DATEK', 'OBDAX', 'DZ150', 'DZ152')
    pen = B.pen('DZ152', 305); pen.go(B.p('DZ153')); pen.R = 1.5; pen.direct(B.p('IRUKA'), 'R'); B.put('x', pen)
    labs(B, {'IRUKA': 'IAF/MAHF 4000', 'DATEK': 'IF 3100', 'OBDAX': 'FAF 2600', 'DZ150': '', 'DZ152': 'MAPt', 'DZ153': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY31', var=V)
    h_iruka(B); B.line('m', 'IRUKA', 'DATEK', 'GOSKI', 'DZ150', 'DZ151')
    pen = B.pen('DZ151', 305); pen.straight(0.8); pen.R = 1.5; pen.direct(B.p('IRUKA'), 'R'); B.put('x', pen)
    labs(B, {'IRUKA': 'IAF/MAHF 4000', 'DATEK': 'IF 2900', 'GOSKI': 'FAF 2600', 'DZ150': '', 'DZ151': 'MAPt'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY31', var=V)
    m = B.rd(K, 127, 0.9)
    h_k(B); pen = tear1(B, K, 114, 10.0, 307); pen.go(B.p('SUMOT')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 307); pen.R = 0.8; pen.direct(B.rd(K, 102, 2.0), 'R'); pen.h = B.t(102); go_dme(B, pen, K, 7.0)
    pen.R = 1.2; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 4000', 'D3400': ('3400', B.rd(K, 114, 10.0)), 'SUMOT': 'FAF 2826', 'MAPt': ('D0.9', m)}); done(B)

    B = Proc(D, A, 'SID', 'AMAKUSA REVERSAL', var=V)
    pen = B.dep('13', 0.8, R=0.8); hdg_icpt(B, pen, 51, 'L', K, 96, 10); go_dme(B, pen, K, 9.0); pen.R = 1.5; pen.direct(B.p(K), 'R'); B.put('m', pen)
    pen = B.dep('31', 1.0, R=0.9); pen.h = B.t(322); pen.straight(0.8); hdg_icpt(B, pen, 141, 'R', K, 96, 10); go_dme(B, pen, K, 9.0)
    pen.R = 1.5; pen.direct(B.p(K), 'R'); B.put('m', pen)
    labs(B, {K: '', 'D4000': ('≥4000', B.rd(K, 96, 9.0))}); done(B)


# ------------------------------------------------------------------ RJDB 壱岐
def rjdb(D):
    V = -8
    A = 'RJDB'
    K = 'IKE'
    reg(D, A, {'IKE': ('334451.04N', '1294636.67E'), 'ARUTU': ('334045.54N', '1294203.85E'), 'OMGAX': ('333717.86N', '1294123.11E'),
               'MAPNI': ('333643.73N', '1294531.33E'), 'OLGAM': ('334011.29N', '1294612.22E'), 'DB250': ('334339.95N', '1294653.38E'),
               'DB251': ('335142.44N', '1294828.78E'), 'EMREK': ('335040.14N', '1294400.82E'), 'ISMOK': ('335338.14N', '1294435.93E'),
               'ASESU': ('335303.89N', '1294844.91E'), 'OSTUK': ('334936.34N', '1294803.81E'), 'DB050': ('334626.93N', '1294726.36E'),
               'DB051': ('333859.58N', '1294558.08E')})

    B = Proc(D, A, 'APP', 'RNP RWY02', var=V)
    B.hold(K, 231, 'R', 3.0); B.hold('MAPNI', 17, 'R', 3.0)
    B.line('m', K, 'ARUTU', 'OMGAX', 'MAPNI', 'OLGAM', 'DB250')
    pen = B.pen('DB250', 17); pen.go(B.p('DB251')); pen.R = 1.2; pen.direct(B.p(K), 'L'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'ARUTU': '', 'OMGAX': '', 'MAPNI': 'IF 1900', 'OLGAM': 'FAF 1500', 'DB250': 'MAPt', 'DB251': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY20', var=V)
    B.hold(K, 348, 'L', 3.0)
    B.line('m', K, 'EMREK', 'ISMOK', 'ASESU', 'OSTUK', 'DB050')
    pen = B.pen('DB050', 197); pen.go(B.p('DB051')); pen.R = 1.2; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'EMREK': '', 'ISMOK': '', 'ASESU': 'IF 1700', 'OSTUK': 'FAF 1500', 'DB050': 'MAPt', 'DB051': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY02', var=V)
    m = B.rd(K, 177, 1.2)
    B.hold(K, 165, 'L', 3.0)                            # IKE の北、インバウンド 165 左旋回
    pen = tear1(B, K, 165, 8.0, 357); pen.go(B.p('SAORY')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 357); pen.go(B.p(K)); pen.straight(2.0); pen.R = 0.9; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'D1600': ('1600', B.rd(K, 165, 8.0)), 'SAORY': 'FAF 1589', 'MAPt': ('D1.2', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY20', var=V)
    m = B.rd(K, 36, 0.6)
    B.hold(K, 17, 'R', 3.0)                             # IKE の南、インバウンド 017 右旋回
    pen = tear1(B, K, 17, 7.0, 216); pen.go(B.p('YUTAN')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 216); pen.go(B.p(K)); pen.h = B.t(216); pen.straight(3.0); pen.R = 0.9; pen.direct(B.p(K), 'L'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'D1400': ('1400', B.rd(K, 17, 7.0)), 'YUTAN': 'FAF 1057', 'MAPt': ('D0.6', m)}); done(B)

    B = Proc(D, A, 'SID', 'FUKUOKA  IKI REVERSAL', var=V)
    pen = B.dep('02', 0.6, R=0.9); hdg_icpt(B, pen, 151, 'R', K, 106, 10); pen.go(B.p('DGC')); B.put('m', pen)
    pen = B.dep('20', 0.3, R=0.9); hdg_icpt(B, pen, 61, 'L', K, 106, 10); pen.go(B.p('DGC')); B.put('m', pen)
    pen = B.dep('02', 3.0, R=1.0); pen.direct(B.p(K), 'R'); B.put('t', pen)
    pen = B.dep('20', 3.0, R=1.0); pen.direct(B.p(K), 'R'); B.put('t', pen)
    labs(B, {'DGC': 'FUKUOKA', K: 'REVERSAL ≥4000'}); done(B)


# ------------------------------------------------------------------ RJDT 対馬
def rjdt(D):
    V = -8
    A = 'RJDT'
    K = 'VCE'

    def h_k(B): B.hold(K, 160, 'R', 3.5)                # VCE の北西、インバウンド 160 右旋回

    def ma(B, m, crs, turn):    # VCE R331 で 3000FT → 左旋回 VCE
        pen = B.pen(m, crs); pen.go(B.p(K)); pen.h = B.t(331); pen.straight(4.0); pen.R = 1.0; pen.direct(B.p(K), turn); B.put('x', pen); h_k(B)

    t32 = Proc(D, A, 'APP', '', var=V).thr('32')
    m = Proc(D, A, 'APP', '', var=V).rd(K, 140, 0.7)

    B = Proc(D, A, 'APP', 'LOC Y RWY32', var=V)
    h_k(B); pen = tear1(B, K, 160, 9.5, 323); pen.go(B.p('HAZEL')); pen.go(m); B.put('m', pen); ma(B, m, 323, 'L')
    labs(B, {K: 'IAF/MAHF 3000', 'D1800': ('1800', B.rd(K, 160, 9.5)), 'HAZEL': 'FAF 1348', 'MAPt': ('D1.8 IVC', m)}); done(B)

    B = Proc(D, A, 'APP', 'LOC Z RWY32', var=V)
    h_k(B); B.hold('AGATA', 324, 'R', 6.0); B.line('m', 'AGATA', 'HAZEL', m); ma(B, m, 323, 'L')
    labs(B, {'AGATA': 'IF 3000', 'HAZEL': 'FAF 1348', 'MAPt': ('D1.8 IVC', m), K: 'MAHF 3000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY14', var=V)
    m14 = B.rd(K, 324, 0.9)
    B.hold(K, 324, 'L', 3.5)                             # VCE の南東、インバウンド 324 左旋回
    pen = tear1(B, K, 346, 8.0, 144); pen.go(B.p('KOUJI')); pen.go(m14); B.put('m', pen)
    pen = B.pen(m14, 144); pen.go(B.p(K)); pen.straight(4.0); pen.R = 1.0; pen.direct(B.p(K), 'L'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'D1800': ('1800', B.rd(K, 346, 8.0)), 'KOUJI': 'FAF 1653', 'MAPt': ('D0.9', m14)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY32', var=V)
    h_k(B); pen = tear1(B, K, 172, 8.0, 329); pen.go(B.p('MOROM')); pen.go(B.p(K)); B.put('m', pen)
    pen = B.pen(K, 329); pen.straight(4.0); pen.R = 1.0; pen.direct(B.p(K), 'L'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000 / MAPt', 'D2000': ('2000', B.rd(K, 172, 8.0)), 'MOROM': 'FAF 1727'}); done(B)

    B = Proc(D, A, 'SID', 'IKISHIMA', var=V)
    pen = B.dep('14', 0.3, R=1.0); icpt(B, pen, K, 154, 3); pen.go(B.p('IKE')); B.put('m', pen)
    pen = B.dep('32', 0.6, R=1.0); hdg_icpt(B, pen, 199, 'R', K, 154, 10); pen.go(B.p('IKE')); B.put('m', pen)
    labs(B, {'D20.0': ('≥4000', B.rd(K, 154, 20.0)), 'IKE': 'IKI'}); done(B)


# ------------------------------------------------------------------ RJFE 福江
def rjfe(D):
    V = -8
    A = 'RJFE'
    F = 'FUE'
    T = Proc(D, A, 'APP', '', var=V)
    t03, t21 = T.thr('03'), T.thr('21')

    def h03(B): B.hold(F, 229, 'L', 3.5)                # FUE の北東、インバウンド 229 左旋回（03 側）
    def h21(B): B.hold(F, 54, 'R', 3.5)                 # FUE の南西、インバウンド 054 右旋回（21 側）

    def ma03(B, m, hdg=33, turn='R'):
        pen = B.pen(m, hdg); pen.straight(4.5); pen.R = 1.3; pen.direct(B.p(F), turn); B.put('x', pen); h03(B)

    def ma21(B, m, hdg=216):
        pen = B.pen(m, hdg); pen.straight(4.0); pen.R = 1.3; pen.direct(B.p(F), 'L'); B.put('x', pen); h21(B)

    B = Proc(D, A, 'APP', 'LOC RWY03', var=V)
    m = mapt(B, '03', 0.7)
    h03(B); pen = tear1(B, F, 229, 9.5, 33); pen.go(B.p('TOMIE')); pen.go(m); B.put('m', pen); ma03(B, m)
    labs(B, {F: 'IAF/MAHF 3000', 'D2500': ('2500', B.rd(F, 229, 9.5)), 'TOMIE': 'FAF 2089', 'MAPt': ('D1.9 IFU', m)}); done(B)

    m21 = mapt(T, '21', 0.8)
    B = Proc(D, A, 'APP', 'LOC Y RWY21', var=V)
    h21(B); pen = tear1(B, F, 54, 10.5, 216); pen.go(B.p('KONGO')); pen.go(m21); B.put('m', pen); ma21(B, m21)
    labs(B, {F: 'IAF/MAHF 3000', 'D2100': ('2100', B.rd(F, 54, 10.5)), 'KONGO': 'FAF 2154', 'MAPt': ('D1.3 IFE', m21)}); done(B)

    B = Proc(D, A, 'APP', 'LOC Z RWY21', var=V)
    h21(B); B.hold('CARCO', 263, 'L', 5.5)
    B.arc('m', F, 11.5, rad(B, F, 'CARCO'), 37, 'L'); B.line('m', 'KAYKN', 'KONGO', m21); ma21(B, m21)
    labs(B, {'CARCO': 'IAF 4000', 'KAYKN': 'IF 2200', 'KONGO': 'FAF 2154', 'MAPt': ('D1.3 IFE', m21), F: 'MAHF 3000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY03', var=V)
    m = B.rd(F, 202, 1.7)
    h03(B); pen = tear1(B, F, 220, 10.0, 22); pen.go(B.p('BAHAN')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 22); pen.go(B.p(F)); pen.straight(4.0); pen.R = 1.3; pen.direct(B.p(F), 'R'); B.put('x', pen)
    labs(B, {F: 'IAF/MAHF 3000', 'D2300': ('2300', B.rd(F, 220, 10.0)), 'BAHAN': 'FAF 1865', 'MAPt': ('D1.7', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY21', var=V)
    m = B.rd(F, 44, 1.7)
    h21(B); pen = tear1(B, F, 61, 10.5, 224); pen.go(B.p('HISAK')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 224); pen.go(B.p(F)); pen.straight(4.0); pen.R = 1.3; pen.direct(B.p(F), 'L'); B.put('x', pen)
    labs(B, {F: 'IAF/MAHF 3000', 'D2200': ('2200', B.rd(F, 61, 10.5)), 'HISAK': 'FAF 2282', 'MAPt': ('D1.7', m)}); done(B)

    B = Proc(D, A, 'SID', 'NAGASAKI  IKI  FUKUE REVERSAL', var=V)
    pen = B.dep('03', 1.5, R=1.0); hdg_icpt(B, pen, 128, 'R', F, 83, 15); pen.go(B.p('OLE')); B.put('m', pen)
    pen = B.dep('21', 2.0, R=1.0); hdg_icpt(B, pen, 38, 'L', F, 83, 15); pen.go(B.p('OLE')); B.put('m', pen)
    pen = B.dep('03', 0.8, R=1.0); pen.direct(B.rd(F, 44, 4.0), 'R'); pen.go(B.p('IKE')); B.put('t', pen)
    pen = B.dep('21', 2.0, R=1.0); hdg_icpt(B, pen, 359, 'L', F, 44, 15); pen.go(B.p('IKE')); B.put('t', pen)
    pen = B.dep('03', 3.0, R=1.0); pen.direct(B.p(F), 'R'); B.put('t', pen)
    pen = B.dep('21', 3.0, R=1.0); pen.direct(B.p(F), 'L'); B.put('t', pen)
    labs(B, {'OLE': 'NAGASAKI', 'IKE': 'IKI', F: 'REVERSAL'}); done(B)


# ------------------------------------------------------------------ RJDU 大村（長崎空港の自衛隊側 18/36）
def rjdu(D):
    V = -8
    A = 'RJDU'
    O, J = 'OLE', 'JBT'

    def h_o(B): B.hold(O, 157, 'R', 3.5)                # OLE の北西、インバウンド 157 右旋回
    def h_ivsat(B): B.hold('IVSAT', 111, 'R', 5.4)       # D13.6→D19.0 JBT

    B = Proc(D, A, 'APP', 'LOC C', var=V)
    m = B.rd(O, 140, 0.6)
    h_o(B); pen = tear1(B, O, 160, 10.5, 325); pen.go(B.p('CHARA')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 325); pen.straight(3.5); pen.R = 1.3; pen.direct(B.p(O), 'L'); B.put('x', pen)
    labs(B, {O: 'IAF/MAHF 4000', 'D2600': ('2600', B.rd(O, 160, 10.5)), 'CHARA': 'FAF 2500', 'MAPt': ('D0.6 IOL', m)}); done(B)

    B = Proc(D, A, 'APP', 'TACAN RWY18', var=V)
    m = B.rd(J, 184, 0.4)
    h_ivsat(B); B.hold('RUVKA', 184, 'R', 5.4)
    B.arc('m', J, 13.6, rad(B, J, 'IVSAT'), rad(B, J, 'RUVKA'), 'R'); B.line('m', 'RUVKA', 'BURKO', m)
    pen = B.pen(m, 184); pen.straight(0.6); pen.R = 1.0; hdg_icpt(B, pen, 336, 'R', J, 291, 10); pen.go(B.p('IVSAT')); B.put('x', pen)
    labs(B, {'IVSAT': 'IAF/MAHF 4000', 'RUVKA': 'IF 3700', 'BURKO': 'FAF 1969', 'MAPt': ('D0.4', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR D', var=V)
    m = B.rd(O, 132, 1.0)
    h_o(B); pen = tear1(B, O, 148, 10.0, 312); pen.go(B.p('INASA')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 312); pen.go(B.p(O)); go_dme(B, pen, O, 6.0); pen.R = 1.3; pen.direct(B.p(O), 'R'); B.put('x', pen)
    labs(B, {O: 'IAF/MAHF 4000', 'D2600': ('2600', B.rd(O, 148, 10.0)), 'INASA': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR E', var=V)
    m = B.rd(O, 333, 2.3)
    B.hold(O, 341, 'L', 3.5)
    pen = tear1(B, O, 317, 10.0, 153); pen.go(B.p('HARIO')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 153); pen.go(B.p(O)); go_dme(B, pen, O, 6.0); pen.R = 1.3; pen.direct(B.p(O), 'L'); B.put('x', pen)
    labs(B, {O: 'IAF/MAHF 4000', 'D2100': ('2100', B.rd(O, 317, 10.0)), 'HARIO': 'FAF', 'MAPt': ('D2.3', m)}); done(B)

    B = Proc(D, A, 'SID', 'NORTH', var=V)
    pen = B.dep('18', 0.8, R=1.0); hdg_icpt(B, pen, 16, 'R', O, 331, 15); pen.go(B.p('PEARL')); B.put('m', pen)
    pen = B.dep('36', 0.5, R=1.0); hdg_icpt(B, pen, 286, 'L', O, 331, 15); pen.go(B.p('PEARL')); B.put('m', pen)
    labs(B, {'PEARL': '≥6000'}); done(B)

    B = Proc(D, A, 'SID', 'REVERSAL', var=V)
    pen = B.dep('18', 0.8, R=0.8); pen.direct(B.rd(O, 144, 2.0), 'L'); pen.h = B.t(144); go_dme(B, pen, O, 6.0); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('m', pen)
    pen = B.dep('36', 0.5, R=1.0); hdg_icpt(B, pen, 286, 'L', O, 331, 15); go_dme(B, pen, O, 8.0); pen.R = 1.8; pen.direct(B.p(O), 'L'); B.put('m', pen)
    labs(B, {O: '≥5000', 'D6.0': ('', B.rd(O, 144, 6.0)), 'D8.0': ('', B.rd(O, 331, 8.0))}); done(B)

    def south(B, pen):
        pen.h = B.t(144); go_dme(B, pen, O, 9.0); pen.R = 1.0; hdg_icpt(B, pen, 170, 'R', O, 147, 10); pen.go(B.p('KAZSA')); B.put('m', pen)

    B = Proc(D, A, 'SID', 'SOUTH', var=V)
    pen = B.dep('18', 0.8, R=0.8); pen.direct(B.rd(O, 144, 2.0), 'L'); south(B, pen)
    pen = B.dep('36', 1.5, R=1.0); pen.direct(B.p(O), 'L'); south(B, pen)
    labs(B, {'D5.0': ('≥1500', B.rd(O, 144, 5.0)), 'KAZSA': 'KAZSA'}); done(B)

    B = Proc(D, A, 'SID', 'WEST', var=V)
    pen = B.dep('18', 0.8, R=0.8); pen.direct(B.rd(O, 247, 3.0), 'R'); pen.go(B.p('SUMOU')); B.put('m', pen)
    pen = B.dep('36', 1.5, R=1.0); hdg_icpt(B, pen, 202, 'L', O, 247, 15); pen.go(B.p('SUMOU')); B.put('m', pen)
    labs(B, {'SUMOU': '≥4000'}); done(B)

    B = Proc(D, A, 'SID', 'TRANSITION', var=V)
    B.line('t', 'PEARL', 'DGC'); B.line('t', 'PEARL', 'IKE')
    pen = B.pen('SUMOU', 247); pen.R = 1.2; hdg_icpt(B, pen, 308, 'R', O, 263, 20); pen.go(B.p('FUE')); B.put('t', pen)
    pen = B.pen('SUMOU', 247); pen.R = 1.8; inb_icpt(B, pen, 20, 'R', O, 279, 20); pen.go(B.p(O)); B.put('t', pen)
    B.line('t', 'KAZSA', 'SASIK'); B.line('t', 'KAZSA', 'HKC')
    labs(B, {'PEARL': '', 'DGC': 'FUKUOKA', 'IKE': 'IKI', 'SUMOU': '', 'FUE': 'FUKUE', O: 'OMURA', 'KAZSA': '', 'SASIK': 'SASIK', 'HKC': 'KAGOSHIMA'}); done(B)

    B = Proc(D, A, 'STAR', 'IVSAT', var=V)
    h_ivsat(B); B.line('m', J, 'IVSAT')
    labs(B, {J: '', 'IVSAT': '≥4000'}); done(B)


# ------------------------------------------------------------------ RJDM 目達原（CAT H）
def rjdm(D):
    V = -8
    A = 'RJDM'
    M = 'MBT'
    fill_rw(D, A)

    def h_repog(B): B.hold('REPOG', 321, 'R', 2.5)       # D5.5→D8.0 MBT

    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    m = B.rd(M, 141, 1.0)
    h_repog(B); B.hold('SGE', 322, 'L', 2.0)
    B.line('m', 'SGE', B.rd(M, 217, 7.1), B.rd(M, 217, 5.5)); B.arc('m', M, 5.5, 217, 141, 'L'); B.line('m', 'REPOG', 'TUTMI', m)
    pen = B.pen(m, 321); pen.R = 0.6; pen.direct(B.rd(M, 141, 2.0), 'R'); pen.go(B.p('REPOG')); B.put('x', pen)
    labs(B, {'SGE': 'IAF 5000', 'D7.1': ('3100', B.rd(M, 217, 7.1)), 'REPOG': 'IF/MAHF 1700', 'TUTMI': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'SAGA', var=V)
    pen = B.dep('04', 0.2, R=0.5); pen.direct(B.rd(M, 141, 2.0), 'R'); pen.go(B.p('REPOG')); B.put('m', pen)
    pen = B.dep('22', 0.1, R=0.5); pen.direct(B.rd(M, 141, 2.0), 'L'); pen.go(B.p('REPOG')); B.put('m', pen)
    B.arc('m', M, 5.5, 141, 217, 'R'); B.line('m', B.rd(M, 217, 5.5), 'SGE')
    labs(B, {'REPOG': '', 'D7.1': ('≥3100', B.rd(M, 217, 7.1)), 'SGE': 'SAGA'}); done(B)


# ------------------------------------------------------------------ RJFC 屋久島
def rjfc(D):
    V = -7
    A = 'RJFC'
    Y = 'YKE'
    reg(D, A, {'ONSKE': ('303722.93N', '1303853.06E'), 'TGE': ('303607.76N', '1305929.52E'), 'IDIKO': ('301938.74N', '1305004.26E'),
               'NOLIM': ('301654.10N', '1304701.57E'), 'MALOM': ('301957.57N', '1304321.74E'), 'RW32': ('302251.20N', '1303953.40E'),
               'FC250': ('302456.17N', '1303723.25E')})

    def h_tolot(B): B.hold('TOLOT', 184, 'R', 5.1)       # D9.9→D15.0 YKE
    def h_cedar(B): B.hold('CEDAR', 307, 'L', 5.0)       # D8.0→D13.0 YKE

    B = Proc(D, A, 'APP', 'RNP RWY32', var=V)
    B.hold('ONSKE', 183, 'R', 3.0); B.hold('TGE', 239, 'L', 3.0)
    B.line('m', 'ONSKE', 'IDIKO'); B.line('m', 'TGE', 'IDIKO', 'NOLIM', 'MALOM', 'RW32')
    pen = B.pen('RW32', 321); pen.go(B.p('FC250')); pen.R = 1.3; pen.direct(B.p('ONSKE'), 'R'); B.put('x', pen)
    labs(B, {'ONSKE': 'IAF/MAHF 5000', 'TGE': 'IAF 4000', 'IDIKO': '2000', 'NOLIM': 'IF 1500', 'MALOM': 'FAF 1500', 'RW32': 'MAPt', 'FC250': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(Y, 4, 1.9)
    h_tolot(B); B.line('m', 'TOLOT', 'PUDOG', m)
    pen = B.pen(m, 184); pen.go(B.p(Y)); pen.straight(1.5); pen.R = 1.0; hdg_icpt(B, pen, 319, 'L', Y, 4, 10); pen.go(B.p('TOLOT')); B.put('x', pen)
    labs(B, {'TOLOT': 'IF/MAHF 3000', 'PUDOG': 'FAF', 'MAPt': ('D1.9', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY32', var=V)
    m = B.rd(Y, 127, 2.5)
    h_cedar(B); B.line('m', 'CEDAR', m)
    pen = B.pen(m, 307); pen.R = 0.8; pen.direct(B.rd(Y, 127, 0.5), 'R'); pen.h = B.t(127); pen.go(B.p('CEDAR')); B.put('x', pen)
    labs(B, {'CEDAR': 'IF/MAHF 2200', 'MAPt': ('D2.5', m)}); done(B)

    B = Proc(D, A, 'SID', 'NAKATANE', var=V)
    pen = B.dep('14', 0.5, R=1.0); hdg_icpt(B, pen, 14, 'L', Y, 58, 10); pen.go(B.p('TGE')); B.put('m', pen)
    pen = B.dep('32', 0.5, R=1.0); hdg_icpt(B, pen, 104, 'R', Y, 58, 10); pen.go(B.p('TGE')); B.put('m', pen)
    labs(B, {'TGE': 'NAKATANE ≥6000'}); done(B)

    B = Proc(D, A, 'STAR', 'CEDAR', var=V)
    h_cedar(B); B.line('m', 'TGE', 'CEDAR')
    labs(B, {'TGE': '', 'CEDAR': '≥2200'}); done(B)

    B = Proc(D, A, 'STAR', 'TOLOT', var=V)
    h_tolot(B); B.line('m', 'TGE', 'TOLOT')
    labs(B, {'TGE': '≥4000', 'TOLOT': '≥3000'}); done(B)


# ------------------------------------------------------------------ RJFG 種子島
def rjfg(D):
    V = -7
    A = 'RJFG'
    T = 'TGE'

    B = Proc(D, A, 'APP', 'ILS Z or LOC RWY 31', var=V)
    m = mapt(B, '31', 0.5)
    B.hold(T, 170, 'R', 3.0)                             # TGE の北、インバウンド 170 右旋回
    pen = tear1(B, T, 149, 8.0, 310); pen.go(B.p('IPNEX')); pen.go(B.thr('31')); B.put('m', pen)
    pen = B.pen(m, 310); pen.straight(4.0); pen.R = 1.3; pen.direct(B.p(T), 'R'); B.put('x', pen)
    labs(B, {T: 'IAF/MAHF 3000', 'D2100': ('2100', B.rd(T, 149, 8.0)), 'IPNEX': 'FAF 2100', 'MAPt': ('D0.6 ITN', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY 13', var=V)
    m = B.rd(T, 316, 0.6)
    B.hold(T, 83, 'R', 3.0)                              # TGE の西、インバウンド 083 右旋回
    pen = tear1(B, T, 293, 8.0, 136); pen.go(B.p('LUGNO')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 136); pen.go(B.p(T)); pen.straight(4.0); pen.R = 1.3; pen.direct(B.p(T), 'L'); B.put('x', pen)
    labs(B, {T: 'IAF/MAHF 3000', 'D1900': ('1900', B.rd(T, 293, 8.0)), 'LUGNO': 'FAF 2101', 'MAPt': ('D0.6', m)}); done(B)

    B = Proc(D, A, 'SID', 'TANEGASHIMA-REVERSAL', var=V)
    pen = B.dep('13', 0.3, R=1.3); go_dme(B, pen, T, 5.6); pen.direct(B.p(T), 'R'); B.put('m', pen)
    pen = B.dep('31', 0.3, R=1.3); go_dme(B, pen, T, 5.6); pen.direct(B.p(T), 'L'); B.put('m', pen)
    labs(B, {T: '≥4000'}); done(B)


# ------------------------------------------------------------------ RJKA 奄美
def rjka(D):
    V = -6
    A = 'RJKA'
    K = 'AME'
    reg(D, A, {'SUKOM': ('282028.52N', '1293100.34E'), 'KA359': ('281910.25N', '1293404.22E'), 'YUWAN': ('281109.84N', '1292733.32E'),
               'KA360': ('281258.55N', '1293036.41E'), 'IKYUN': ('281514.26N', '1294314.97E'), 'SAMAX': ('281726.25N', '1293808.21E'),
               'ASABI': ('282154.09N', '1294035.25E'), 'KA361': ('282510.36N', '1294223.15E'), 'OLTIB': ('283057.74N', '1294534.44E'),
               'BOROS': ('283258.61N', '1295353.10E'), 'TUMGI': ('284357.05N', '1295300.74E'), 'KYORA': ('283758.79N', '1294212.30E'),
               'ANBOL': ('283528.93N', '1294804.04E'), 'KA152': ('282657.71N', '1294322.22E'), 'KA153': ('282415.35N', '1294152.90E')})
    T = Proc(D, A, 'APP', '', var=V)
    t03 = T.thr('03')

    def h_k(B): B.hold(K, 216, 'R', 3.0)                 # AME の北東、インバウンド 216 右旋回
    def h_k21(B): B.hold(K, 66, 'R', 3.0)                # AME の南西、インバウンド 066 右旋回

    def ins03(B):     # RNAV の初期進入（SUKOM／YUWAN／IKYUN → SAMAX）
        B.hold('YUWAN', 48, 'R', 3.0); B.hold('IKYUN', 193, 'R', 3.0)
        B.line('m', 'SUKOM', 'KA359', 'SAMAX'); B.line('m', 'YUWAN', 'KA360', 'SAMAX'); B.line('m', 'IKYUN', 'SAMAX')

    def ma_ils(B, m):  # HDG032 で 3000FT → 右旋回 AME
        pen = B.pen(m, 32); pen.straight(4.0); pen.R = 1.3; pen.direct(B.p(K), 'R'); B.put('x', pen); h_k(B)

    m = mapt(T, '03', 0.6)
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY03', var=V)
    ins03(B); B.line('m', 'SAMAX', 'LEDUM', t03); ma_ils(B, m)
    labs(B, {'SUKOM': 'IAF 2300', 'YUWAN': 'IAF 4000', 'IKYUN': 'IAF 3000', 'SAMAX': 'IF 1300', 'LEDUM': 'FAF 1287', 'MAPt': ('D0.8 IAM', m), K: 'MAHF 3000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY03', var=V)
    h_k(B); pen = tear1(B, K, 227, 11.0, 32); pen.go(B.p('LEDUM')); pen.go(t03); B.put('m', pen); ma_ils(B, m)
    labs(B, {K: 'IAF/MAHF 3000', 'D1800': ('1800', B.rd(K, 227, 11.0)), 'LEDUM': 'FAF 1287', 'MAPt': ('D0.8 IAM', m)}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY03', var=V)
    ins03(B); B.hold(K, 202, 'R', 3.0); B.line('m', 'SAMAX', 'ASABI', 'KA361')
    pen = B.pen('KA361', 32); pen.go(B.p('OLTIB')); pen.R = 1.5; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {'SUKOM': 'IAF 2300', 'YUWAN': 'IAF 4000', 'IKYUN': 'IAF 3000', 'SAMAX': 'IF 1300', 'ASABI': 'FAF 1300', 'KA361': 'MAPt', 'OLTIB': 'MATF', K: 'MAHF 3000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY21', var=V)
    B.hold('KYORA', 184, 'R', 3.0); B.hold('TUMGI', 213, 'R', 3.0); B.hold('BOROS', 62, 'R', 3.0)
    B.line('m', 'KYORA', 'ANBOL'); B.line('m', 'TUMGI', 'ANBOL'); B.line('m', 'BOROS', 'ANBOL'); B.line('m', 'ANBOL', 'OLTIB', 'KA152')
    pen = B.pen('KA152', 212); pen.go(B.p('KA153')); pen.R = 1.8; pen.direct(B.p('KYORA'), 'R'); B.put('x', pen)
    labs(B, {'KYORA': 'IAF/MAHF 3500', 'TUMGI': 'IAF 3500', 'BOROS': 'IAF 3000', 'ANBOL': 'IF 1700', 'OLTIB': 'FAF 1700', 'KA152': 'MAPt', 'KA153': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY03', var=V)
    mv = B.rd(K, 208, 2.0)
    h_k(B); pen = tear1(B, K, 225, 11.0, 28); pen.go(B.p('MALKI')); pen.go(mv); B.put('m', pen)
    pen = B.pen(mv, 28); pen.go(B.p(K)); pen.straight(3.5); pen.R = 1.3; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'D1700': ('1700', B.rd(K, 225, 11.0)), 'MALKI': 'FAF 1668', 'MAPt': ('D2.0', mv)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY21', var=V)
    mv = B.rd(K, 36, 0.7)
    h_k21(B); pen = tear1(B, K, 52, 11.0, 216); pen.go(B.p('TECHI')); pen.go(mv); B.put('m', pen)
    pen = B.pen(mv, 216); pen.go(B.p(K)); pen.straight(3.5); pen.R = 1.3; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3000', 'D1300': ('1300', B.rd(K, 52, 11.0)), 'TECHI': 'FAF 1656', 'MAPt': ('D0.7', mv)}); done(B)

    B = Proc(D, A, 'SID', 'KASARI REVERSAL', var=V)
    pen = B.dep('03', 1.5, R=1.0); pen.direct(B.p(K), 'R'); B.put('m', pen)
    pen = B.dep('21', 2.0, R=1.0); pen.direct(B.p(K), 'L'); B.put('m', pen)
    labs(B, {K: '≥3000'}); done(B)

    B = Proc(D, A, 'SID', 'PINNE', var=V)
    pen = B.dep('03', 0.5, R=1.0); hdg_icpt(B, pen, 273, 'R', K, 228, 10); pen.go(B.p('PINNE')); B.put('m', pen)
    pen = B.dep('21', 0.3, R=1.0); go_dme(B, pen, K, 3.0); pen.R = 0.8; pen.turn_to_hdg(B.t(240), 'R'); icpt(B, pen, K, 228, 5); pen.go(B.p('PINNE')); B.put('m', pen)
    labs(B, {'PINNE': '≥6000'}); done(B)


# ------------------------------------------------------------------ RJKI 喜界
def rjki(D):
    V = -6
    A = 'RJKI'
    K = 'AME'
    fill_rw(D, A)
    reg(D, A, {'TENES': ('281943.97N', '1300537.80E'), 'MUCHA': ('282808.67N', '1300022.17E'), 'KI555': ('282524.41N', '1300245.24E'),
               'POMAS': ('283014.76N', '1300839.09E'), 'KI556': ('282239.69N', '1300408.77E'), 'LAVIP': ('282101.16N', '1300000.49E'),
               'KI557': ('281811.64N', '1295254.36E'), 'BANTA': ('282108.69N', '1300648.92E'), 'KI550': ('282438.74N', '1300335.68E'),
               'UNUTU': ('282206.72N', '1300004.64E'), 'KI551': ('282041.41N', '1295806.35E'), 'KI552': ('281944.36N', '1295647.29E'),
               'KI554': ('281750.21N', '1295409.24E'), 'SGIRA': ('282036.09N', '1295111.50E')})

    def ias(B):
        B.hold('MUCHA', 147, 'R', 3.0); B.hold('POMAS', 265, 'L', 3.0)

    B = Proc(D, A, 'APP', 'RNP Y RWY25 (LPV only)', var=V)
    ias(B); B.hold('TENES', 290, 'L', 3.0)
    B.line('m', 'MUCHA', 'KI555', 'KI556'); B.line('m', 'POMAS', 'KI556'); B.line('m', 'TENES', 'KI556'); B.line('m', 'KI556', 'LAVIP', B.thr('25'))
    pen = B.pen(B.thr('25'), 246); pen.go(B.p('KI557')); pen.R = 1.8; pen.direct(B.p('TENES'), 'L'); B.put('x', pen)
    labs(B, {'MUCHA': 'IAF 3000', 'POMAS': 'IAF 3000', 'TENES': 'IAF/MAHF 3000', 'KI555': '', 'KI556': 'IF 1300', 'LAVIP': 'FAF 1300', 'KI557': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY25', var=V)
    ias(B); B.hold('BANTA', 290, 'L', 3.0)
    B.line('m', 'MUCHA', 'KI550'); B.line('m', 'POMAS', 'KI550'); B.line('m', 'BANTA', 'KI550'); B.line('m', 'KI550', 'UNUTU', 'KI551', 'KI552')
    pen = B.pen('KI552', 231); pen.go(B.p('KI554')); pen.R = 1.8; pen.direct(B.p('BANTA'), 'L'); B.put('x', pen)
    labs(B, {'MUCHA': 'IAF 3000', 'POMAS': 'IAF 3000', 'BANTA': 'IAF/MAHF 3000', 'KI550': 'IF 1500', 'UNUTU': 'FAF 1500', 'KI551': '', 'KI552': 'MAPt', 'KI554': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(K, 132, 12.3)
    B.hold(K, 132, 'L', 3.0)                              # AME の北西、インバウンド 132 左旋回
    B.line('m', K, 'SGIRA', m)
    pen = B.pen(m, 132); pen.straight(0.5); pen.R = 1.5; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IF/MAHF 3000', 'SGIRA': 'FAF', 'MAPt': ('D12.3', m)}); done(B)

    B = Proc(D, A, 'SID', 'KASARI', var=V)
    pen = B.dep('07', 0.3, R=1.0); pen.direct(B.p(K), 'L'); B.put('m', pen)
    pen = B.dep('25', 0.3, R=1.0); pen.direct(B.p(K), 'R'); B.put('m', pen)
    labs(B, {K: '≥3000'}); done(B)


# ------------------------------------------------------------------ RJKN 徳之島
def rjkn(D):
    V = -6
    A = 'RJKN'
    K = 'TKE'
    fill_rw(D, A)
    reg(D, A, {'MSIRO': ('275455.55N', '1285309.93E'), 'KN950': ('275956.3N', '1285322.7E'), 'TOROS': ('280527.7N', '1285604.4E'),
               'SOTEZ': ('280009.8N', '1284636.2E'), 'KBIRI': ('275942.5N', '1290009.3E'), 'ISENN': ('273749.11N', '1285716.58E'),
               'SHODA': ('273848.69N', '1284456.45E'), 'HORAI': ('273816.33N', '1285140.18E'), 'ITABU': ('274315.93N', '1285210.62E'),
               'KN150': ('274445.85N', '1285219.75E'), 'KN151': ('274826.78N', '1285242.21E'), 'KIBIZ': ('274341.08N', '1285108.57E')})
    t19 = Proc(D, A, 'APP', '', var=V).thr('19')

    def h_k(B): B.hold(K, 352, 'R', 3.0)                 # TKE の南、インバウンド 352 右旋回

    def ma19(B):      # TKE R188 で 5.0DME → 右旋回 TKE
        pen = B.pen(t19, 188); pen.go(B.p(K)); pen.h = B.t(188); go_dme(B, pen, K, 5.0); pen.R = 1.3; pen.direct(B.p(K), 'R'); B.put('x', pen); h_k(B)

    B = Proc(D, A, 'APP', 'LOC Y RWY 19', var=V)
    h_k(B); pen = tear1(B, K, 352, 10.5, 188); pen.go(B.p('MSIRO')); pen.go(t19); B.put('m', pen); ma19(B)
    labs(B, {K: 'IAF/MAHF 3500', 'D2300': ('2300', B.rd(K, 352, 10.5)), 'MSIRO': 'FAF 1399', 'MAPt': ('D0.6 ITK', t19)}); done(B)

    B = Proc(D, A, 'APP', 'LOC Z RWY 19', var=V)
    B.hold('TOROS', 209, 'R', 3.0); B.hold('SOTEZ', 98, 'R', 3.0); B.hold('KBIRI', 278, 'R', 3.0)
    for f in ('TOROS', 'SOTEZ', 'KBIRI'): B.line('m', f, 'KN950')
    B.line('m', 'KN950', 'MSIRO', t19); ma19(B)
    labs(B, {'TOROS': 'IAF 2000', 'SOTEZ': 'IAF 3000', 'KBIRI': 'IAF 4300', 'KN950': 'IF 2000', 'MSIRO': 'FAF 1399', 'MAPt': ('D0.6 ITK', t19)}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY 01', var=V)
    B.hold('SHODA', 40, 'R', 3.0); B.hold('ISENN', 168, 'R', 3.0); B.hold('HORAI', 11, 'L', 3.0)
    B.line('m', 'SHODA', 'HORAI'); B.line('m', 'ISENN', 'HORAI'); B.line('m', 'HORAI', 'ITABU', 'KN150', 'KN151')
    pen = B.pen('KN151', 11); pen.straight(0.5); pen.R = 1.5; pen.direct(B.p('SHODA'), 'L'); B.put('x', pen)
    labs(B, {'SHODA': 'IAF/MAHF 4000', 'ISENN': 'IAF 4000', 'HORAI': 'IF 1300', 'ITABU': 'FAF 2100', 'KN150': '', 'KN151': 'MAPt'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY 01', var=V)
    m = B.rd(K, 201, 1.0)
    B.hold(K, 224, 'L', 3.0)                             # TKE の北東、インバウンド 224 左旋回
    pen = tear1(B, K, 224, 8.0, 21); pen.go(B.p('KIBIZ')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 21); pen.go(B.p(K)); pen.R = 0.8; pen.direct(B.rd(K, 301, 2.0), 'L'); pen.h = B.t(301); go_dme(B, pen, K, 6.5)
    pen.R = 1.3; pen.direct(B.p(K), 'R'); B.put('x', pen)
    labs(B, {K: 'IAF/MAHF 3500', 'D1400': ('1400', B.rd(K, 224, 8.0)), 'KIBIZ': 'FAF 2021', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'TOKUNOSHIMA', var=V)
    pen = B.dep('01', 0.3, R=1.0); icpt(B, pen, K, 359, 3); go_dme(B, pen, K, 5.0); pen.R = 1.5; pen.direct(B.p(K), 'L'); B.put('m', pen)
    pen = B.dep('19', 0.5, R=1.0); pen.direct(B.p(K), 'R'); B.put('m', pen)
    B.line('t', K, 'KUNIG', 'ONC'); B.line('t', K, B.rd(K, 25, 15.0), 'MEKAX'); B.line('t', K, 'PINNE', 'AME')
    labs(B, {K: '≥3000', 'KUNIG': 'KUNIG', 'ONC': 'ONC', 'MEKAX': '≥11000', 'PINNE': '≥6000', 'AME': 'KASARI'}); done(B)


REGION = [rjff, rjfr, rjfs, rjfo, rjfa, rjfz, rjfu, rjft, rjfm, rjfk, rjfn, rjfy, rjda, rjdb, rjdt, rjfe, rjdu, rjdm, rjfc, rjfg, rjka, rjki, rjkn]


def build(D):
    OUT.clear()
    for f in REGION:
        f(D)
    return OUT
