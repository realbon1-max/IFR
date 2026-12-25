# 北海道（と大湊）の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
# 位置はチャートに書かれた waypoint の座標、VOR のラジアル／DME、滑走路の末端から作る。
from convlib import Proc, dms
from geo import dest, brg, gc, Pen, intercept_course, adiff
from conv_kanto import reg, turn_icpt, go_dme, arc_to_line, fill_rw, xtrack
from conv_kinki import icpt, hdg_icpt, inb_icpt, cross, labs, ma_direct

OUT = []


def done(B):
    OUT.append(B.out())


def rad(B, nav, fix):
    """nav から見た fix のラジアル（°M）"""
    p = fix if isinstance(fix, (list, tuple)) else B.p(fix)
    return (brg(B.p(nav), p) - B.var) % 360


def tear(B, nav, out, nm, inb, target=None, R=None):
    """ティアドロップ：VOR から outbound の radial を nm まで出て、1回の旋回で inbound（°M）の radial に乗る。
    旋回の向きは2本の radial の位置関係から、半径は2本の間隔の半分にする（チャートの形に合わせる）"""
    import math
    r = (inb + 180) % 360
    turn = 'R' if (r - out) % 360 < 180 else 'L'
    sep = nm * math.sin(math.radians(abs(((r - out + 180) % 360) - 180)))
    pen = B.pen(nav, out); pen.go(B.rd(nav, out, nm))
    pen.R = R or max(1.0, sep / 2); pen.turn_to_hdg(B.t(inb), turn)
    return pen


def tearx(B, nav, out, nm, turn, inb, target=None, R=None):
    return tear(B, nav, out, nm, inb, target)


# ------------------------------------------------------------------ RJCC 新千歳
def rjcc(D):
    V = -10
    A = 'RJCC'
    M, C = 'MKE', 'CHE'

    def h_mke(B): B.hold(M, 280, 'L', 4.0)

    def ma19(B, t, hdg=182):     # HDG182 で 700FT → 左旋回 MKE R320 で MKE
        pen = B.pen(t, hdg); pen.straight(0.8); pen.R = 1.0; inb_icpt(B, pen, 150, 'L', M, 320, 30)
        pen.go(B.p(M)); B.put('x', pen); h_mke(B)

    def ma01(B, t):              # HDG002 で 700FT → 右旋回 MKE R335 で MKE
        pen = B.pen(t, 2); pen.straight(0.8); pen.R = 1.0; inb_icpt(B, pen, 120, 'R', M, 335, 30)
        pen.go(B.p(M)); B.put('x', pen); h_mke(B)

    T = Proc(D, A, 'APP', '', var=V)
    t01L, t01R, t19L, t19R = T.thr('01L'), T.thr('01R'), T.thr('19L'), T.thr('19R')

    # ---- ILS RWY19R
    for nm, IF, FAF in (('ILS X or LOC X RWY19R (CAT II & III)', 'ISIYA', 'OPORO'),
                        ('ILS Y RWY19R (CAT II & III)', 'NACKS', 'BEMSI'),
                        ('ILS Z or LOC Z RWY19R (CAT II & III)', 'NACKS', 'OPORO')):
        B = Proc(D, A, 'APP', nm, var=V)
        B.hold(IF, 182, 'R', 6.0 if IF == 'NACKS' else 5.8); B.line('m', IF, FAF, t19R); ma19(B, t19R)
        labs(B, {IF: 'IF', FAF: 'FAF'}); done(B)

    # ---- ILS RWY19L
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY19L', var=V)
    B.hold('NAPRO', 182, 'R', 5.6); B.line('m', 'NAPRO', 'NESIC', t19L); ma19(B, t19L)
    labs(B, {'NAPRO': 'IF', 'NESIC': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY19L', var=V)
    B.hold('PUNCH', 182, 'R', 5.0); B.hold('KAORY', 223, 'R', 4.0); B.hold('PUPIG', 272, 'R', 4.0)
    for f in ('ASIRI', 'BANSU', 'KAORY', 'PUPIG'):
        B.line('m', f, 'PUNCH')
    B.line('m', 'PUNCH', 'NESIC', t19L); ma19(B, t19L)
    labs(B, {'ASIRI': 'IAF 3000', 'BANSU': 'IAF 2000', 'KAORY': 'IAF 3000', 'PUPIG': 'IAF 4000', 'PUNCH': 'IF', 'NESIC': 'FAF'}); done(B)

    # ---- ILS RWY01L/01R（GUVOX・YOTEI が IF、待機あり）
    for nm, IF, FAF, t in (('ILS Y RWY01L', 'GUVOX', 'AVPAR', t01L), ('ILS Z or LOC RWY01L', 'GUVOX', 'EKELU', t01L),
                           ('ILS Y RWY01R', 'YOTEI', 'IDPAR', t01R), ('ILS Z or LOC RWY01R', 'YOTEI', 'IGIKU', t01R)):
        B = Proc(D, A, 'APP', nm, var=V)
        B.hold(IF, 2, 'L', 6.0); B.line('m', IF, FAF, t); ma01(B, t)
        labs(B, {IF: 'IF', FAF: 'FAF'}); done(B)

    # ---- VOR
    for nm, t in (('VOR RWY19L', t19L), ('VOR RWY19R', t19R)):
        B = Proc(D, A, 'APP', nm, var=V)
        B.hold(C, 20, 'R', 4.0); m = B.rd(C, 11, 5.5); f = B.rd(C, 11, 9.0)
        pen = tearx(B, C, 26, 14.0, 'L', 191, m, R=1.5); pen.go(f); pen.go(m); B.put('m', pen)
        pen = B.pen(m, 191); pen.straight(0.5); pen.R = 1.3; inb_icpt(B, pen, 150, 'L', M, 328, 30); pen.go(B.p(M)); B.put('x', pen); h_mke(B)
        labs(B, {'CHE': 'IAF 5000', 'FAF': ('D9.0', f), 'MAPt': ('D5.5', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    B.hold(C, 181, 'R', 4.0); m = dest(B.p(C), B.t(15), 3.6)
    pen = tearx(B, C, 166, 14.0, 'R', 1, C, R=1.5); pen.go(B.p(C)); B.put('m', pen); B.line('m', C, m)
    pen = B.pen(m, 15); pen.straight(0.5); pen.R = 1.3; inb_icpt(B, pen, 130, 'R', M, 339, 30); pen.go(B.p(M)); B.put('x', pen); h_mke(B)
    labs(B, {'CHE': 'IAF 5000', 'MAPt': ('3.6NM', m)}); done(B)

    # ---- SID
    def d01(B, rid):             # RWY HDG で 1NM（CHE 6.3DME）→ 右旋回で CHE へ
        pen = B.dep(rid, 1.0, R=1.5); pen.direct(B.p(C), 'R'); return pen

    def d19(B, rid):
        pen = B.dep(rid, 0.3, R=1.3); pen.go(B.p(C)); return pen

    def via_che(B, radial, end, lab):
        for r in ('01L', '01R'):
            B.put('m', d01(B, r))
        for r in ('19L', '19R'):
            B.put('m', d19(B, r))
        if end:
            B.line('m', C, end)
        labs(B, lab)

    B = Proc(D, A, 'SID', 'CHITOSE', var=V); via_che(B, None, None, {'CHE': ''}); done(B)
    B = Proc(D, A, 'SID', 'HAKODATE', var=V); via_che(B, 224, 'HWE', {'D8.0 CHE': ('≥3600', B.rd(C, 224, 8.0)), 'HWE': ''}); done(B)
    B = Proc(D, A, 'SID', 'SAVIT', var=V); via_che(B, 224, 'SAVIT', {'D8.0 CHE': ('≥3600', B.rd(C, 224, 8.0)), 'SAVIT': ''}); done(B)
    B = Proc(D, A, 'SID', 'TEKKO', var=V); via_che(B, 256, 'TEKKO', {'TEKKO': ''}); done(B)
    B = Proc(D, A, 'SID', 'TOBBY', var=V); via_che(B, 185, 'TOBBY', {'D11 CHE': ('≥7000', B.rd(C, 185, 11.0)), 'TOBBY': ''}); done(B)

    def d19_left(B, rid, R=1.3):  # RWY HDG で CHE 2.0DME → 左旋回
        pen = B.dep(rid, 0.3, R=R); go_dme(B, pen, C, 2.0); return pen

    B = Proc(D, A, 'SID', 'HOKUTO', var=V)
    for r in ('01L', '01R'):   # CHE R021 → MKE R352 で KURIS（両者は KURIS の手前で合流する）
        pen = B.dep(r, 1.0, R=1.5); hdg_icpt(B, pen, 60, 'R', C, 21, 15)
        x = intercept_course(B.p(C), B.t(21), B.p(M), B.t(352))   # R021 と R352 の合流点
        pen.go(x); pen.go(B.p('KURIS')); B.put('m', pen)
    q = B.rd(C, 136, 5.0)
    for r in ('19L', '19R'):
        pen = B.dep(r, 0.3, R=1.3); cross(B, pen, M, 320); pen.R = 1.3; pen.direct(q, 'L'); B.put('m', pen)
    pen = B.pen(q, 136); pen.R = 1.5; hdg_icpt(B, pen, 30, 'L', M, 352, 25)
    pen.go(B.p('KURIS')); B.put('m', pen)
    labs(B, {'D15 CHE': ('≥3000', B.rd(C, 21, 15.0)), 'D5 CHE': ('≥3000', q), 'D13 MKE': ('≥5000', B.rd(M, 352, 13.0)), 'KURIS': '≥7000'}); done(B)

    B = Proc(D, A, 'SID', 'KURIS', var=V)
    for r in ('01L', '01R'):
        pen = B.dep(r, 0.5, R=1.3); icpt(B, pen, C, 11, 10); pen.go(B.p('KURIS')); B.put('m', pen)
    for r in ('19L', '19R'):
        pen = d19_left(B, r); pen.R = 1.5; pen.turn_to_hdg(B.t(100), 'L'); pen.turn_to_hdg(B.t(330), 'L')
        icpt(B, pen, C, 11, 15); pen.go(B.p('KURIS')); B.put('m', pen)
    labs(B, {'KURIS': ''}); done(B)

    B = Proc(D, A, 'SID', 'MUKAWA', var=V)
    for r in ('01L', '01R'):
        pen = B.dep(r, 1.0, R=1.5); inb_icpt(B, pen, 150, 'R', M, 341, 15); pen.go(B.p(M)); B.put('m', pen)
    for r in ('19L', '19R'):
        pen = d19_left(B, r); inb_icpt(B, pen, 120, 'L', M, 320, 15); pen.go(B.p(M)); B.put('m', pen)
    B.line('m', M, 'TOBBY'); labs(B, {'D12 MKE': ('≥3000', B.rd(M, 341, 12.0)), 'D10 MKE': ('≥3000', B.rd(M, 320, 10.0)), 'MKE': '≤11000', 'TOBBY': ''}); done(B)

    B = Proc(D, A, 'SID', 'NAGANUMA', var=V)
    for r in ('01L', '01R'):
        pen = B.dep(r, 1.0, R=1.5); hdg_icpt(B, pen, 60, 'R', C, 21, 15); go_dme(B, pen, C, 15.0); pen.straight(0.5)
        pen.R = 1.8; inb_icpt(B, pen, 220, 'L', C, 5, 20); pen.go(B.p(C)); B.put('m', pen)
    labs(B, {'D15 CHE': ('≥3000', B.rd(C, 21, 15.0)), 'D10 CHE': ('≥6000', B.rd(C, 5, 10.0)), 'CHE': '≥9000'}); done(B)

    B = Proc(D, A, 'SID', 'TOKACHI', var=V)
    for r in ('01L', '01R'):          # 右旋回 HDG130 で R088（BOKSO）、さらに R097（RAKNO）へ
        for rd_, end in ((88, 'BOKSO'), (97, 'RAKNO')):
            pen = B.dep(r, 1.0, R=1.5); hdg_icpt(B, pen, 130, 'R', C, rd_, 25); pen.go(B.p(end)); B.put('m', pen)
    for r in ('19L', '19R'):          # CHE 2.0DME で左旋回、CHE の近くで R088／R097 に乗る
        for rd_, end in ((88, 'BOKSO'), (97, 'RAKNO')):
            pen = d19_left(B, r); pen.R = 1.0; pen.direct(B.rd(C, rd_, 3.0), 'L'); pen.go(B.p(end)); B.put('m', pen)
    labs(B, {'D12 CHE': ('≤5000', B.rd(C, 88, 12.0)), 'D22 CHE': ('9000-11000', B.rd(C, 88, 22.0)), 'BOKSO': '', 'RAKNO': ''}); done(B)

    B = Proc(D, A, 'SID', 'YUFUTSU', var=V)
    q = B.rd(C, 136, 5.0)
    for r in ('19L', '19R'):
        pen = B.dep(r, 0.3, R=1.3); cross(B, pen, M, 320); pen.R = 1.3; pen.direct(q, 'L'); B.put('m', pen)
    B.line('m', q, M, 'TOBBY'); labs(B, {'D5 CHE': ('≥3000', q), 'MKE': '', 'D7 MKE': ('≤8000', B.rd(M, 202, 7.0)), 'TOBBY': ''}); done(B)

    # ---- STAR
    B = Proc(D, A, 'STAR', 'CHITOSE', var=V)
    x = intercept_course(B.p(C), B.t(45), B.p(M), B.t(360))
    B.line('m', C, x, B.rd(M, 360, 31.1))
    B.arc('m', M, 31.1, 360, rad(B, M, 'ISIYA'), 'L'); B.line('m', B.rd(M, rad(B, M, 'ISIYA'), 31.1), 'ISIYA')
    B.arc('t', M, 31.2, 360, rad(B, M, 'NAPRO'), 'L')
    labs(B, {'CHE': '', 'D25.0 MKE': ('≤7000', B.rd(M, 360, 25.0)), 'D30.0 MKE': ('≥5000', B.rd(M, 360, 30.0)), 'ISIYA': '≥3000', 'NAPRO': '≥3000'}); done(B)

    B = Proc(D, A, 'STAR', 'NAVER  MUKAWA', var=V)
    B.hold('NAVER', 21, 'L', 4.0)
    x = intercept_course(B.p('NAVER'), B.t(21), B.p(M), B.t(61))
    B.line('m', 'NAVER', x)
    B.line('m', x, 'YUKII', 'GUVOX'); B.line('m', x, 'YOKOH', 'YOTEI')
    pen = B.pen(M, B.t(180)); pen.go(B.rd(M, 180, 8.0)); pen.R = 1.5; pen.turn_to_hdg(B.t(270), 'R')
    x2 = intercept_course(pen.p, pen.h, B.p('GUVOX'), B.t(182))
    if x2: pen.pts.append(x2); pen.p = x2
    B.put('m', pen); B.line('m', pen.p, 'YUKII')
    labs(B, {'NAVER': '', 'YUKII': '', 'YOKOH': '', 'GUVOX': 'IF', 'YOTEI': 'IF', 'MKE': '', 'D8.0 MKE': ('', B.rd(M, 180, 8.0))}); done(B)


# ------------------------------------------------------------------ RJCJ 千歳（自衛隊、ZYT TACAN）
def rjcj(D):
    V = -10
    A = 'RJCJ'
    Z, C, M = 'ZYT', 'CHE', 'MKE'

    def h_abira(B): B.hold('ABIRA', 271, 'R', 6.0)       # D13 → D19
    def h_mke(B): B.hold(M, 280, 'L', 4.0)

    T = Proc(D, A, 'APP', '', var=V)
    t36, t18 = T.thr('36R'), T.thr('18L')

    def ma36(B, m):               # HDG002 → 右旋回 HDG136 → ZYT R091 で ABIRA
        pen = B.pen(m, 2); pen.straight(0.3); pen.R = 0.8; hdg_icpt(B, pen, 136, 'R', Z, 91, 20)
        pen.go(B.p('ABIRA')); B.put('x', pen); h_abira(B)

    def ma18(B, m):               # ZYT R182 → 左旋回 → ZYT R091 で ABIRA
        pen = B.pen(m, 182); pen.go(B.p(Z)); pen.straight(0.5); pen.R = 1.0; hdg_icpt(B, pen, 60, 'L', Z, 91, 20)
        pen.go(B.p('ABIRA')); B.put('x', pen); h_abira(B)

    def abira36(B):               # ABIRA から D13.0 ARC（時計回り）で NOBIG
        h_abira(B); B.arc('m', Z, 13.0, 91, 182, 'R')

    def jommy36(B):               # JOMMY から R091 を D16 まで → D16.0 ARC（時計回り）→ R157 → NOBIG
        B.hold('JOMMY', 271, 'R', 9.0)
        B.line('m', 'JOMMY', B.rd(Z, 91, 16.0)); B.arc('m', Z, 16.0, 91, 182, 'R'); B.line('m', B.rd(Z, 182, 16.0), 'NOBIG')

    def abira18(B):               # ABIRA から D13.0 ARC（反時計回り）で OPANO
        h_abira(B); B.arc('m', Z, 13.0, 91, rad(B, Z, 'OPANO'), 'L')

    def jommy18(B):
        B.hold('JOMMY', 271, 'R', 9.0)
        B.line('m', 'JOMMY', B.rd(Z, 91, 16.0)); B.arc('m', Z, 16.0, 91, 2, 'L'); B.line('m', B.rd(Z, 2, 16.0), 'OPANO')

    for nm, ent, faf, lab in (('ILS X RWY36R', abira36, 'ARAPA', {'ABIRA': 'IAF 4000'}),
                              ('ILS Y RWY36R', jommy36, 'ARAPA', {'JOMMY': 'IAF FL140'}),
                              ('ILS Z RWY36R', None, 'ARAPA', {}),
                              ('LOC RWY36R', None, 'ARAPA', {}),
                              ('TACAN Y RWY36R', abira36, 'EKOMU', {'ABIRA': 'IAF 4000'}),
                              ('TACAN Z RWY36R', jommy36, 'EKOMU', {'JOMMY': 'IAF FL140'})):
        B = Proc(D, A, 'APP', nm, var=V)
        if ent: ent(B)
        B.line('m', 'NOBIG', faf, t36); ma36(B, t36)
        labs(B, dict(lab, **{'NOBIG': 'IF', faf: 'FAF', 'ABIRA': '4000'})); done(B)

    for nm, ent, lab in (('TACAN Y RWY18L', abira18, {'ABIRA': 'IAF 4000'}), ('TACAN Z RWY18L', jommy18, {'JOMMY': 'IAF FL140'})):
        B = Proc(D, A, 'APP', nm, var=V)
        ent(B); m = B.rd(Z, 2, 2.3)
        B.line('m', 'OPANO', 'OLPOL', m); ma18(B, m)
        labs(B, dict(lab, **{'OPANO': 'IF', 'OLPOL': 'FAF', 'MAPt': ('D2.3', m), 'ABIRA': '4000'})); done(B)

    # ---- CHE を使う VOR
    B = Proc(D, A, 'APP', 'VOR NR1 RWY36R', var=V)
    m = dest(B.p(C), B.t(1), 4.6); B.hold(C, 181, 'R', 4.0)
    pen = tearx(B, C, 161, 15.0, 'R', 1, C, R=1.8); pen.go(B.p(C)); B.put('m', pen); B.line('m', C, m)
    pen = B.pen(m, 1); pen.R = 1.3; pen.turn_to_hdg(B.t(135), 'R'); pen.straight(8.0); B.put('x', pen)
    labs(B, {'CHE': 'IAF FL140/7000', 'MAPt': ('4.6NM', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR NR2 RWY36R', var=V)
    m = dest(B.p(C), B.t(1), 4.6)
    B.line('m', 'KOMAI', C, m)
    pen = B.pen(m, 1); pen.R = 1.3; inb_icpt(B, pen, 120, 'R', M, 335, 30); pen.go(B.p(M)); B.put('x', pen); h_mke(B)
    labs(B, {'KOMAI': 'IAF', 'MAPt': ('4.6NM', m), 'MKE': '5000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR_DME NR1 RWY18L', var=V)
    m = B.rd(C, 3, 6.2); B.hold(C, 200, 'R', 4.0)
    pen = tear(B, C, 23, 25.0, 183); pen.go(B.rd(C, 3, 12.0)); pen.go(m); B.put('m', pen)
    B.line('x', m, C, B.rd(C, 183, 6.0))
    labs(B, {'CHE': 'IAF FL140/7000', 'D12 CHE': ('', B.rd(C, 3, 12.0)), 'MAPt': ('D6.2', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR_DME NR2 RWY18L', var=V)
    w = B.rd(C, 3, 17.7); m = B.rd(C, 3, 6.2)
    B.line('m', w, B.rd(C, 3, 12.0), m)
    pen = B.pen(m, 183); pen.R = 1.3; inb_icpt(B, pen, 120, 'L', M, 320, 30); pen.go(B.p(M)); B.put('x', pen); h_mke(B)
    labs(B, {'WAKSA': ('IAF', w), 'D12 CHE': ('', B.rd(C, 3, 12.0)), 'MAPt': ('D6.2', m), 'MKE': '5000'}); done(B)

    # ---- SID
    def to_che(B):
        for r in ('36R', '36L'):
            pen = B.dep(r, 1.0, R=1.5); pen.direct(B.p(C), 'R'); B.put('m', pen)
        for r in ('18L', '18R'):
            pen = B.dep(r, 0.3, R=1.3); pen.go(B.p(C)); B.put('m', pen)

    for nm, end, lab in (('CHITOSE', None, {'CHE': ''}), ('HAKODATE', 'HWE', {'HWE': ''}), ('SAVIT', 'SAVIT', {'SAVIT': ''}),
                         ('TEKKO', 'TEKKO', {'TEKKO': ''}), ('TOBBY', 'TOBBY', {'TOBBY': ''})):
        B = Proc(D, A, 'SID', nm, var=V); to_che(B)
        if end: B.line('m', C, end)
        labs(B, lab); done(B)

    B = Proc(D, A, 'SID', 'CHITOSE-REVERSAL', var=V)
    for r in ('18L', '18R'):
        pen = B.dep(r, 1.0, R=1.3); hdg_icpt(B, pen, 46, 'L', Z, 91, 15); go_dme(B, pen, Z, 20.0); pen.R = 2.0; pen.direct(B.p(Z), 'L'); B.put('m', pen)
    for r in ('36R', '36L'):
        pen = B.dep(r, 0.3, R=1.3); icpt(B, pen, Z, 360, 3); go_dme(B, pen, Z, 15.0); pen.R = 2.0; pen.direct(B.p(Z), 'R'); B.put('m', pen)
    labs(B, {'ZYT': '', 'D20.0 ZYT': ('', B.rd(Z, 91, 20.0)), 'D15.0 ZYT': ('', B.rd(Z, 360, 15.0))}); done(B)

    B = Proc(D, A, 'SID', 'KURIS', var=V)
    for r in ('36R', '36L'):
        pen = B.dep(r, 0.5, R=1.3); icpt(B, pen, C, 11, 10); pen.go(B.p('KURIS')); B.put('m', pen)
    for r in ('18L', '18R'):
        pen = B.dep(r, 1.0, R=1.3); pen.turn_to_hdg(B.t(100), 'L'); pen.turn_to_hdg(B.t(330), 'L')
        icpt(B, pen, C, 11, 15); pen.go(B.p('KURIS')); B.put('m', pen)
    labs(B, {'KURIS': ''}); done(B)

    B = Proc(D, A, 'SID', 'MUKAWA', var=V)
    for r in ('36R', '36L'):
        pen = B.dep(r, 1.0, R=1.5); inb_icpt(B, pen, 150, 'R', M, 336, 15); pen.go(B.p(M)); B.put('m', pen)
    for r in ('18L', '18R'):
        pen = B.dep(r, 1.0, R=1.3); inb_icpt(B, pen, 120, 'L', M, 321, 15); pen.go(B.p(M)); B.put('m', pen)
    B.line('m', M, 'TOBBY'); labs(B, {'MKE': '≤11000', 'TOBBY': ''}); done(B)

    B = Proc(D, A, 'SID', 'TOKACHI', var=V)
    for rd_, end in ((88, 'BOKSO'), (97, 'RAKNO')):
        for r in ('36R', '36L'):     # 右旋回 HDG130 で R088／R097 に乗る
            pen = B.dep(r, 1.0, R=1.5); hdg_icpt(B, pen, 130, 'R', C, rd_, 25); pen.go(B.p(end)); B.put('m', pen)
        for r in ('18L', '18R'):     # 左旋回 HDG130 で、CHE の近くで R088／R097 に乗る
            pen = B.dep(r, 1.0, R=1.0); pen.direct(B.rd(C, rd_, 3.0), 'L'); pen.go(B.p(end)); B.put('m', pen)
    labs(B, {'D12 CHE': ('≤5000', B.rd(C, 88, 12.0)), 'D22 CHE': ('9000-11000', B.rd(C, 88, 22.0)), 'BOKSO': '', 'RAKNO': ''}); done(B)

    B = Proc(D, A, 'STAR', 'KOMAI', var=V)
    x = intercept_course(B.p('NAVER'), B.t(21), B.p(M), B.t(61)); B.line('m', 'NAVER', x, 'KOMAI')
    B.hold('NAVER', 21, 'L', 4.0)
    pen = B.pen(M, 180); pen.go(B.rd(M, 180, 8.0)); pen.R = 1.5; pen.turn_to_hdg(B.t(270), 'R'); cross(B, pen, M, 221, 30)
    pen.R = 1.0; inb_icpt(B, pen, 30, 'R', C, 181, 10); pen.go(B.p('KOMAI')); B.put('m', pen)
    labs(B, {'NAVER': 'MHA6000', 'MKE': '', 'D8 MKE': ('', B.rd(M, 180, 8.0)), 'KOMAI': ''}); done(B)


# ------------------------------------------------------------------ RJSO 大湊（SID 2枚とも名前が空なので1つにまとめる）
def rjso(D):
    V = -9
    A = 'RJSO'
    O = 'OMT'
    fill_rw(D, A)
    B = Proc(D, A, 'SID', '', var=V)
    for r, tn in (('04', 'R'), ('22', 'L')):
        pen = B.dep(r, 0.5, R=1.0); pen.direct(B.rd(O, 200, 3.0), tn); pen.go(B.rd(O, 200, 8.0))
        B.put('m', pen)
    pen = B.pen(B.rd(O, 200, 8.0), 200); pen.R = 1.8; pen.direct(B.p(O), 'L'); B.put('m', pen)   # OMINATO REVERSAL
    B.line('m', B.rd(O, 200, 8.0), 'MUTSU')                                                       # MUTSU
    B.line('t', O, 'OHMAR'); B.line('t', O, 'HIBAR'); B.line('t', 'MUTSU', 'MIS')
    labs(B, {'OMT': '≥5000', 'MUTSU': '≥4000', 'OHMAR': '≥6000', 'HIBAR': '', 'MIS': ''}); done(B)


# ------------------------------------------------------------------ RJCO 札幌（丘珠）
def rjco(D):
    V = -10
    A = 'RJCO'
    S = 'SPE'
    reg(D, A, {'CLAKY': ('425942.20N', '1412500.34E'), 'OKEBA': ('430040.24N', '1412732.82E'), 'JODAI': ('430519.54N', '1413226.71E'),
               'PALSI': ('430338.77N', '1413135.58E'), 'ADPIN': ('430209.52N', '1412934.15E'), 'IKANU': ('430429.45N', '1412622.74E'),
               'CO252': ('430533.00N', '1412455.68E'), 'RW32': ('430645.58N', '1412316.16E'), 'CO253': ('431329.07N', '1411401.12E')})

    def h_spe(B, inb, turn): B.hold(S, inb, turn, 4.0)

    B = Proc(D, A, 'APP', 'RNP RWY32', var=V)
    B.line('m', 'CLAKY', 'OKEBA', 'ADPIN'); B.line('m', 'JODAI', 'PALSI', 'ADPIN'); B.line('m', 'ADPIN', 'IKANU', 'CO252', 'RW32')
    pen = B.pen('RW32', 315); pen.go(B.p('CO253')); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen); h_spe(B, 140, 'L')
    labs(B, {'CLAKY': 'IAF', 'JODAI': 'IAF', 'OKEBA': '', 'PALSI': '', 'ADPIN': 'IF', 'IKANU': 'FAF', 'RW32': 'MAPt', 'CO253': '', 'SPE': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY14', var=V)
    m = dest(B.p(S), B.t(144), 4.4); h_spe(B, 330, 'R')
    # 基礎旋回：東側を出て左旋回、西側を 150° で戻る
    pen = tear(B, S, 340, 8.0, 150); pen.go(B.p(S)); B.put('m', pen); B.line('m', S, m)
    pen = B.pen(m, 144); pen.R = 1.3; pen.direct(B.p(S), 'L'); pen.h = B.t(350); go_dme(B, pen, S, 8.0); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen)
    labs(B, {'SPE': 'IAF', 'MAPt': ('4.4NM', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY32', var=V)
    m = B.rd(S, 144, 5.3); h_spe(B, 130, 'L')
    pen = tearx(B, S, 130, 13.0, 'R', 324, m, R=1.8); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 324); pen.go(B.p(S)); pen.h = B.t(350); go_dme(B, pen, S, 8.0); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen)
    labs(B, {'SPE': 'IAF', 'MAPt': ('D5.3', m)}); done(B)

    def to_spe(B):       # RWY14：左旋回で SPE、RWY32：そのまま SPE
        pen = B.dep('14', 1.0, R=1.3); pen.direct(B.p(S), 'L'); B.put('m', pen)
        pen = B.dep('32', 0.3, R=1.3); pen.go(B.p(S)); B.put('m', pen)

    def reversal(B, out, nm, inb_r, st='m'):   # SPE から out を nm、左旋回して inb_r を SPE へ戻る
        pen = B.pen(S, out); pen.go(B.rd(S, out, nm)); pen.R = 1.5
        inb_icpt(B, pen, (inb_r + 180 + 60) % 360, 'L', S, inb_r, 20); pen.go(B.p(S)); B.put(st, pen)

    B = Proc(D, A, 'SID', 'KURIS  SAPPORO REVERSAL  SAPPORO', var=V)
    pen = B.dep('14', 1.0, R=1.3); hdg_icpt(B, pen, 57, 'L', S, 103, 20); pen.go(B.p('KURIS')); B.put('m', pen)   # KURIS
    pen = B.dep('32', 1.0, R=1.3); hdg_icpt(B, pen, 57, 'R', S, 103, 20); pen.go(B.p('KURIS')); B.put('m', pen)
    to_spe(B)                                                    # SAPPORO（SPE まで）
    reversal(B, 335, 9.0, 310, 't')                              # SAPPORO REVERSAL：R335 → 左旋回 → R310 で SPE（15DME 以内）
    B.line('t', S, 'RUMOI'); B.line('t', S, 'BEEBA')
    pen = B.pen(S, 325); pen.straight(3.0); pen.R = 1.5; hdg_icpt(B, pen, 170, 'L', S, 203, 15); pen.go(B.p('MOIWA')); B.put('t', pen)
    labs(B, {'KURIS': '≥5000', 'SPE': '', 'D6 R335': ('≤6000', B.rd(S, 335, 6.0)), 'D6 R310': ('≥10000', B.rd(S, 310, 6.0)),
             'D8 R040': ('≥4000', B.rd(S, 40, 8.0)), 'RUMOI': '', 'BEEBA': '', 'MOIWA': '≥8000'}); done(B)

    B = Proc(D, A, 'SID', 'KURIS REVERSAL', var=V)
    to_spe(B); reversal(B, 325, 4.0, 305)                        # R325 を 3000FT まで → 左旋回 → R305 で SPE（10DME 以内）
    B.line('m', S, 'KURIS'); labs(B, {'SPE': '', 'D10.0 SPE': ('≥6000', B.rd(S, 103, 10.0)), 'KURIS': '≥7000'}); done(B)


# ------------------------------------------------------------------ RJCH 函館
def rjch(D):
    V = -9
    A = 'RJCH'
    H = 'HWE'
    reg(D, A, {'OSOPU': ('414913.71N', '1403652.98E'), 'CH274': ('414706.61N', '1404537.39E'), 'CH275': ('414631.34N', '1404802.35E'),
               'CH273': ('414446.88N', '1405510.13E'), 'CHIYO': ('414526.14N', '1410614.22E'), 'YAKEI': ('413636.23N', '1405958.02E'),
               'EGURO': ('414210.79N', '1410257.05E'), 'PASPI': ('414352.89N', '1405722.40E'), 'CH061': ('414431.23N', '1405516.45E'),
               'CH062': ('414505.11N', '1405325.00E'), 'CH063': ('414543.47N', '1405118.65E'), 'CH064': ('414715.83N', '1404613.75E'),
               'CH065': ('414355.52N', '1404424.07E')})

    def h_hwe(B): B.hold(H, 282, 'L', 4.0)
    def h_taxir(B): B.hold('TAXIR', 15, 'L', 4.0)

    t12 = Proc(D, A, 'APP', '', var=V).thr('12')

    def ma12(B):           # HDG117 → HWE R119 を D14 → 右旋回 HWE
        pen = B.pen(t12, 117); pen.go(B.p(H)); pen.h = B.t(119); go_dme(B, pen, H, 10.0); pen.R = 1.8; pen.direct(B.p(H), 'R'); B.put('x', pen); h_hwe(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY12', var=V)
    B.hold('PATRA', 116, 'R', 4.0); B.line('m', 'ESASI', 'KARPA', 'PATRA', 'ISARI', t12); ma12(B)
    labs(B, {'ESASI': 'IAF', 'KARPA': '', 'PATRA': 'IF 4000', 'ISARI': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY12', var=V)
    h_hwe(B); pen = tearx(B, H, 290, 13.0, 'R', 117, 'ISARI', R=1.6); pen.go(B.p('ISARI')); pen.go(t12); B.put('m', pen); ma12(B)
    labs(B, {'HWE': 'IAF 4000', 'ISARI': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY12', var=V)
    m = B.rd(H, 289, 2.2); h_hwe(B)
    pen = tearx(B, H, 274, 11.0, 'R', 109, 'AKLES', R=1.6); pen.go(B.p('AKLES')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 109); pen.go(B.p(H)); pen.h = B.t(109); go_dme(B, pen, H, 6.0); pen.R = 1.5; pen.direct(B.p(H), 'R'); B.put('x', pen)
    labs(B, {'HWE': 'IAF 4000', 'AKLES': 'FAF', 'MAPt': ('D2.2', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY30', var=V)
    m = B.rd(H, 132, 1.4); B.hold(H, 118, 'R', 4.0)
    pen = tearx(B, H, 148, 11.0, 'L', 312, 'AIRIS', R=1.6); pen.go(B.p('AIRIS')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 312); pen.straight(0.5); pen.R = 1.2; hdg_icpt(B, pen, 135, 'L', H, 180, 6); go_dme(B, pen, H, 5.0); pen.R = 1.3; pen.direct(B.p(H), 'L'); B.put('x', pen)
    labs(B, {'HWE': 'IAF 5000', 'AIRIS': 'FAF', 'MAPt': ('D1.4', m)}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY12', var=V)
    B.hold('PATRA', 116, 'R', 4.0); B.line('m', 'ESASI', 'KARPA', 'PATRA', 'OSOPU', 'CH274', 'CH275')
    pen = B.pen('CH275', 118); pen.go(B.p('CH273')); pen.R = 1.5; pen.direct(B.p('TAXIR'), 'R'); B.put('x', pen); h_taxir(B)
    labs(B, {'ESASI': 'IAF', 'PATRA': 'IF', 'OSOPU': 'FAF', 'CH275': 'MAPt', 'CH273': '', 'TAXIR': '4000'}); done(B)
    B = Proc(D, A, 'APP', 'RNP Z RWY30', var=V)
    B.hold('YAKEI', 61, 'L', 4.0); B.line('m', 'CHIYO', 'EGURO'); B.line('m', 'YAKEI', 'EGURO', 'PASPI', 'CH061', 'CH062', 'CH063')
    B.line('x', 'CH063', 'CH064', 'CH065', 'TAXIR'); h_taxir(B)
    labs(B, {'CHIYO': 'IAF', 'YAKEI': 'IAF', 'EGURO': 'IF', 'PASPI': 'FAF', 'CH063': 'MAPt', 'CH064': '', 'CH065': '', 'TAXIR': '4000'}); done(B)

    B = Proc(D, A, 'SID', 'HAKODATE REVERSAL', var=V)
    pen = B.dep('12', 0.4, R=0.8); hdg_icpt(B, pen, 239, 'R', H, 194, 10); go_dme(B, pen, H, 5.5); pen.R = 1.1; pen.direct(B.p(H), 'R'); B.put('m', pen)
    pen = B.dep('30', 0.4, R=0.8); hdg_icpt(B, pen, 149, 'L', H, 194, 10); go_dme(B, pen, H, 5.5); pen.R = 1.1; pen.direct(B.p(H), 'R'); B.put('m', pen)
    labs(B, {'HWE': '≥5000'}); done(B)


# ------------------------------------------------------------------ RJCB 帯広
def rjcb(D):
    V = -10
    A = 'RJCB'
    O = 'OBE'

    def h_obe(B, inb=161): B.hold(O, inb, 'R', 3.5)

    def ma35(B, m):              # HDG349 → 右旋回 HDG221 → OBE R176 → 右旋回 OBE
        pen = B.pen(m, 349); pen.straight(0.4); pen.R = 0.8; hdg_icpt(B, pen, 221, 'R', O, 176, 10)
        go_dme(B, pen, O, 6.0); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('x', pen); h_obe(B)

    t35 = Proc(D, A, 'APP', '', var=V).thr('35')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY35', var=V)
    h_obe(B); pen = tearx(B, O, 153, 11.0, 'R', 349, 'AIKOK', R=1.5); pen.go(B.p('AIKOK')); pen.go(t35); B.put('m', pen); ma35(B, t35)
    labs(B, {'OBE': 'IAF 3000', 'AIKOK': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY35', var=V)
    B.hold('TAIKI', 350, 'R', 4.0); B.line('m', 'TAIKI', 'KOFUK', 'AIKOK', t35); ma35(B, t35)
    labs(B, {'TAIKI': 'IAF 5000', 'KOFUK': 'IF', 'AIKOK': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY35', var=V)
    h_obe(B); pen = tearx(B, O, 153, 11.0, 'R', 354, 'BANBA', R=1.5); pen.go(B.p('BANBA')); pen.go(B.p(O)); B.put('m', pen); ma35(B, B.p(O))
    labs(B, {'OBE': 'IAF MAPt 3000', 'BANBA': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY17', var=V)
    B.hold(O, 301, 'L', 3.5); pen = tearx(B, O, 327, 11.0, 'R', 164, 'SAIRO', R=1.5); pen.go(B.p('SAIRO')); pen.go(B.p(O)); B.put('m', pen)
    pen = B.pen(O, 176); go_dme(B, pen, O, 6.0); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('x', pen)
    labs(B, {'OBE': 'IAF MAPt 3000', 'SAIRO': 'FAF'}); done(B)

    def two(B, h17, t17, h35, t35_, radial):
        P = []
        pen = B.dep('17', 1.0, R=1.2)
        if h17: hdg_icpt(B, pen, h17, t17, O, radial, 15)
        else: icpt(B, pen, O, radial, 15)
        P.append(pen)
        pen = B.dep('35', 1.0, R=1.2)
        if h35: hdg_icpt(B, pen, h35, t35_, O, radial, 15)
        else: icpt(B, pen, O, radial, 15)
        P.append(pen)
        return P

    B = Proc(D, A, 'SID', 'KUSHIRO', var=V)
    for pen in two(B, 31, 'L', 121, 'R', 76): pen.go(B.p('TCE')); B.put('m', pen)
    labs(B, {'D20.0 OBE': ('≥5000', B.rd(O, 76, 20.0)), 'TCE': ''}); done(B)
    B = Proc(D, A, 'SID', 'NODUK', var=V)
    for pen in two(B, 301, 'L', None, None, 346): pen.go(B.p('NODUK')); B.put('m', pen)
    labs(B, {'NODUK': ''}); done(B)
    B = Proc(D, A, 'SID', 'OBIHIRO Reversal', var=V)
    pen = B.dep('17', 1.0, R=1.2); pen.direct(B.rd(O, 131, 3.0), 'L'); pen.go(B.rd(O, 131, 5.0)); pen.R = 1.3; pen.direct(B.p(O), 'L'); B.put('m', pen)
    pen = B.dep('35', 1.0, R=1.2); pen.direct(B.rd(O, 40, 3.0), 'R'); pen.go(B.rd(O, 40, 5.0)); pen.R = 1.3; pen.direct(B.p(O), 'R'); B.put('m', pen)
    labs(B, {'OBE': '≥6000'}); done(B)
    B = Proc(D, A, 'SID', 'RACKO', var=V)
    for pen in two(B, None, None, 215, 'R', 170): pen.go(B.p('RACKO')); B.put('m', pen)
    labs(B, {'RACKO': ''}); done(B)
    B = Proc(D, A, 'SID', 'RUGMO', var=V)
    for pen in two(B, 355, 'L', 60, 'R', 40): pen.go(B.p('RUGMO')); B.put('m', pen)
    labs(B, {'RUGMO': ''}); done(B)


# ------------------------------------------------------------------ RJCT 十勝（自衛隊、TKT TACAN）
def rjct(D):
    V = -9
    A = 'RJCT'
    T = 'TKT'
    fill_rw(D, A)

    def h(B): B.hold('IBOSA', 220, 'R', 5.0)

    B = Proc(D, A, 'APP', 'TACAN RWY 13', var=V)
    h(B); m = B.rd(T, 299, 0.6)
    B.line('m', 'IBOSA', B.rd(T, 40, 10.0)); B.arc('m', T, 10.0, 40, 299, 'L'); B.line('m', B.rd(T, 299, 10.0), B.rd(T, 299, 4.0), m)
    pen = B.pen(m, 119); pen.straight(0.5); pen.R = 1.2; pen.direct(B.rd(T, 40, 3.0), 'L'); pen.go(B.p('IBOSA')); B.put('x', pen)
    labs(B, {'IBOSA': 'IAF 3300', 'IF': ('D10.0', B.rd(T, 299, 10.0)), 'FAF': ('D4.0', B.rd(T, 299, 4.0)), 'MAPt': ('D0.6', m)}); done(B)

    B = Proc(D, A, 'SID', 'OTOFUKE REVERSAL  HONBETSU', var=V)
    for r, tn in (('13', 'L'), ('31', 'R')):     # OTOFUKE REVERSAL：R040 に乗って 2000FT → 左旋回で R040 を TKT へ
        pen = B.dep(r, 0.3, R=0.8); pen.direct(B.rd(T, 40, 1.2), tn); pen.go(B.rd(T, 40, 3.5))
        pen.R = 0.9; pen.direct(B.p(T), 'L'); B.put('m', pen)
    for r, tn in (('13', 'L'), ('31', 'R')):     # HONBETSU：R062 で RUGMO
        pen = B.dep(r, 0.3, R=0.8); pen.direct(B.rd(T, 62, 1.5), tn); pen.go(B.p('RUGMO')); B.put('m', pen)
    B.line('t', T, 'NODUK')
    labs(B, {'TKT': '≥4000', 'RUGMO': '≥5000', 'NODUK': '≥6000'}); done(B)

    B = Proc(D, A, 'STAR', 'TOKACHI', var=V)
    B.line('m', T, 'IBOSA'); h(B); labs(B, {'TKT': '≥4000', 'IBOSA': ''}); done(B)


# ------------------------------------------------------------------ RJCK 釧路
def rjck(D):
    V = -9
    A = 'RJCK'
    T = 'TCE'
    reg(D, A, {'ANLAP': ('431236.9N', '1435944.1E')})

    def h(B): B.hold(T, 328, 'R', 3.5)

    t17 = Proc(D, A, 'APP', '', var=V).thr('17')

    def ma17(B):               # HDG168 で TCE 10DME → 左旋回 TCE
        pen = B.pen(t17, 168); go_dme(B, pen, T, 10.0); pen.R = 1.8; pen.direct(B.p(T), 'L'); B.put('x', pen); h(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY17 (CAT III)', var=V)
    h(B); pen = tear(B, T, 332, 12.0, 168, 'OLTEN'); pen.go(B.p('OLTEN')); pen.go(t17); B.put('m', pen); ma17(B)
    labs(B, {'TCE': 'IAF 3500', 'OLTEN': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY17 (CAT III)', var=V)
    # AIRAC 2026-12-24：KANPO・ONAGA を廃止して ENLOL（IAF）・ANSES（IF）。復行は CK763 → 左旋回 CK767 → LEKUP
    B.hold('ENLOL', 32, 'L', 4.0); B.line('m', 'ENLOL', 'ANLAP', 'ANSES', 'AKANN', t17)
    pen = B.pen(t17, 168); pen.go(B.p('CK763')); pen.R = 1.3; pen.direct(B.p('CK767'), 'L'); pen.go(B.p('LEKUP')); B.put('x', pen)
    B.hold('LEKUP', 277, 'R', 4.0)
    labs(B, {'ENLOL': 'IAF 4500', 'ANLAP': '', 'ANSES': 'IF 3200', 'AKANN': 'FAF', 'LEKUP': '3200'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY17', var=V)
    m = B.rd(T, 343, 1.1); h(B)
    pen = tear(B, T, 328, 12.0, 163, 'IKOKO'); pen.go(B.p('IKOKO')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 163); pen.go(B.p(T)); pen.h = B.t(163); go_dme(B, pen, T, 10.0); pen.R = 1.8; pen.direct(B.p(T), 'L'); B.put('x', pen)
    labs(B, {'TCE': 'IAF 3500', 'IKOKO': 'FAF', 'MAPt': ('D1.1', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY35', var=V)
    B.hold(T, 165, 'R', 3.5)       # この方式の待機は TCE の北側（インバウンド 165°）
    pen = tear(B, T, 165, 11.0, 360, 'IGNAM'); pen.go(B.p('IGNAM')); pen.go(B.p(T)); B.put('m', pen)   # MAPt は TCE
    pen = B.pen(T, 360); go_dme(B, pen, T, 10.0); pen.R = 1.8; pen.direct(B.p(T), 'L'); B.put('x', pen)
    labs(B, {'TCE': 'IAF MAPt 3500', 'IGNAM': 'FAF'}); done(B)

    B = Proc(D, A, 'SID', 'KUSHIRO REVERSAL', var=V)
    pen = B.dep('17', 0.5, R=0.8); pen.direct(B.rd(T, 200, 1.5), 'R'); go_dme(B, pen, T, 5.0); pen.R = 1.3; pen.direct(B.p(T), 'L'); B.put('m', pen)
    pen = B.dep('35', 0.5, R=0.8); hdg_icpt(B, pen, 155, 'L', T, 200, 6); go_dme(B, pen, T, 5.0); pen.R = 1.3; pen.direct(B.p(T), 'L'); B.put('m', pen)
    labs(B, {'TCE': '≥5000'}); done(B)


# ------------------------------------------------------------------ RJCN 中標津
def rjcn(D):
    V = -9
    A = 'RJCN'
    N = 'NSE'

    def h(B): B.hold(N, 236, 'R', 3.5)

    t08 = Proc(D, A, 'APP', '', var=V).thr('08')

    def ma08(B):
        pen = B.pen(t08, 80); pen.go(B.p(N)); pen.h = B.t(81); go_dme(B, pen, N, 5.0); pen.R = 1.5; pen.direct(B.p(N), 'R'); B.put('x', pen); h(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY08', var=V)
    h(B); pen = tear(B, N, 244, 12.0, 80, 'DATZU'); pen.go(B.p('DATZU')); pen.go(t08); B.put('m', pen); ma08(B)
    labs(B, {'NSE': 'IAF 5000', 'DATZU': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY08', var=V)
    B.hold('MASHU', 80, 'R', 5.9); B.line('m', 'MASHU', 'MEMUS', 'DATZU', t08); ma08(B)
    labs(B, {'MASHU': 'IAF', 'MEMUS': 'IF', 'DATZU': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY08', var=V)
    h(B); pen = tear(B, N, 236, 11.0, 72, 'MARUH'); pen.go(B.p('MARUH')); pen.go(B.p(N)); B.put('m', pen)
    pen = B.pen(N, 72); go_dme(B, pen, N, 5.0); pen.R = 1.5; pen.direct(B.p(N), 'R'); B.put('x', pen)
    labs(B, {'NSE': 'IAF MAPt 5000', 'MARUH': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY26', var=V)
    m = B.rd(N, 84, 0.9); B.hold(N, 91, 'R', 3.5)   # この方式の待機は NSE の西側（インバウンド 091°）
    pen = tear(B, N, 101, 11.0, 264, 'MOJAO'); pen.go(B.p('MOJAO')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 264); pen.go(B.p(N)); pen.h = B.t(264); go_dme(B, pen, N, 5.0); pen.R = 1.5; pen.direct(B.p(N), 'L'); B.put('x', pen)
    labs(B, {'NSE': 'IAF 5000', 'MOJAO': 'FAF', 'MAPt': ('D0.9', m)}); done(B)

    B = Proc(D, A, 'SID', 'MASHU  NAKASHIBETSU REVERSAL', var=V)
    pen = B.dep('08', 1.0, R=1.2); hdg_icpt(B, pen, 305, 'R', N, 260, 15); pen.go(B.p('MASHU')); B.put('m', pen)
    pen = B.dep('26', 0.5, R=1.2); icpt(B, pen, N, 260, 10); pen.go(B.p('MASHU')); B.put('m', pen)
    pen = B.dep('08', 0.3, R=1.2); icpt(B, pen, N, 81, 3); go_dme(B, pen, N, 7.0); pen.R = 1.8; pen.direct(B.p(N), 'R'); B.put('t', pen)
    pen = B.dep('26', 0.3, R=1.2); icpt(B, pen, N, 259, 3); go_dme(B, pen, N, 7.0); pen.R = 1.8; pen.direct(B.p(N), 'L'); B.put('t', pen)
    labs(B, {'MASHU': '', 'NSE': ''}); done(B)


# ------------------------------------------------------------------ RJCM 女満別
def rjcm(D):
    V = -10
    A = 'RJCM'
    T = 'TBE'
    reg(D, A, {'NEPPU': ('440209.5N', '1440132.1E'), 'PONTO': ('440238.3N', '1440834.4E')})

    def h_tbe(B): B.hold(T, 35, 'R', 3.5)
    def h_rausu(B): B.hold('RAUSU', 227, 'L', 6.0)
    def h_tsuka(B): B.hold('TSUKA', 90, 'R', 6.0)

    t18, t36 = Proc(D, A, 'APP', '', var=V).thr('18'), Proc(D, A, 'APP', '', var=V).thr('36')

    def ma18(B, m, crs=184):   # HDG184 → 左旋回 HDG002 → TBE R047 で RAUSU
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.3; pen.turn_to_hdg(B.t(2), 'L'); pen.straight(2.0)
        hdg_icpt(B, pen, 30, 'R', T, 47, 15); pen.go(B.p('RAUSU')); B.put('x', pen); h_rausu(B)

    def ma36(B, m):            # HDG006 → 左旋回 HDG225 → TBE R270 で TSUKA
        pen = B.pen(m, 6); pen.straight(2.0); pen.R = 1.3; hdg_icpt(B, pen, 225, 'L', T, 270, 20); pen.go(B.p('TSUKA')); B.put('x', pen); h_tsuka(B)

    def south(B):              # TSUKA・GINGA から D16 ARC（反時計回り）、OZORA から R186
        h_tsuka(B); B.hold('OZORA', 6, 'R', 5.0); B.hold('GINGA', 41, 'R', 6.0)
        B.line('m', 'TSUKA', B.rd(T, 270, 16.0)); B.arc('m', T, 16.0, 270, 186, 'L')
        B.line('m', 'GINGA', B.rd(T, 221, 16.0)); B.line('m', 'OZORA', 'MOHEA')

    for nm, faf, mm, ils in (('ILS or LOC RWY36', 'ROMNY', None, True), ('VOR RWY36', 'OSPOX', 0.9, False)):
        B = Proc(D, A, 'APP', nm, var=V)
        south(B); m = t36 if ils else B.rd(T, 186, mm); B.line('m', 'MOHEA', faf, m); ma36(B, m)
        labs(B, {'TSUKA': 'IAF 5000', 'GINGA': 'IAF 5000', 'OZORA': 'IAF 7000', 'MOHEA': 'IF', faf: 'FAF'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY18', var=V)
    h_rausu(B); h_tbe(B); B.line('m', 'RAUSU', T)
    pen = tear(B, T, 20, 11.0, 184, 'POSID'); pen.go(B.p('POSID')); pen.go(t18); B.put('m', pen); ma18(B, t18)
    labs(B, {'RAUSU': 'IAF 3100', 'TBE': '4000', 'POSID': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY18', var=V)
    h_rausu(B); B.hold('GINGA', 41, 'R', 6.0); B.hold('OZORA', 6, 'R', 5.0)
    B.line('m', 'GINGA', 'NEPPU'); B.line('m', 'OZORA', 'KIMUA', 'NEPPU'); B.line('m', 'NEPPU', 'PONTO'); B.line('m', 'RAUSU', 'PONTO')
    B.line('m', 'PONTO', 'TEBES', t18); ma18(B, t18)
    labs(B, {'RAUSU': 'IAF 3100', 'GINGA': 'IAF 5000', 'OZORA': 'IAF 7000', 'KIMUA': '4200', 'NEPPU': '2700', 'PONTO': 'IF', 'TEBES': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY18', var=V)
    h_rausu(B); h_tbe(B); B.line('m', 'RAUSU', T)
    pen = tear(B, T, 20, 11.0, 181, 'ABASI'); pen.go(B.p('ABASI')); pen.go(B.p(T)); B.put('m', pen)
    pen = B.pen(T, 181); pen.straight(2.0); pen.R = 1.3; pen.turn_to_hdg(B.t(2), 'L'); pen.straight(2.0)
    hdg_icpt(B, pen, 30, 'R', T, 47, 15); pen.go(B.p('RAUSU')); B.put('x', pen)
    labs(B, {'RAUSU': 'IAF 3100', 'TBE': 'MAPt', 'ABASI': 'FAF'}); done(B)

    B = Proc(D, A, 'SID', 'MEMANBETSU REVERSAL', var=V)
    pen = B.dep('18', 0.3, R=1.2); icpt(B, pen, T, 188, 3); go_dme(B, pen, T, 5.0); pen.R = 1.1; pen.direct(B.p(T), 'L'); B.put('m', pen)
    pen = B.dep('36', 0.3, R=1.2); icpt(B, pen, T, 1, 3); go_dme(B, pen, T, 5.0); pen.R = 1.1; pen.direct(B.p(T), 'R'); B.put('m', pen)
    labs(B, {'TBE': ''}); done(B)


# ------------------------------------------------------------------ RJEB 紋別
def rjeb(D):
    V = -9
    A = 'RJEB'
    M = 'MVE'
    t32 = Proc(D, A, 'APP', '', var=V).thr('32')

    B = Proc(D, A, 'APP', 'ILS or LOC RWY32', var=V)
    B.hold(M, 125, 'R', 3.5)
    pen = tear(B, M, 125, 12.0, 321, 'KOMKE'); pen.go(B.p('KOMKE')); pen.go(t32); B.put('m', pen)
    pen = B.pen(t32, 321); pen.R = 1.2; pen.direct(B.rd(M, 30, 2.0), 'R'); pen.go(B.rd(M, 30, 6.0)); pen.R = 1.5; pen.direct(B.p(M), 'R'); B.put('x', pen)
    labs(B, {'MVE': 'IAF 4000', 'KOMKE': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    B.hold(M, 8, 'R', 3.5); m = B.rd(M, 352, 1.0)
    pen = tear(B, M, 8, 11.0, 172, 'GOMAF'); pen.go(B.p('GOMAF')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 172); pen.go(B.p(M)); pen.R = 1.2; hdg_icpt(B, pen, 100, 'L', M, 80, 5); go_dme(B, pen, M, 8.0); pen.R = 1.5; pen.direct(B.p(M), 'L'); B.put('x', pen)
    labs(B, {'MVE': 'IAF 4000', 'GOMAF': 'FAF', 'MAPt': ('D1.0', m)}); done(B)
    B = Proc(D, A, 'SID', 'MONBETSU REVERSAL', var=V)
    for r, tn in (('14', 'L'), ('32', 'R')):
        pen = B.dep(r, 0.8, R=1.2); pen.turn_to_hdg(B.t(50), tn); pen.straight(3.0); pen.R = 1.5; pen.direct(B.p(M), tn); B.put('m', pen)
    B.line('t', M, 'LUBEK'); labs(B, {'MVE': '≥4000', 'LUBEK': ''}); done(B)


# ------------------------------------------------------------------ RJEC 旭川
def rjec(D):
    V = -10
    A = 'RJEC'
    W = 'AWE'
    reg(D, A, {'TOUSE': ('434401.70N', '1422536.41E')})

    def h(B): B.hold(W, 220, 'L', 3.5)

    def ma(B, m, crs):        # 右旋回 HDG085 → AWE R040 を 7.0DME → 右旋回 AWE
        pen = B.pen(m, crs); pen.straight(0.8); pen.R = 1.2; hdg_icpt(B, pen, 85, 'R', W, 40, 8)
        go_dme(B, pen, W, 7.0); pen.R = 1.8; pen.direct(B.p(W), 'R'); B.put('x', pen); h(B)

    def arc_from(B, start, rto):  # R220 の D8.6 から ARC（反時計回り）
        B.arc('m', W, 8.6, 220, rto, 'L')

    t34 = Proc(D, A, 'APP', '', var=V).thr('34')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY34', var=V)
    h(B); B.line('m', W, B.rd(W, 220, 8.6)); arc_from(B, None, 166); B.line('m', 'AOIKE', 'BOUZU', t34); ma(B, t34, 344)
    labs(B, {'AWE': 'IAF 5000', 'AOIKE': 'IF', 'BOUZU': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY34', var=V)
    B.hold('ASIBE', 40, 'L', 6.0); B.line('m', 'ASIBE', B.rd(W, 220, 8.6)); arc_from(B, None, 166); B.line('m', 'AOIKE', 'BOUZU', t34); ma(B, t34, 344)
    labs(B, {'ASIBE': 'IAF 8000', 'AOIKE': 'IF', 'BOUZU': 'FAF'}); done(B)
    rs = None
    for nm, ent in (('VOR A', 'ASIBE'), ('VOR B', 'AWE')):
        B = Proc(D, A, 'APP', nm, var=V)
        rs = rad(B, W, 'SILGA')
        if ent == 'ASIBE': B.hold('ASIBE', 40, 'L', 6.0)
        else: h(B)
        B.line('m', ent, B.rd(W, 220, 8.6)); arc_from(B, None, rs); B.line('m', 'SILGA', 'ZELBU', W); ma(B, B.p(W), 355)
        labs(B, {ent: 'IAF', 'SILGA': 'IF', 'ZELBU': 'FAF', 'AWE': 'MAPt'}); done(B)
    B = Proc(D, A, 'APP', 'VOR C', var=V)
    B.hold(W, 40, 'L', 3.5); pen = tear(B, W, 10, 9.6, 171, 'TOUSE')   # この方式の待機は AWE の南西（インバウンド 040°）; pen.go(B.p('TOUSE')); pen.go(B.p(W)); B.put('m', pen)
    pen = B.pen(W, 166); go_dme(B, pen, W, 6.2); pen.R = 1.5; pen.direct(B.p(W), 'R'); B.put('x', pen)
    labs(B, {'AWE': 'IAF MAPt 5000', 'TOUSE': 'FAF'}); done(B)

    B = Proc(D, A, 'SID', 'KAGRA  ASAHIKAWA REVERSAL', var=V)
    pen = B.dep('16', 1.5, R=1.3); pen.direct(B.p(W), 'L'); B.put('m', pen)
    pen = B.dep('34', 0.3, R=1.3); go_dme(B, pen, W, 2.3); pen.R = 1.5; pen.direct(B.p(W), 'R'); B.put('m', pen)
    B.line('m', W, 'KAGRA'); labs(B, {'AWE': '≥4000', 'KAGRA': '≥5000'}); done(B)


# ------------------------------------------------------------------ RJCW 稚内
def rjcw(D):
    V = -10
    A = 'RJCW'
    W = 'WKE'

    def h(B, inb=276): B.hold(W, inb, 'L' if inb == 276 else 'R', 3.5)   # 276°左旋回（北東側）／342°右旋回（南側）

    t08 = Proc(D, A, 'APP', '', var=V).thr('08')
    B = Proc(D, A, 'APP', 'ILS or LOC RWY08', var=V)
    h(B); pen = tear(B, W, 276, 10.0, 79, 'HIGMA'); pen.go(B.p('HIGMA')); pen.go(t08); B.put('m', pen)
    pen = B.pen(t08, 79); pen.straight(6.0); pen.R = 1.8; pen.direct(B.p(W), 'L'); B.put('x', pen)
    labs(B, {'WKE': 'IAF 3000', 'HIGMA': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY08', var=V)
    m = B.rd(W, 255, 0.8); h(B)
    pen = tear(B, W, 273, 10.0, 75, 'TALBA'); pen.go(B.p('TALBA')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 75); pen.go(B.p(W)); pen.h = B.t(75); pen.straight(6.0); pen.R = 1.8; pen.direct(B.p(W), 'L'); B.put('x', pen)
    labs(B, {'WKE': 'IAF 3000', 'TALBA': 'FAF', 'MAPt': ('D0.8', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    h(B, 342); pen = tear(B, W, 12, 11.0, 176, 'LUIBE'); pen.go(B.p('LUIBE')); pen.go(B.p(W)); B.put('m', pen)
    pen = B.pen(W, 169); go_dme(B, pen, W, 8.0); pen.R = 1.8; pen.direct(B.p(W), 'L'); B.put('x', pen)
    labs(B, {'WKE': 'IAF MAPt 3000', 'LUIBE': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY26', var=V)
    m = B.rd(W, 84, 0.4); h(B, 342)
    B.line('m', W, B.rd(W, 12, 10.0)); B.arc('m', W, 10.0, 12, rad(B, W, 'IKURA'), 'R'); B.line('m', 'IKURA', 'UNIEY', m)
    pen = B.pen(m, 264); pen.go(B.p(W)); pen.h = B.t(315); go_dme(B, pen, W, 7.0); pen.R = 1.8; pen.direct(B.p(W), 'R'); B.put('x', pen)
    labs(B, {'WKE': 'IAF 3000', 'IKURA': 'IF', 'UNIEY': 'FAF', 'MAPt': ('D0.4', m)}); done(B)

    def two(B, h08, h26, radial):
        P = []
        pen = B.dep('08', 0.6, R=0.8); hdg_icpt(B, pen, h08, 'R', W, radial, 15); P.append(pen)
        pen = B.dep('26', 0.6, R=0.8); hdg_icpt(B, pen, h26, 'L', W, radial, 15); P.append(pen)
        return P

    B = Proc(D, A, 'SID', 'PANKE', var=V)
    for pen in two(B, 220, 130, 175): pen.go(B.p('PANKE')); B.put('m', pen)
    B.line('t', 'PANKE', 'RUMOI')
    labs(B, {'D16.0 WKE': ('≤6000', B.rd(W, 175, 16.0)), 'PANKE': '', 'RUMOI': ''}); done(B)
    B = Proc(D, A, 'SID', 'RUMOI', var=V)
    for pen in two(B, 237, 147, 192): pen.go(B.p('RUMOI')); B.put('m', pen)
    labs(B, {'RUMOI': 'FL140'}); done(B)
    B = Proc(D, A, 'SID', 'WAKKANAI REVERSAL', var=V)
    pen = B.dep('08', 0.6, R=0.7); hdg_icpt(B, pen, 302, 'L', W, 347, 10); go_dme(B, pen, W, 3.5); pen.R = 0.9; pen.direct(B.p(W), 'R'); B.put('m', pen)
    pen = B.dep('26', 0.6, R=0.7); hdg_icpt(B, pen, 32, 'R', W, 347, 10); go_dme(B, pen, W, 3.5); pen.R = 0.9; pen.direct(B.p(W), 'R'); B.put('m', pen)
    labs(B, {'WKE': '≥5000'}); done(B)

    B = Proc(D, A, 'STAR', 'IKURA', var=V)
    rk = rad(B, W, 'KABTO')
    B.line('m', 'KABTO', B.rd(W, rk, 10.0)); B.arc('m', W, 10.0, rk, rad(B, W, 'IKURA'), 'L')
    B.hold('IKURA', 264, 'R', 6.0)
    labs(B, {'KABTO': '', 'D10 R120': ('≥2100', B.rd(W, 120, 10.0)), 'IKURA': '≥2000'}); done(B)


# ------------------------------------------------------------------ RJER 利尻
def rjer(D):
    V = -11
    A = 'RJER'
    R = 'RSE'

    def h(B): B.hold('ORISU', 169, 'R', 5.8)

    t25 = Proc(D, A, 'APP', '', var=V).thr('25')
    B = Proc(D, A, 'APP', 'LOC RWY25', var=V)
    h(B); B.hold('LEDAX', 309, 'R', 5.5); B.hold('ENRIT', 247, 'R', 5.3)
    B.line('m', 'ORISU', B.rd(R, 349, 12.0)); B.arc('m', R, 12.0, 349, 68, 'R')
    B.line('m', 'LEDAX', B.rd(R, 129, 12.0)); B.arc('m', R, 12.0, 129, 68, 'L')
    B.line('m', 'ENRIT', 'MILPS', t25)
    pen = B.pen(t25, 247); pen.straight(1.0); pen.R = 1.3; hdg_icpt(B, pen, 34, 'R', R, 349, 10); pen.go(B.p('ORISU')); B.put('x', pen)
    labs(B, {'ORISU': 'IAF 3000', 'LEDAX': 'IAF 8000', 'ENRIT': 'IF', 'MILPS': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    h(B); B.hold(R, 309, 'R', 4.0); m = B.rd(R, 263, 1.0)
    B.line('m', 'ORISU', B.rd(R, 349, 12.0)); B.line('m', R, B.rd(R, 349, 12.0))   # RSE（IAF）からは R349 を出て ARC へ; B.arc('m', R, 12.0, 349, rad(B, R, 'KANRO'), 'L')
    B.line('m', 'KANRO', 'RIPPU', m)
    pen = B.pen(m, 83); pen.go(B.p(R)); pen.R = 1.3; hdg_icpt(B, pen, 20, 'L', R, 349, 10); pen.go(B.p('ORISU')); B.put('x', pen)
    labs(B, {'ORISU': 'IAF 3000', 'RSE': 'IAF 8000', 'KANRO': 'IF', 'RIPPU': 'FAF', 'MAPt': ('D1.0', m)}); done(B)
    B = Proc(D, A, 'SID', 'RISHIRI REVERSAL', var=V)
    pen = B.dep('07', 0.5, R=0.8); hdg_icpt(B, pen, 20, 'L', R, 35, 8); go_dme(B, pen, R, 6.0); pen.R = 1.1; pen.direct(B.p(R), 'L'); B.put('m', pen)
    pen = B.dep('25', 0.5, R=0.8); hdg_icpt(B, pen, 80, 'R', R, 35, 8); go_dme(B, pen, R, 6.0); pen.R = 1.1; pen.direct(B.p(R), 'L'); B.put('m', pen)
    labs(B, {'RSE': '≥8000'}); done(B)


# ------------------------------------------------------------------ RJEO 奥尻
def rjeo(D):
    V = -10
    A = 'RJEO'
    O = 'ORE'

    def h(B): B.hold(O, 163, 'R', 3.5)

    def ma(B, m, crs, turn, hold=None):   # R230 を上昇 → 左旋回 ORE
        pen = B.pen(m, crs); pen.R = 0.9; pen.direct(B.rd(O, 230, 1.5), turn); pen.go(B.rd(O, 230, 5.0)); pen.R = 1.2; pen.direct(B.p(O), 'L'); B.put('x', pen)
        (hold or h)(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    mk = B.rd(O, 115, 25.0); B.hold(mk, 295, 'L', 4.0); B.line('m', mk, O); ma(B, B.p(O), 295, 'L')
    labs(B, {'MAIKA': ('IAF 5000', mk), 'ORE': 'MAPt'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY13', var=V)
    m = B.rd(O, 304, 1.4); h13 = lambda B: B.hold(O, 284, 'L', 3.5); h13(B)   # この方式の待機は ORE の東側（インバウンド 284°）
    pen = tear(B, O, 284, 9.0, 124, m); pen.go(m); B.put('m', pen); ma(B, m, 124, 'R', h13)
    labs(B, {'ORE': 'IAF 4000', 'MAPt': ('D1.4', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY31', var=V)
    m = B.rd(O, 143, 0.8); h(B)
    pen = tear(B, O, 163, 9.0, 323, m); pen.go(m); B.put('m', pen); ma(B, m, 323, 'L')
    labs(B, {'ORE': 'IAF 4000', 'MAPt': ('D0.8', m)}); done(B)
    B = Proc(D, A, 'SID', 'ESASI', var=V)
    pen = B.dep('13', 0.5, R=1.2); hdg_icpt(B, pen, 90, 'L', O, 115, 5); pen.go(B.p('ESASI')); B.put('m', pen)
    pen = B.dep('31', 1.5, R=1.3); pen.direct(B.p(O), 'L'); pen.go(B.p('ESASI')); B.put('m', pen)
    labs(B, {'ESASI': ''}); done(B)


REGION = [rjcc, rjcj, rjso, rjco, rjch, rjcb, rjct, rjck, rjcn, rjcm, rjeb, rjec, rjcw, rjer, rjeo]


def build(D):
    OUT.clear()
    for f in REGION:
        f(D)
    return OUT
