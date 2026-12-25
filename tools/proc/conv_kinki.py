# 近畿・中国・四国の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
# 位置はチャートに書かれた waypoint の座標、VOR のラジアル／DME、滑走路の末端から作る。
from convlib import Proc, dms
from geo import dest, brg, gc, Pen, intercept_course, adiff
from conv_kanto import reg, turn_icpt, go_dme, arc_to_line, fill_rw

OUT = []


def done(B):
    OUT.append(B.out())


def icpt(B, pen, nav, radial, lim=40):
    """今の針路のまま nav の radial（°M）の線に乗る"""
    x = intercept_course(pen.p, pen.h, B.p(nav), B.t(radial))
    if x and gc(pen.p, x) < lim:
        pen.pts.append(x); pen.p = x; pen.h = B.t(radial)
        return True
    return False


def hdg_icpt(B, pen, hdg, turn, nav, radial, lim=40):
    """turn の向きに hdg まで回り、nav の radial（°M、離れる向き）に乗る"""
    pen.turn_to_hdg(B.t(hdg), turn)
    return icpt(B, pen, nav, radial, lim)


def inb_icpt(B, pen, hdg, turn, nav, radial, lim=40):
    """hdg まで回って、nav の radial を nav に向かう向き（radial+180）で乗る"""
    pen.turn_to_hdg(B.t(hdg), turn)
    x = intercept_course(pen.p, pen.h, B.p(nav), B.t(radial))
    if x and gc(pen.p, x) < lim:
        pen.pts.append(x); pen.p = x; pen.h = B.t(radial + 180)
        return True
    return False


def cross(B, pen, nav, radial, mx=40):
    """今の針路のまま、nav の radial（°M）の線を越えるところまで進む"""
    from conv_kanto import xtrack
    a, c = B.p(nav), B.t(radial)
    s0 = xtrack(pen.p, a, c)
    for i in range(int(mx / 0.1)):
        q = dest(pen.p, pen.h, 0.1); pen.pts.append(q); pen.p = q
        if xtrack(q, a, c) * s0 <= 0:
            break
    return pen


def labs(B, d):
    for n, l in d.items():
        if isinstance(l, tuple):
            B.fix(n, l[0], at=l[1])
        else:
            B.fix(n, l)


def ma_direct(B, start, hdg, nm, fix, turn, R=1.5):
    pen = B.pen(start, hdg); pen.straight(nm); pen.R = R; pen.direct(B.p(fix), turn)
    return B.put('x', pen)


# ------------------------------------------------------------------ RJBB 関西
def rjbb(D):
    V = -8
    A = 'RJBB'
    K = 'KIE'
    reg(D, A, {'B6L50': ('342523.93N', '1351154.14E'), 'B4L50': ('342634.93N', '1351603.07E'), 'B4L51': ('342244.29N', '1351019.60E'),
               'B4R70': ('342742.42N', '1351520.49E'), 'B6R51': ('342429.79N', '1351256.60E'), 'B6R60': ('342009.95N', '1350630.27E'),
               'HARKY': ('342922.26N', '1351747.71E'), 'HOSTA': ('342318.20N', '1350758.47E')})

    def h_lilac(B, leg=4.0): B.hold('LILAC', 57, 'R', leg)   # VOR/ILS Y は D16.3→D22.0 KCE で 5.7NM
    def h_gates(B): B.hold('GATES', 56, 'R', 5.1)
    def h_sasvo(B): B.hold('SASVO', 95, 'R', 4.0)
    def h_mayah(B): B.hold('MAYAH', 99, 'R', 4.0)
    def h_berry(B): B.hold('BERRY', 59, 'R', 4.0)

    def ma_lilac_l(B, m, nm=0.6):      # 左旋回で LILAC へ直行（06L）
        ma_direct(B, m, 59, nm, 'LILAC', 'L', 1.4); h_lilac(B)

    def ma_r286(B, m, hdg, turn):      # 右旋回、KIE R286 で LILAC（24R）
        pen = B.pen(m, hdg); pen.straight(0.5); pen.R = 1.2; pen.direct(B.p(K), turn if gc(B.p(m), B.p(K)) > 3 else None); B.put('x', pen)
        B.line('x', K, 'LILAC'); h_lilac(B, 5.7)

    def ma_sasvo(B, m):                # 06R の RNP/ILS：AMBER・B6R62・B6R63・MAIKO・SASVO
        pen = B.pen(m, 59); pen.go(B.p('AMBER')); B.put('x', pen)
        B.line('x', 'AMBER', 'B6R62', 'B6R63', 'MAIKO', 'SASVO'); h_sasvo(B)

    def ma_gates(B, m):                # 24L の RNP/ILS Z：B4L51・TOMOH・GATES
        B.line('x', m, 'B4L51', 'TOMOH', 'GATES'); h_gates(B)

    def east(B, last):                 # MAYAH → ONEGU → OSNIT → BB452 → OPARU (→ AMBER)
        h_mayah(B); B.line('m', 'MAYAH', 'ONEGU', 'OSNIT', 'BB452', *last)

    # ---- RNP
    B = Proc(D, A, 'APP', 'RNP RWY06L', var=V)
    h_berry(B)
    B.line('m', 'BERRY', 'MIBIB'); B.line('m', 'ATVID', 'MIBIB'); B.line('m', 'AVDOX', 'MIBIB')
    B.line('m', 'MIBIB', 'NITAD', 'B6L50'); ma_lilac_l(B, 'B6L50')
    labs(B, {'BERRY': 'IAF 4000', 'ATVID': 'IAF 4000', 'AVDOX': 'IAF 4000', 'MIBIB': 'IF', 'NITAD': 'FAF 1300', 'B6L50': 'MAPt', 'LILAC': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY24L', var=V)
    east(B, ['OPARU', 'AMBER', 'ATLOT', 'B4L50']); ma_gates(B, 'B4L50')
    labs(B, {'MAYAH': 'IAF 4000', 'ONEGU': '', 'OSNIT': '2600', 'BB452': '2000', 'OPARU': '1600', 'AMBER': 'IF', 'ATLOT': 'FAF 1200', 'B4L50': 'MAPt', 'B4L51': '', 'TOMOH': '', 'GATES': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY24R', var=V)
    east(B, ['OPARU', 'BEGES', 'B4R70']); ma_direct(B, 'B4R70', 239, 0.8, 'LILAC', 'R', 1.5); h_lilac(B)
    labs(B, {'MAYAH': 'IAF 4000', 'ONEGU': '', 'OSNIT': '', 'BB452': '', 'OPARU': 'IF', 'BEGES': 'FAF', 'B4R70': 'MAPt', 'LILAC': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP Y RWY06R', var=V)
    B.line('m', 'AVDOX', 'LETGA', 'B6R60', 'B6R51'); ma_sasvo(B, 'B6R51')
    labs(B, {'AVDOX': 'IF 4000', 'LETGA': 'FAF 3000', 'B6R60': '', 'B6R51': 'MAPt', 'AMBER': '', 'B6R62': '', 'B6R63': '', 'MAIKO': '', 'SASVO': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY06R', var=V)
    h_berry(B)
    B.line('m', 'BERRY', 'MIBIB'); B.line('m', 'ATVID', 'MIBIB', 'OTBON', 'ELPIK', 'B6R51'); ma_sasvo(B, 'B6R51')
    labs(B, {'BERRY': 'IAF 4000', 'ATVID': 'IAF 4000', 'MIBIB': '', 'OTBON': 'IF', 'ELPIK': 'FAF 1300', 'B6R51': 'MAPt', 'AMBER': '', 'MAIKO': '', 'SASVO': '4000'}); done(B)

    # ---- VOR
    B = Proc(D, A, 'APP', 'VOR RWY06L', var=V)
    h_gates(B); m = B.rd(K, 247, 1.2)
    B.line('m', 'GATES', 'GOLIA', 'HATCH', 'HOSTA', m)
    pen = B.pen(m, 67); pen.straight(0.5); pen.R = 1.5; hdg_icpt(B, pen, 241, 'L', K, 286); pen.go(B.p('LILAC')); B.put('x', pen); h_lilac(B, 5.7)
    labs(B, {'GATES': 'IAF 4000', 'GOLIA': '', 'HATCH': 'IF', 'HOSTA': 'FAF', 'MAPt': ('D1.2', m), 'LILAC': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY24R', var=V)
    h_mayah(B); m = B.rd(K, 57, 2.2); soomy = B.rd(K, 57, 10.9)
    B.arc('m', K, 10.9, 7, 57, 'R'); B.line('m', soomy, 'HARKY', m)
    ma_r286(B, m, 237, 'R')
    labs(B, {'MAYAH': 'IAF 4000', 'SOOMY': ('IF 1700', soomy), 'HARKY': 'FAF', 'MAPt': ('D2.2', m), 'LILAC': '3000'}); done(B)

    # ---- ILS (CAT II)
    t06L, t06R, t24L, t24R = B.thr('06L'), B.thr('06R'), B.thr('24L'), B.thr('24R')

    B = Proc(D, A, 'APP', 'ILS X or LOC X RWY06R (CAT II)', var=V)
    h_gates(B); B.hold('AGSUP', 59, 'R', 7.5)   # D17.5→D25.0 IKD
    B.line('m', 'GATES', 'AGSUP', 'JANDY', t06R)
    pen = B.pen(t06R, 59); go_dme(B, pen, K, 5.4); pen.R = 1.5; hdg_icpt(B, pen, 347, 'L', 'KCE', 167)
    # KCE R167 を北へ、YOE R279 に乗って MAIKO・SASVO
    x = intercept_course(pen.p, pen.h, B.p('MAIKO'), B.t(99))
    if x: pen.pts.append(x); pen.p = x
    pen.R = 1.5; pen.direct(B.p('MAIKO'), 'L'); B.put('x', pen); B.line('x', 'MAIKO', 'SASVO'); h_sasvo(B)
    labs(B, {'GATES': 'IAF 4000', 'AGSUP': 'IF 4000', 'JANDY': 'FAF 4000', 'MAIKO': '', 'SASVO': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY06L (CAT II)', var=V)
    h_gates(B); B.hold('BERRY', 59, 'R', 7.9)   # D17.1→D25.0 IKJ
    j = intercept_course(B.p('GATES'), B.t(42), t06L, B.t(239))
    B.line('m', 'GATES', j, 'BERRY', 'BOLAL', t06L)
    pen = B.pen(t06L, 59); pen.straight(0.8); pen.R = 1.5; hdg_icpt(B, pen, 241, 'L', K, 286); pen.go(B.p('LILAC')); B.put('x', pen); h_lilac(B, 5.7)
    labs(B, {'GATES': 'IAF 4000', 'BERRY': 'IF 4000', 'BOLAL': 'FAF 4000', 'LILAC': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY06R (CAT II)', var=V)
    B.line('m', 'AVDOX', 'ZOHRA', t06R); ma_sasvo(B, t06R)
    labs(B, {'AVDOX': 'IF 4000', 'ZOHRA': 'FAF 3000', 'AMBER': '', 'B6R62': '', 'B6R63': '', 'MAIKO': '', 'SASVO': '4000'}); done(B)

    def arc_loc(B, thr):       # MAYAH から D10.9 KIE ARC を右回りに、ローカライザーと交わるまで
        h_mayah(B)
        r = arc_to_line(B, 'm', K, 10.9, 7, 'R', thr, 59)
        return B.rd(K, r, 10.9)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY24L (CAT II)', var=V)
    q = arc_loc(B, t24L); B.line('m', q, 'AMEZY', t24L)
    pen = B.pen(t24L, 238); go_dme(B, pen, K, 3.3); pen.R = 1.2; hdg_icpt(B, pen, 250, 'R', K, 237)
    pen.go(B.p('TOMOH')); B.put('x', pen); B.line('x', 'TOMOH', 'GATES'); h_gates(B)
    labs(B, {'MAYAH': 'IAF 4000', 'QUARZ': ('IF 1700', q), 'AMEZY': 'FAF 1200', 'TOMOH': '', 'GATES': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY24R (CAT II', var=V)
    q = arc_loc(B, t24R); B.line('m', q, 'BEBIL', t24R); ma_r286(B, t24R, 239, 'R')
    labs(B, {'MAYAH': 'IAF 4000', 'BRASS': ('IF', q), 'BEBIL': 'FAF', 'LILAC': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY06L (CAT II)', var=V)
    h_berry(B)
    B.line('m', 'BERRY', 'MIBIB'); B.line('m', 'ATVID', 'MIBIB'); B.line('m', 'AVDOX', 'MIBIB')
    B.line('m', 'MIBIB', 'OGABA', t06L); ma_lilac_l(B, t06L, 0.5)
    labs(B, {'BERRY': 'IAF 4000', 'ATVID': 'IAF 4000', 'AVDOX': 'IAF 4000', 'MIBIB': 'IF', 'OGABA': 'FAF 1300', 'LILAC': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY06R (CAT II)', var=V)
    h_berry(B)
    B.line('m', 'BERRY', 'MIBIB'); B.line('m', 'ATVID', 'MIBIB', 'OTBON', t06R); ma_sasvo(B, t06R)
    labs(B, {'BERRY': 'IAF 4000', 'ATVID': 'IAF 4000', 'MIBIB': '', 'OTBON': 'IF', 'MAIKO': '', 'SASVO': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY24L (CAT II', var=V)
    east(B, ['OPARU', 'AMBER', t24L]); ma_gates(B, t24L)
    labs(B, {'MAYAH': 'IAF 4000', 'ONEGU': '', 'OSNIT': '', 'BB452': '', 'OPARU': '', 'AMBER': 'IF', 'B4L51': '', 'TOMOH': '', 'GATES': '4000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY24R (CAT II)', var=V)
    east(B, ['OPARU', 'BEBIL', t24R]); ma_direct(B, t24R, 239, 0.8, 'LILAC', 'R', 1.5); h_lilac(B)
    labs(B, {'MAYAH': 'IAF 4000', 'ONEGU': '', 'OSNIT': '', 'BB452': '', 'OPARU': 'IF', 'BEBIL': 'FAF', 'LILAC': '3000'}); done(B)

    # ---- SID
    def dep_r(B, rid, hdg, turn, nm=0.8, R=1.3):
        pen = B.dep(rid, nm, R=R); pen.turn_to_hdg(B.t(hdg), turn); return pen

    B = Proc(D, A, 'SID', 'FERRY', var=V)
    j = intercept_course(B.p(K), B.t(346), B.p('MAIKO'), B.t(99))
    for rid, hd, tn, nm in (('06R', 270, 'L', 1.3), ('06L', 270, 'L', 0.8), ('24R', 31, 'R', 0.8), ('24L', 31, 'R', 1.3)):
        pen = dep_r(B, rid, hd, tn, nm)
        icpt(B, pen, K, 346); pen.go(j); B.put('m', pen)
    B.line('m', j, 'MAIKO')
    # OLIVE / KAGAWA トランジション
    B.line('t', 'MAIKO', 'AVLEX')
    r0 = (brg(B.p('KCE'), B.p('AVLEX')) - V) % 360; r1 = (brg(B.p('KCE'), B.p('OLIVE')) - V) % 360
    B.arc('t', 'KCE', 39.1, r0, r1, 'R'); B.line('t', 'AVLEX', 'KTE')
    labs(B, {'MAIKO': '', 'AVLEX': '', 'OLIVE': '', 'KTE': ''}); done(B)

    B = Proc(D, A, 'SID', 'MAIKO', var=V)
    j = intercept_course(B.p(K), B.t(334), B.p('MAIKO'), B.t(99))
    pen = B.dep('06R', 0.3); pen.h = B.t(54); go_dme(B, pen, K, 4.4); pen.R = 1.5; inb_icpt(B, pen, 347, 'L', 'KCE', 167)
    x = intercept_course(pen.p, pen.h, B.p('MAIKO'), B.t(99))
    if x: pen.pts.append(x); pen.p = x
    pen.direct(B.p('MAIKO'), 'L'); B.put('m', pen)
    pen = dep_r(B, '06L', 289, 'L'); icpt(B, pen, K, 334); pen.go(j); B.put('m', pen)
    pen = dep_r(B, '24R', 19, 'R'); icpt(B, pen, K, 334); pen.go(j); B.put('m', pen)
    pen = B.dep('24L', 0.3); pen.h = B.t(244); go_dme(B, pen, K, 5.6); pen.R = 1.5; inb_icpt(B, pen, 41, 'R', 'KCE', 221)
    icpt(B, pen, K, 334); pen.go(j); B.put('m', pen)
    B.line('m', j, 'MAIKO'); labs(B, {'MAIKO': '≥5000'}); done(B)

    B = Proc(D, A, 'SID', 'TOMOH', var=V)
    for rid, tn, nm in (('06R', 'L', 1.3), ('06L', 'L', 0.8), ('24R', 'R', 0.8), ('24L', 'R', 1.3)):
        pen = dep_r(B, rid, 270, tn, nm); icpt(B, pen, 'KCE', 215); pen.go(B.p('TOMOH')); B.put('m', pen)
    # TOMOH FOUR（06R：KCE R167 を D6.8 まで、24L：KIE 5.6DME から）
    pen = B.dep('06R', 0.3); pen.h = B.t(54); go_dme(B, pen, K, 4.4); pen.R = 1.5; inb_icpt(B, pen, 347, 'L', 'KCE', 167)
    go_dme(B, pen, 'KCE', 6.8); hdg_icpt(B, pen, 270, 'L', 'KCE', 215); pen.go(B.p('TOMOH')); B.put('t', pen)
    pen = B.dep('24L', 0.3); pen.h = B.t(244); go_dme(B, pen, K, 5.6); hdg_icpt(B, pen, 270, 'R', 'KCE', 215); pen.go(B.p('TOMOH')); B.put('t', pen)
    labs(B, {'TOMOH': '≥4000'}); done(B)

    # ---- STAR
    B = Proc(D, A, 'STAR', 'SASVO', var=V)
    B.line('m', 'SASVO', 'MAIKO', 'MAYAH'); labs(B, {'SASVO': '', 'MAIKO': '', 'MAYAH': '≥4000'}); done(B)
    B = Proc(D, A, 'STAR', 'TOKUSHIMA', var=V)
    B.line('m', 'TSC', 'GATES'); h_gates(B); labs(B, {'TSC': '', 'GATES': '≥4000'}); done(B)


# ------------------------------------------------------------------ RJOO 大阪（伊丹）
def rjoo(D):
    V = -8
    A = 'RJOO'
    I = 'ITE'

    def h_izumi(B): B.hold('IZUMI', 49, 'R', 6.4)    # D12.6→D19.0 YOE
    def h_ikoma(B): B.hold('IKOMA', 321, 'R', 4.7)   # D17.3→D22.0 ITE

    def ma(B, m):     # HDG321 で ITE の 1.0DME 手前まで → 左旋回 HDG145 → ITE R184 で IZUMI
        pen = B.pen(m, 321); pen.go(B.rd(I, 141, 1.0)); pen.R = 1.3; hdg_icpt(B, pen, 145, 'L', I, 184)
        pen.go(B.p('IZUMI')); B.put('x', pen); h_izumi(B)

    t = Proc(D, A, 'APP', '', var=V).thr('32L')
    for nm, faf in (('ILS RWY32L', 'MIDOH'), ('LOC RWY32L', 'NATEN')):
        B = Proc(D, A, 'APP', nm, var=V)
        h_ikoma(B); B.line('m', 'IKOMA', faf, t); ma(B, t)
        labs(B, {'IKOMA': 'IF 3500', faf: 'FAF', 'IZUMI': ''}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(I, 141, 4.4); h_ikoma(B); B.line('m', 'IKOMA', 'KYUHO', m); ma(B, m)
    labs(B, {'IKOMA': 'IF', 'KYUHO': 'FAF', 'MAPt': ('D4.4', m), 'IZUMI': ''}); done(B)

    def r101(B, rid, st='m'):
        """離陸して左旋回、ITE R101 に乗る"""
        if rid.startswith('32'):     # 4NM 以内で左に回り込み、滑走路の南側を南東へ → 14 と合流
            pen = B.dep(rid, 0.8, R=1.2); pen.turn_to_hdg(B.t(140), 'L')
            pen.straight(2.6); pen.R = 1.0; pen.turn_to_hdg(B.t(40), 'L')
        else:
            pen = B.dep(rid, 0.3, R=1.0); pen.turn_to_hdg(B.t(40), 'L')
        icpt(B, pen, I, 101, 20)
        return pen

    B = Proc(D, A, 'SID', 'ASUKA  PANAS', var=V)
    for rid in ('32L', '14R'):
        pen = r101(B, rid); pen.go(B.p('PANAS')); B.put('m', pen)
    B.line('m', 'PANAS', 'ASUKA'); labs(B, {'PANAS': '', 'ASUKA': ''}); done(B)

    B = Proc(D, A, 'SID', 'EAST REVERSAL', var=V)
    for rid in ('32L', '14R'):
        pen = r101(B, rid); go_dme(B, pen, I, 8.0); pen.R = 1.8; pen.direct(B.p(I), 'L'); B.put('m', pen)
    labs(B, {'ITE': ''}); done(B)

    B = Proc(D, A, 'SID', 'MINAC', var=V)
    for rid in ('32L', '14R'):
        pen = r101(B, rid); icpt(B, pen, 'KCE', 77, 40); pen.go(B.p('MINAC')); B.put('m', pen)
    B.line('t', 'MINAC', 'YOKKA', 'KCC'); labs(B, {'MINAC': '', 'YOKKA': '', 'KCC': ''}); done(B)

    def r201(B, rid):
        if rid.startswith('32'):
            pen = B.dep(rid, 1.5, R=1.3); pen.turn_to_hdg(B.t(160), 'L')
        else:
            pen = B.dep(rid, 0.8, R=1.3); pen.turn_to_hdg(B.t(230), 'R')
        icpt(B, pen, I, 201, 20)
        return pen

    B = Proc(D, A, 'SID', 'IZUMI', var=V)
    for rid in ('32L', '14R'):
        if rid == '14R':   # HDG230 で YODOH の手前で R201 に乗る（チャートは縮尺外）→ YODOH へ
            pen = B.dep(rid, 0.8, R=1.3); pen.turn_to_hdg(B.t(230), 'R')
        else:
            pen = r201(B, rid)
        pen.go(B.p('YODOH')); B.put('m', pen)
    pen = B.pen('YODOH', 201); pen.R = 1.5; pen.turn_to_hdg(B.t(115), 'L')
    icpt(B, pen, I, 184, 30); pen.go(B.p('IZUMI')); B.put('m', pen)
    labs(B, {'YODOH': '', 'IZUMI': ''}); done(B)

    B = Proc(D, A, 'SID', 'DANSU', var=V)
    for rid in ('32L', '14R'):
        if rid == '14R':
            pen = B.dep(rid, 0.8, R=1.3); pen.turn_to_hdg(B.t(230), 'R')
        else:
            pen = r201(B, rid)
        cross(B, pen, 'YOE', 301); pen.R = 1.5; pen.turn_to_hdg(B.t(270), 'R')
        icpt(B, pen, 'YOE', 291, 20); pen.go(B.p('DANSU')); B.put('m', pen)
    # トランジション
    B.line('t', 'DANSU', 'SUMAR')
    x = intercept_course(B.p('SUMAR'), brg(B.p('SUMAR'), B.p('KTE')) - 5, B.p('KTE'), B.t(57))
    B.line('t', 'SUMAR', B.rd(I, 260, 43.1), 'KTE')
    B.line('t', 'DANSU', 'ASAGI', 'TOZAN')
    x = intercept_course(B.p('DANSU'), B.t(291), B.p('BUMER'), B.t(131))
    B.line('t', 'DANSU', x or 'BUMER', 'BUMER')
    labs(B, {'DANSU': '', 'SUMAR': '≥9000', 'KTE': '', 'ASAGI': '', 'TOZAN': '', 'BUMER': ''}); done(B)

    B = Proc(D, A, 'STAR', 'IZUMI C  AGPUK C', var=V)
    r0 = (brg(B.p(I), B.p('IZUMI')) - V) % 360
    B.arc('m', I, 21.9, r0, 141, 'L'); B.line('m', B.rd(I, 141, 21.9), 'IKOMA')
    x = intercept_course(B.p('AGPUK'), B.t(293), B.p(I), B.t(141))
    B.line('m', 'AGPUK', x, 'IKOMA'); h_ikoma(B); h_izumi(B)
    labs(B, {'IZUMI': '', 'AGPUK': '≥9000', 'IKOMA': '≥3500'}); done(B)


# ------------------------------------------------------------------ RJBE 神戸
def rjbe(D):
    V = -8
    A = 'RJBE'

    def h_sioji(B): B.hold('SIOJI', 92, 'L', 5.8)
    def h_tracy(B): B.hold('TRACY', 131, 'L', 4.0)

    def via274(B, pen, end, st):
        """右旋回で YOE R274 を西へ、KIE R333 に乗り、KCE R27x に乗って end へ"""
        pen.R = 1.3; pen.turn_to_hdg(B.t(274), 'R')
        x = intercept_course(pen.p, pen.h, B.p('YOE'), B.t(274))
        icpt(B, pen, 'KIE', 333, 15)
        x = intercept_course(pen.p, pen.h, B.p('KCE'), B.t(273))
        if x: pen.pts.append(x); pen.p = x; pen.h = B.t(273)
        pen.go(B.p(end)); B.put(st, pen)

    t = Proc(D, A, 'APP', '', var=V).thr('09')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY09', var=V)
    h_sioji(B); B.line('m', 'SIOJI', 'PEGDO', t)
    pen = B.pen(t, 92); pen.straight(1.2); via274(B, pen, 'SIOJI', 'x')
    labs(B, {'SIOJI': 'IF 3000', 'PEGDO': 'FAF 3000'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY09', var=V)
    h_sioji(B); B.line('m', 'SIOJI', 'PEGDO', t)
    pen = B.pen(t, 93); pen.straight(1.8); pen.R = 1.3; pen.direct(B.p('TARUP'), 'R'); B.put('x', pen)
    B.line('x', 'TARUP', 'LEMET', 'MUKRI', 'TRACY'); h_tracy(B)
    labs(B, {'SIOJI': 'IF 3000', 'PEGDO': 'FAF 3000', 'TARUP': '', 'LEMET': '3000', 'MUKRI': '', 'TRACY': '3000'}); done(B)

    B = Proc(D, A, 'SID', 'KOBE', var=V)
    pen = B.dep('09', 0.8); via274(B, pen, 'MAIKO', 'm')
    pen = B.dep('27', 0.5); icpt(B, pen, 'KCE', 272, 5); pen.go(B.p('MAIKO')); B.put('m', pen)
    labs(B, {'MAIKO': ''}); done(B)

    B = Proc(D, A, 'SID', 'TRANSITION', var=V)
    B.line('m', 'MAIKO', 'KAWAT'); B.line('t', 'KAWAT', 'OYE'); B.line('t', 'KAWAT', 'KTE')
    rk = (brg(B.p('KCE'), B.p('KAWAT')) - V) % 360
    rx = arc_to_line(B, 't', 'KCE', 33.3, rk, 'R', 'YME', 35)
    B.line('t', B.rd('KCE', rx, 33.3), 'YME')
    labs(B, {'MAIKO': '', 'KAWAT': '≥7000', 'OYE': '', 'KTE': '', 'OMBIP': '', 'YME': ''}); done(B)

    B = Proc(D, A, 'STAR', 'OMBIP  KAGAWA', var=V)
    ro = (brg(B.p('KCE'), B.p('OMBIP')) - V) % 360
    B.arc('m', 'KCE', 33.3, ro, 283, 'L'); B.line('m', B.rd('KCE', 283, 33.3), 'TRACY')
    x = intercept_course(B.p('KTE'), B.t(54), B.p('KCE'), B.t(283)); B.line('m', 'KTE', x, 'TRACY')
    x = intercept_course(B.p('TRACY'), B.t(131), B.p('KCE'), B.t(273)); B.line('m', 'TRACY', x, 'SIOJI'); h_sioji(B); B.hold('TRACY', 131, 'L', 4.8)   # D26.2→D31.0 KIE
    labs(B, {'OMBIP': '', 'KTE': '', 'TRACY': '', 'SIOJI': '3000'}); done(B)


# ------------------------------------------------------------------ RJOY 八尾
def rjoy(D):
    V = -7
    A = 'RJOY'
    Y = 'YOE'
    B = Proc(D, A, 'APP', 'VOR B', var=V)
    B.hold('IZUMI', 49, 'R', 6.4)
    m = B.p(Y); B.line('m', 'IZUMI', 'OLNOK', m)
    pen = B.pen(m, 49); go_dme(B, pen, Y, 2.0); pen.R = 1.3; hdg_icpt(B, pen, 184, 'L', Y, 229); pen.go(B.p('IZUMI')); B.put('x', pen)
    labs(B, {'IZUMI': 'IF 4200', 'OLNOK': 'FAF', 'YOE': 'MAPt'}); done(B)

    def turn_out(B, rid, R=1.0):
        right = rid in ('09', '13', '27')
        pen = B.dep(rid, 0.6, R=R)
        return pen, ('R' if right else 'L')

    B = Proc(D, A, 'SID', 'ASUKA', var=V)
    d7 = B.rd(Y, 281, 7.1)
    for rid in ('27', '09', '31', '13'):
        pen, tn = turn_out(B, rid); pen.direct(B.rd(Y, 281, 3.5), tn); pen.go(d7); B.put('m', pen)
    pen = B.pen(d7, 281); pen.R = 1.5; inb_icpt(B, pen, 60, 'R', 'KCE', 86); B.put('m', pen)
    x = pen.p; B.line('m', x, 'ASUKA'); B.line('t', 'ASUKA', 'KCC')
    labs(B, {'D7.1': ('', d7), 'ASUKA': '≥9000', 'KCC': ''}); done(B)

    B = Proc(D, A, 'SID', 'IZUMI', var=V)
    for rid in ('27', '09', '31', '13'):
        pen, _ = turn_out(B, rid)   # 27/31 は左旋回で南へ、09/13 は右に回り込んで西へ → R229
        tn = 'R' if rid in ('09', '13') else 'L'
        hdg_icpt(B, pen, 270 if tn == 'R' else 180, tn, Y, 229, 8); pen.go(B.p('IZUMI')); B.put('m', pen)
    labs(B, {'IZUMI': ''}); done(B)


# ------------------------------------------------------------------ RJOE 明野（CAT H）
def rjoe(D):
    V = -8
    A = 'RJOE'
    T = 'AKT'
    fill_rw(D, A)

    def h_hisai(B): B.hold('HISAI', 141, 'R', 2.1)   # D11.9→D14.0 AKT
    def h_asama(B): B.hold('ASAMA', 286, 'R', 2.0)   # D11.0→D13.0 AKT

    def to_hisai(B, m, hdg, turn):
        pen = B.pen(m, hdg); pen.straight(0.3); pen.R = 0.6; pen.turn_to_hdg(B.t(321), turn)
        icpt(B, pen, T, 321, 5); pen.go(B.p('HISAI')); B.put('x', pen); h_hisai(B)

    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    m = B.rd(T, 92, 0.5)
    pen = B.tear(T, 105, 4.0, 'L', 272, 'AKAPU', R=0.8); pen.go(B.p('AKAPU')); pen.go(m); B.put('m', pen)
    to_hisai(B, m, 272, 'R')
    labs(B, {'AKT': 'IAF 3000', 'AKAPU': 'FAF', 'MAPt': ('D0.5', m), 'HISAI': '2500'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN RWY13', var=V)
    m = B.rd(T, 321, 1.0)
    h_hisai(B); B.line('m', 'HISAI', 'OGILA', 'BITEP', m); to_hisai(B, m, 141, 'L')
    labs(B, {'HISAI': 'IAF 2500', 'OGILA': 'IF', 'BITEP': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'APP', 'TACAN RWY31', var=V)
    m = B.rd(T, 106, 0.5)
    h_asama(B); B.line('m', 'ASAMA', 'IGDAT', 'SEMKI', m)
    pen = B.pen(m, 286); pen.straight(0.3); pen.R = 0.6; pen.turn_to_hdg(B.t(106), 'R'); icpt(B, pen, T, 106, 5)
    pen.go(B.p('ASAMA')); B.put('x', pen)
    labs(B, {'ASAMA': 'IAF 2500', 'IGDAT': 'IF', 'SEMKI': 'FAF', 'MAPt': ('D0.5', m)}); done(B)

    def out(B, rid, radial):
        pen = B.dep(rid, 0.4, R=0.6)
        pen.turn_to_hdg(B.t(radial + (-30 if rid == '31' else 30) if False else radial), 'L' if rid == '13' else 'R')
        icpt(B, pen, T, radial, 8)
        return pen

    B = Proc(D, A, 'SID', 'AKENO REVERSAL', var=V)
    pen = B.dep('13', 0.4, R=0.6); pen.turn_to_hdg(B.t(80), 'L'); icpt(B, pen, T, 106, 8); go_dme(B, pen, T, 5.0); pen.R = 1.0; pen.direct(B.p(T), 'L'); B.put('m', pen)
    pen = B.dep('31', 0.4, R=0.6); pen.turn_to_hdg(B.t(350), 'R'); icpt(B, pen, T, 321, 8); go_dme(B, pen, T, 5.0); pen.R = 1.0; pen.direct(B.p(T), 'R'); B.put('m', pen)
    B.line('t', T, 'TRIKE'); labs(B, {'AKT': '', 'TRIKE': ''}); done(B)

    B = Proc(D, A, 'SID', 'HISAI', var=V)
    pen = B.dep('13', 0.4, R=0.6); pen.turn_to_hdg(B.t(290), 'L'); icpt(B, pen, T, 321, 8); pen.go(B.p('HISAI')); B.put('m', pen)
    pen = B.dep('31', 0.4, R=0.6); pen.turn_to_hdg(B.t(350), 'R'); icpt(B, pen, T, 321, 8); pen.go(B.p('HISAI')); B.put('m', pen)
    labs(B, {'HISAI': ''}); done(B)

    B = Proc(D, A, 'SID', 'KOWA', var=V)
    pen = B.dep('13', 0.4, R=0.6); pen.turn_to_hdg(B.t(30), 'L'); icpt(B, pen, T, 61, 8); pen.go(B.p('XMT')); B.put('m', pen)
    pen = B.dep('31', 0.4, R=0.6); pen.turn_to_hdg(B.t(90), 'R'); icpt(B, pen, T, 61, 8); pen.go(B.p('XMT')); B.put('m', pen)
    labs(B, {'XMT': ''}); done(B)

    B = Proc(D, A, 'STAR', '', var=V)
    anrox = B.rd(T, 70, 16.0)
    B.line('m', 'TRIKE', anrox); B.arc('m', T, 16.0, 70, 106, 'R'); B.line('m', B.rd(T, 106, 16.0), 'ASAMA')
    B.line('t', 'ASAMA', T, 'HISAI')   # STAR チャートに待機経路の記載なし
    labs(B, {'TRIKE': '', 'ANROX': ('', anrox), 'ASAMA': '≥2500', 'AKT': '≥2800', 'HISAI': '≥2500'}); done(B)


# ------------------------------------------------------------------ RJBD 南紀白浜
def rjbd(D):
    V = -8
    A = 'RJBD'
    N = 'NKE'

    def h(B): B.hold(N, 305, 'L', 4.0)

    def ma(B, m, crs, dme, turn):
        pen = B.pen(m, crs); go_dme(B, pen, N, dme); pen.R = 1.2; pen.direct(B.p(N), turn); B.put('x', pen); h(B)

    B = Proc(D, A, 'APP', 'LOC RWY15', var=V)
    h(B); pen = B.tear(N, 305, 7.0, 'R', 146, 'ENGEZ', R=1.3); pen.go(B.p('ENGEZ')); t = B.thr('15'); pen.go(t); B.put('m', pen)
    ma(B, t, 146, 3.0, 'R'); labs(B, {'NKE': 'IAF 4000', 'ENGEZ': 'FAF 1621'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY15', var=V)
    m = B.rd(N, 319, 1.5)
    h(B); pen = B.tear(N, 319, 8.0, 'R', 139, 'HAYAH', R=1.3); pen.go(B.p('HAYAH')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 139); pen.go(B.p(N)); pen.h = B.t(159); go_dme(B, pen, N, 3.0); pen.R = 1.2; pen.direct(B.p(N), 'R'); B.put('x', pen)
    labs(B, {'NKE': 'IAF 4000', 'HAYAH': 'FAF 1621', 'MAPt': ('D1.5', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(N, 190, 1.0)
    B.hold(N, 207, 'R', 4.0); pen = B.tear(N, 207, 10.0, 'L', 10, 'SANDN', R=1.3); pen.go(B.p('SANDN')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 10); pen.go(B.p(N)); pen.h = B.t(10); go_dme(B, pen, N, 3.0); pen.R = 1.2; pen.direct(B.p(N), 'L'); B.put('x', pen)
    labs(B, {'NKE': 'IAF 4000', 'SANDN': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'NANKI', var=V)
    pen = B.dep('15', 0.3, R=1.3); pen.h = B.t(163); go_dme(B, pen, N, 4.0); pen.direct(B.p(N), 'R'); B.put('m', pen)
    pen = B.dep('33', 2.0, R=1.3); pen.direct(B.p(N), 'L'); B.put('m', pen)
    labs(B, {'NKE': '≥4000'}); done(B)


# ------------------------------------------------------------------ RJBT 但馬
def rjbt(D):
    V = -8
    A = 'RJBT'
    reg(D, A, {'BT150': ('351245.22N', '1344556.72E'), 'BT151': ('351644.97N', '1344619.46E'), 'YABOO': ('352145.15N', '1344638.59E'),
               'BT152': ('352602.68N', '1344655.04E'), 'BT153': ('352732.73N', '1344700.80E'), 'BT154': ('352938.80N', '1344708.87E'),
               'BT155': ('353404.99N', '1344725.92E'), 'BT156': ('352129.30N', '1345245.02E'), 'BT157': ('351629.14N', '1345225.50E'),
               'BT950': ('353805.34N', '1345129.94E'), 'BT951': ('354135.44N', '1345143.61E'), 'BT952': ('354145.27N', '1344755.48E'),
               'AMARB': ('353815.16N', '1344741.98E'), 'BT953': ('353623.88N', '1344734.83E'), 'BT954': ('353335.79N', '1344724.05E'),
               'BT955': ('353205.74N', '1344718.28E'), 'BT956': ('352723.58N', '1344700.21E'),
               'BT159': ('351308.7N', '1344551.1E'), 'BT160': ('352142.2N', '1345238.0E'), 'BT161': ('351548.7N', '1345208.8E')})

    def h(B): B.hold('OLSOP', 106, 'R', 3.0)

    B = Proc(D, A, 'APP', 'RNP RWY01', var=V)
    h(B); B.line('m', 'ASAGI', 'FOSTA', 'BT150', 'BT151', 'YABOO', 'BT152', 'BT153', 'BT154'); B.line('m', 'OLSOP', 'BT156', 'BT157', 'BT151')
    pen = B.pen('BT154', 11); pen.go(B.p('BT155')); pen.R = 1.2; pen.direct(B.p('OLSOP'), 'R'); B.put('x', pen)
    labs(B, {'ASAGI': 'IAF 7000', 'FOSTA': '7000', 'BT150': '4700', 'BT151': 'IF', 'YABOO': 'FAF 3400', 'BT154': 'MAPt', 'BT155': '', 'OLSOP': 'IAF 5000', 'BT156': '', 'BT157': ''}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY19', var=V)
    h(B); B.line('m', 'ASAGI', 'FOSTA', 'OLSOP'); B.line('m', 'OLSOP', 'BT950', 'BT951', 'BT952', 'AMARB', 'BT953', 'BT954', 'BT955')
    pen = B.pen('BT955', 191); pen.go(B.p('BT956')); pen.R = 1.2; pen.direct(B.p('OLSOP'), 'L'); B.put('x', pen)
    labs(B, {'ASAGI': 'IAF 7000', 'OLSOP': 'IAF 5000', 'BT950': '', 'BT951': '', 'BT952': 'IF', 'AMARB': 'FAF', 'BT955': 'MAPt', 'BT956': ''}); done(B)

    B = Proc(D, A, 'APP', 'LOC RWY01', var=V)
    t = B.thr('01')
    h(B); B.line('m', 'ASAGI', 'FOSTA', 'BT159', 'TAKDA', 'SHRAK', t); B.line('m', 'OLSOP', 'BT160', 'BT161', 'TAKDA')
    pen = B.pen(t, 12); pen.straight(1.5); pen.R = 1.2; pen.direct(B.p('OLSOP'), 'R'); B.put('x', pen)
    labs(B, {'ASAGI': 'IAF 7000', 'TAKDA': 'IF', 'SHRAK': 'FAF', 'OLSOP': 'IAF 5000'}); done(B)

    B = Proc(D, A, 'SID', 'MIYAZU', var=V)
    pen = B.dep('01', 2.0, R=1.3); pen.turn_to_hdg(B.t(150), 'R'); inb_icpt(B, pen, 150, 'R', 'YME', 285); pen.go(B.p('YME')); B.put('m', pen)
    pen = B.dep('19', 2.0, R=1.3); pen.turn_to_hdg(B.t(60), 'L'); inb_icpt(B, pen, 60, 'L', 'YME', 285); pen.go(B.p('YME')); B.put('m', pen)
    labs(B, {'YME': ''}); done(B)


# ------------------------------------------------------------------ RJOR 鳥取
def rjor(D):
    V = -8
    A = 'RJOR'
    T = 'TRE'

    def h(B): B.hold(T, 275, 'R', 3.5)

    def ma(B, m, ils=False):
        pen = B.pen(m, 101 if ils else 109)
        if ils: pen.straight(1.0)      # HDG101 で 600FT まで
        else: pen.go(B.p(T))           # TRE へ直行
        pen.R = 1.0; hdg_icpt(B, pen, 0, 'L', T, 30, 5)   # 東側から R030 に乗る
        go_dme(B, pen, T, 9.0); pen.R = 1.2; pen.direct(B.p(T), 'L'); B.put('x', pen); h(B)

    B = Proc(D, A, 'APP', 'VOR RWY10', var=V)
    m = B.rd(T, 289, 1.6)
    h(B); pen = B.tear(T, 305, 10.0, 'L', 109, 'PEARS', R=1.3); pen.go(B.p('PEARS')); pen.go(m); B.put('m', pen); ma(B, m)
    labs(B, {'TRE': 'IAF 6000', 'PEARS': 'FAF 2002', 'MAPt': ('D1.6', m)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC RWY10', var=V)
    t = B.thr('10'); faf = 'NASSY' if 'NASSY' in D['NAV']['F'] else None
    h(B); pen = B.tear(T, 298, 10.0, 'L', 101, t, R=1.3)
    if faf: pen.go(B.p(faf))
    pen.go(t); B.put('m', pen); ma(B, t, True)
    labs(B, dict({'TRE': 'IAF 6000'}, **({faf: 'FAF'} if faf else {}))); done(B)

    def r030(B, rid):
        if rid == '10':
            pen = B.dep('10', 0.6, R=1.2); pen.turn_to_hdg(B.t(345), 'L')
        else:
            pen = B.dep('28', 0.6, R=1.2); pen.turn_to_hdg(B.t(75), 'R')
        icpt(B, pen, T, 30, 8); go_dme(B, pen, T, 13.0)
        return pen

    B = Proc(D, A, 'SID', 'AYABE  TOTTORI REVERSAL', var=V)
    for rid in ('10', '28'):
        pen = r030(B, rid); B.put('m', pen)
    d13 = B.rd(T, 30, 13.0)
    pen = B.pen(d13, 30); pen.R = 1.5; inb_icpt(B, pen, 110, 'R', 'YME', 300, 60); pen.go(B.p('YME')); B.put('m', pen)
    pen = B.pen(d13, 30); pen.R = 1.5; pen.direct(B.p(T), 'L'); B.put('t', pen)
    labs(B, {'D13.0': ('', d13), 'YME': '', 'TRE': ''}); done(B)

    B = Proc(D, A, 'SID', 'MIYAZU RNAV', var=V)
    pen = B.dep('10', 1.0, R=1.2); pen.direct(B.p('OR001'), 'L'); B.put('m', pen)
    pen = B.dep('28', 1.0, R=1.2); pen.direct(B.p('OR001'), 'R'); B.put('m', pen)
    B.line('m', 'OR001', 'MARUB'); labs(B, {'OR001': '', 'MARUB': ''}); done(B)


# ------------------------------------------------------------------ RJOH 美保
def rjoh(D):
    V = -8
    A = 'RJOH'
    Y, J = 'YGE', 'JET'

    def h_yge(B, inb=61): B.hold(Y, inb, 'R', 3.5)

    def ma25(B, m):     # 左 HDG031 → YGE R076 → 左旋回 YGE 直行
        pen = B.pen(m, 251); pen.straight(0.6); pen.R = 1.3; hdg_icpt(B, pen, 31, 'L', Y, 76, 10)
        go_dme(B, pen, Y, 6.0); pen.R = 1.5; pen.direct(B.p(Y), 'L'); B.put('x', pen); h_yge(B)

    t = Proc(D, A, 'APP', '', var=V).thr('25')
    B = Proc(D, A, 'APP', 'ILS X or LOC X RWY25', var=V)
    B.hold('SEKYY', 228, 'R', 6.1); B.hold('GAINA', 251, 'R', 6.0)   # D15.9→D22.0 YGE
    r = arc_to_line(B, 'm', Y, 15.9, 48, 'R', t, 71); B.line('m', B.rd(Y, r, 15.9), 'GAINA', 'YUMII', t); ma25(B, t)
    labs(B, {'SEKYY': 'IAF 5400', 'GAINA': 'IF 4000', 'YUMII': 'FAF 1962'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY25', var=V)
    h_yge(B); pen = B.tear(Y, 57, 10.0, 'R', 251, t, R=1.5); pen.go(B.p('YUMII')); pen.go(t); B.put('m', pen); ma25(B, t)
    labs(B, {'YGE': 'IAF 3000', 'YUMII': 'FAF 1962'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY25', var=V)
    B.hold('DAIEI', 277, 'R', 5.2); B.hold('ATMIK', 291, 'R', 5.2); B.hold('GAINA', 251, 'R', 6.0)   # D21.8→D27.0 YGE
    B.arc('m', Y, 21.8, 111, 97, 'L')
    r = arc_to_line(B, 'm', Y, 21.8, 97, 'L', t, 71); B.line('m', B.rd(Y, r, 21.8), 'GAINA', 'YUMII', t); ma25(B, t)
    labs(B, {'DAIEI': 'IAF 6000', 'ATMIK': 'IAF 8000', 'GAINA': 'IF 4000', 'YUMII': 'FAF 1962'}); done(B)

    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    B.hold('MINAT', 261, 'R', 5.0); m = B.rd(J, 107, 9.0)   # D17.0→D22.0 JET
    B.arc('m', J, 17.0, 81, 107, 'R'); B.line('m', B.rd(J, 107, 17.0), B.rd(J, 107, 12.0), m)
    pen = B.pen(m, 287); pen.straight(0.5); pen.R = 1.3; hdg_icpt(B, pen, 36, 'L', J, 81, 20); pen.go(B.p('MINAT')); B.put('x', pen)
    labs(B, {'MINAT': 'IAF 4000', 'IF': ('D17.0', B.rd(J, 107, 17.0)), 'FAF': ('D12.0', B.rd(J, 107, 12.0)), 'MAPt': ('D9.0', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY07', var=V)
    h_yge(B, 238); m = B.rd(Y, 251, 1.7)
    pen = B.tear(Y, 238, 12.0, 'L', 71, 'CUPIE', R=1.5); pen.go(B.p('CUPIE')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 71); pen.go(B.p(Y)); pen.h = B.t(71); pen.straight(3.0); pen.R = 1.5; pen.direct(B.p(Y), 'L'); B.put('x', pen)
    labs(B, {'YGE': 'IAF 4000', 'CUPIE': 'FAF 1853', 'MAPt': ('D1.7', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY25', var=V)
    h_yge(B); pen = B.tear(Y, 61, 10.0, 'R', 256, 'KOREI', R=1.5); pen.go(B.p('KOREI')); pen.go(B.p(Y)); B.put('m', pen); ma25(B, B.p(Y))
    labs(B, {'YGE': 'IAF 3000', 'KOREI': 'FAF 1766'}); done(B)

    # ---- SID
    def d07(B, nm=2.0): return B.dep('07', nm, R=1.3)
    def d25(B, nm=1.0): return B.dep('25', nm, R=1.3)

    B = Proc(D, A, 'SID', 'DOZEN', var=V)
    pen = d07(B, 0.8); pen.R = 1.0; hdg_icpt(B, pen, 322, 'L', Y, 7, 15); pen.go(B.p('DOZEN')); B.put('m', pen)
    pen = d25(B); pen.direct(B.rd(Y, 7, 6.0), 'L'); pen.go(B.p('DOZEN')); B.put('m', pen)
    labs(B, {'DOZEN': ''}); done(B)

    B = Proc(D, A, 'SID', 'INABA', var=V)
    pen = d07(B); hdg_icpt(B, pen, 20, 'L', Y, 60, 20); pen.go(B.p('INABA')); B.put('m', pen)
    pen = d25(B); hdg_icpt(B, pen, 15, 'L', Y, 60, 20); pen.go(B.p('INABA')); B.put('m', pen)
    B.line('t', 'INABA', 'TRE', 'TOZAN'); B.line('t', 'INABA', 'YME')
    labs(B, {'INABA': '', 'TRE': '', 'TOZAN': '', 'YME': ''}); done(B)

    B = Proc(D, A, 'SID', 'MIHO', var=V)
    for f in (d07, d25):
        pen = f(B); hdg_icpt(B, pen, 26, 'L', J, 71, 25); go_dme(B, pen, J, 23.0); pen.R = 2.5; pen.direct(B.p(J), 'L'); B.put('m', pen)
    labs(B, {'JET': '', 'D23.0': ('', B.rd(J, 71, 23.0))}); done(B)

    B = Proc(D, A, 'SID', 'SOUTH', var=V)
    pen = B.dep('07', 1.0, R=1.3); hdg_icpt(B, pen, 220, 'R', Y, 175, 20); pen.go(B.p('NIIMI')); B.put('m', pen)
    pen = d25(B); hdg_icpt(B, pen, 130, 'L', Y, 175, 20); pen.go(B.p('NIIMI')); B.put('m', pen)
    rn = (brg(B.p(Y), B.p('NIIMI')) - V) % 360; rr = gc(B.p(Y), B.p('NIIMI'))
    B.arc('t', Y, rr, rn, 218, 'R'); B.line('t', B.rd(Y, 218, rr), 'MIYOS')
    labs(B, {'NIIMI': '', 'MIYOS': ''}); done(B)

    B = Proc(D, A, 'SID', 'YONAGO', var=V)
    pen = d07(B); hdg_icpt(B, pen, 20, 'L', Y, 60, 20); go_dme(B, pen, Y, 18.0); pen.R = 2.0; pen.direct(B.p(Y), 'L'); B.put('m', pen)
    pen = d25(B); hdg_icpt(B, pen, 15, 'L', Y, 60, 20); go_dme(B, pen, Y, 18.0); B.put('m', pen)   # 25 は HDG015 → R060（D18.0 以降は 07 と同じ）
    labs(B, {'YGE': '', 'D18.0': ('', B.rd(Y, 60, 18.0))}); done(B)


# ------------------------------------------------------------------ RJOC 出雲
def rjoc(D):
    V = -9
    A = 'RJOC'
    X = 'XZE'
    fill_rw(D, A)

    def h(B): B.hold(X, 56, 'L', 3.5)

    def ma(B, m, crs=247):
        pen = B.pen(m, crs); pen.straight(2.0); pen.R = 1.3; pen.direct(B.p(X), 'R'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('25')
    B = Proc(D, A, 'APP', 'LOC Z RWY25', var=V)
    B.hold('NAKAU', 247, 'R', 5.8); B.line('m', 'NAKAU', 'LAFCA', t); ma(B, t)
    labs(B, {'NAKAU': 'IF 4000', 'LAFCA': 'FAF 1751', 'XZE': '3000'}); done(B)
    B = Proc(D, A, 'APP', 'LOC Y RWY25', var=V)
    h(B); pen = B.tear(X, 53, 10.0, 'R', 247, t, R=1.5); pen.go(B.p('LAFCA')); pen.go(t); B.put('m', pen); ma(B, t)
    labs(B, {'XZE': 'IAF 3000', 'LAFCA': 'FAF 1751'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY25', var=V)
    h(B); pen = B.tear(X, 53, 10.0, 'R', 250, X, R=1.5); pen.go(B.p('SIJMI')); pen.go(B.p(X)); B.put('m', pen)
    pen = B.pen(X, 250); pen.straight(2.5); pen.R = 1.3; pen.direct(B.p(X), 'R'); B.put('x', pen)
    labs(B, {'XZE': 'IAF 3000', 'SIJMI': 'FAF'}); done(B)

    B = Proc(D, A, 'SID', 'DOZEN', var=V)
    d20 = B.rd(X, 33, 20.0)      # XZE R033 を D20.0 まで、そこから OIE R213 で DOZEN
    pen = B.dep('07', 0.8, R=1.3); hdg_icpt(B, pen, 350, 'L', X, 33, 10); pen.go(d20); B.put('m', pen)
    pen = B.dep('25', 2.0, R=1.3); hdg_icpt(B, pen, 78, 'R', X, 33, 10); pen.go(d20); B.put('m', pen)
    B.line('m', d20, 'DOZEN'); labs(B, {'D20.0': ('', d20), 'DOZEN': ''}); done(B)

    B = Proc(D, A, 'SID', 'IZUMO', var=V)
    pen = B.dep('07', 0.8, R=1.3); hdg_icpt(B, pen, 350, 'L', X, 33, 10); go_dme(B, pen, X, 6.0); pen.R = 1.5; pen.direct(B.p(X), 'L'); B.put('m', pen)
    pen = B.dep('25', 2.0, R=1.3); hdg_icpt(B, pen, 275, 'R', X, 261, 10); go_dme(B, pen, X, 10.5); pen.R = 1.5; pen.direct(B.p(X), 'R'); B.put('m', pen)
    labs(B, {'XZE': '≥7000'}); done(B)


# ------------------------------------------------------------------ RJNO 隠岐
def rjno(D):
    V = -9
    A = 'RJNO'
    O = 'OIE'

    def h(B): B.hold(O, 232, 'L', 3.5)   # LOC チャート：OIE の北東、インバウンド 232 左旋回

    def ma(B, m):
        pen = B.pen(m, 75); pen.straight(1.5); pen.R = 1.2; pen.direct(B.p(O), 'R'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('08')
    B = Proc(D, A, 'APP', 'LOC Z RWY08', var=V)
    h(B); pen = B.tear(O, 232, 7.5, 'R', 75, t, R=1.3); pen.go(B.p('LOSOC')); pen.go(t); B.put('m', pen); ma(B, t)
    labs(B, {'OIE': 'IAF 4000', 'LOSOC': 'FAF 1543'}); done(B)
    B = Proc(D, A, 'APP', 'LOC Y RWY08', var=V)
    r = arc_to_line(B, 'm', O, 9.4, 213, 'R', t, 255); B.line('m', B.rd(O, r, 9.4), 'ASAJI', 'LOSOC', t); ma(B, t)
    labs(B, {'DOZEN': 'IAF 4000', 'ASAJI': 'IF 2000', 'LOSOC': 'FAF 1543'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY26', var=V)
    B.hold(O, 68, 'L', 3.5)   # VOR26：OIE の南西、インバウンド 068 左旋回
    pen = B.tear(O, 98, 7.5, 'L', 252, O, R=1.3); pen.go(B.p('FUSSE')); pen.go(B.p(O)); B.put('m', pen)
    pen = B.pen(O, 252); pen.straight(2.5); pen.R = 1.2; pen.direct(B.p(O), 'L'); B.put('x', pen)
    labs(B, {'OIE': 'IAF 4000', 'FUSSE': 'FAF 1718'}); done(B)

    B = Proc(D, A, 'SID', 'DOZEN', var=V)
    pen = B.dep('08', 0.4, R=0.9); hdg_icpt(B, pen, 258, 'R', O, 213, 10); pen.go(B.p('DOZEN')); B.put('m', pen)
    pen = B.dep('26', 0.4, R=0.9); hdg_icpt(B, pen, 168, 'L', O, 213, 10); pen.go(B.p('DOZEN')); B.put('m', pen)
    labs(B, {'DOZEN': ''}); done(B)


# ------------------------------------------------------------------ RJOW 石見
def rjow(D):
    V = -8
    A = 'RJOW'
    I = 'IME'

    def h(B): B.hold('BLUES', 217, 'R', 5.0)   # D13.0→D18.0 IME

    def ma(B, m, crs, turn):
        pen = B.pen(m, crs); pen.straight(0.8); pen.R = 1.3; pen.direct(B.rd(I, 37, 4.0), turn); pen.go(B.p('BLUES')); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('11')
    B = Proc(D, A, 'APP', 'ILS or LOC RWY11', var=V)
    h(B); B.arc('m', I, 13.0, 37, 294, 'L'); B.line('m', 'KADAD', 'TOGIL', t); ma(B, t, 113, 'L')
    labs(B, {'BLUES': 'IAF 4000', 'KADAD': 'IF', 'TOGIL': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    m = B.rd(I, 37, 1.4); h(B); B.line('m', 'BLUES', 'TELOB', m); ma(B, m, 217, 'R')
    labs(B, {'BLUES': 'IF 4000', 'TELOB': 'FAF', 'MAPt': ('D1.4', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY11', var=V)
    h(B); B.arc('m', I, 13.0, 37, 294, 'L'); f = B.rd(I, 294, 5.0); B.line('m', B.rd(I, 294, 13.0), f, I); ma(B, B.p(I), 114, 'L')
    labs(B, {'BLUES': 'IAF 4000', 'FAF': ('D5.0', f)}); done(B)

    B = Proc(D, A, 'SID', 'SAMBA', var=V)
    pen = B.dep('11', 1.5, R=1.3); pen.turn_to_hdg(B.t(352), 'L'); icpt(B, pen, I, 37, 15); pen.go(B.p('SAMBA')); B.put('m', pen)
    pen = B.dep('29', 1.5, R=1.3); pen.turn_to_hdg(B.t(82), 'R'); icpt(B, pen, I, 37, 15); pen.go(B.p('SAMBA')); B.put('m', pen)
    B.line('t', 'SAMBA', 'XZE'); labs(B, {'SAMBA': '≥7000', 'XZE': ''}); done(B)


# ------------------------------------------------------------------ RJOB 岡山
def rjob(D):
    V = -8
    A = 'RJOB'
    O = 'OYE'
    reg(D, A, {'INOOK': ('342852.5N', '1333718.7E'), 'SARUU': ('343549.3N', '1333711.9E'), 'OB791': ('343945.7N', '1333951.1E')})

    def h(B): B.hold(O, 268, 'R', 3.5)

    def ma07(B, m, crs=67):
        pen = B.pen(m, crs); go_dme(B, pen, O, 5.0); pen.R = 1.3; pen.direct(B.p(O), 'L'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('07')
    B = Proc(D, A, 'APP', 'ILS Y RWY07', var=V)
    B.hold('INOOK', 43, 'R', 5.5); B.line('m', 'INOOK', 'SARUU', 'OB791', 'ASIMO', t); ma07(B, t)
    labs(B, {'INOOK': 'IAF', 'SARUU': '5000', 'OB791': 'IF 3200', 'ASIMO': 'FAF'}); done(B)
    for nm in ('ILS Z RWY07', 'LOC RWY07'):
        B = Proc(D, A, 'APP', nm, var=V)
        h(B); pen = B.tear(O, 268, 7.5, 'L', 67, t, R=1.3); pen.go(B.p('URAJA')); pen.go(t); B.put('m', pen); ma07(B, t)
        labs(B, {'OYE': 'IAF 4000', 'URAJA': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY07', var=V)
    h(B); pen = B.tear(O, 258, 7.5, 'L', 56, O, R=1.3); pen.go(B.p('AKAOH')); pen.go(B.p(O)); B.put('m', pen); ma07(B, B.p(O), 56)
    labs(B, {'OYE': 'IAF 4000', 'AKAOH': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY25', var=V)
    B.hold(O, 55, 'L', 3.5); m = B.rd(O, 72, 1.9)
    pen = B.tear(O, 55, 10.5, 'R', 252, O, R=1.3); pen.go(B.p('AONII')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 252); pen.go(B.p(O)); pen.h = B.t(252); go_dme(B, pen, O, 5.0); pen.R = 1.3; pen.direct(B.p(O), 'R'); B.put('x', pen)
    labs(B, {'OYE': 'IAF 4000', 'AONII': 'FAF 2445', 'MAPt': ('D1.9', m)}); done(B)

    def d25(B):
        pen = B.dep('25', 1.5, R=1.3); hdg_icpt(B, pen, 200, 'L', O, 226, 8); go_dme(B, pen, O, 6.0); pen.R = 1.5; pen.direct(B.p(O), 'L'); return pen

    B = Proc(D, A, 'SID', 'CHIZU', var=V)
    pen = B.dep('07', 0.5); icpt(B, pen, O, 71, 3); pen.go(B.p('CHIZU')); B.put('m', pen)
    pen = d25(B); B.put('m', pen); B.line('m', O, 'CHIZU'); labs(B, {'CHIZU': '', 'OYE': '≥5000'}); done(B)
    B = Proc(D, A, 'SID', 'KIBI', var=V)
    pen = B.dep('07', 0.5); icpt(B, pen, O, 71, 3); go_dme(B, pen, O, 9.0); pen.R = 1.8; pen.direct(B.p(O), 'R'); B.put('m', pen)
    pen = d25(B); B.put('m', pen); labs(B, {'OYE': '≥5000'}); done(B)
    B = Proc(D, A, 'SID', 'MIYAZU TRANSITION', var=V)
    B.line('t', 'CHIZU', 'YME'); labs(B, {'CHIZU': '', 'YME': ''}); done(B)


# ------------------------------------------------------------------ RJOA 広島
def rjoa(D):
    V = -8
    A = 'RJOA'
    H = 'HGE'
    bingo = None

    def h_bingo(B): B.hold(B.p('BINGO'), 285, 'L', 5.3)   # D12.7→D18.0 HGE、アウトバウンドは南側

    def ma10(B, m):
        pen = B.pen(m, 98); pen.straight(1.0); icpt(B, pen, H, 105, 5); pen.go(B.p('BINGO')); B.put('x', pen); h_bingo(B)

    t = Proc(D, A, 'APP', '', var=V).thr('10')
    B = Proc(D, A, 'APP', 'ILS Z or LOC RWY10 (CAT III)', var=V)
    B.hold('MISEN', 98, 'R', 5.9); B.line('m', 'MISEN', 'MACKY', t); ma10(B, t)   # D13.1→D19.0 IHG
    labs(B, {'MISEN': 'IF', 'MACKY': 'FAF', 'BINGO': ('3300', B.p('BINGO'))}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY10', var=V)
    m = B.rd(H, 280, 1.3)
    B.hold(H, 249, 'R', 4.0); pen = B.tear(H, 263, 10.5, 'R', 100, H, R=1.5); pen.go(B.p('MANJU')); pen.go(m); B.put('m', pen); ma10(B, m)
    labs(B, {'HGE': 'IAF', 'MANJU': 'FAF', 'MAPt': ('D1.3', m), 'BINGO': ('3300', B.p('BINGO'))}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY28', var=V)
    m = B.rd(H, 92, 1.3)
    B.hold(H, 76, 'L', 4.0); pen = B.tear(H, 76, 10.5, 'R', 272, H, R=1.5); pen.go(B.p('VELLA')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 272); pen.straight(3.0); pen.R = 1.5; hdg_icpt(B, pen, 60, 'L', H, 105, 15); pen.go(B.p('BINGO')); B.put('x', pen); h_bingo(B)
    labs(B, {'HGE': 'IAF', 'VELLA': 'FAF', 'MAPt': ('D1.3', m), 'BINGO': ('3300', B.p('BINGO'))}); done(B)

    B = Proc(D, A, 'SID', 'HONGO', var=V)
    pen = B.dep('10', 0.3, R=1.5); go_dme(B, pen, H, 4.6); pen.direct(B.p(H), 'L'); B.put('m', pen)
    pen = B.dep('28', 0.3, R=1.5); pen.h = B.t(271); go_dme(B, pen, H, 5.0); pen.direct(B.p(H), 'R'); B.put('m', pen)
    labs(B, {'HGE': '≥5000'}); done(B)

    B = Proc(D, A, 'STAR', 'HONGO', var=V)
    rm = (brg(B.p(H), B.p('MISEN')) - V) % 360
    B.line('m', H, B.rd(H, 249, 14.0)); B.arc('m', H, 14.0, 249, rm, 'R')
    labs(B, {'HGE': '', 'MISEN': ''}); done(B)


# ------------------------------------------------------------------ RJOI 岩国（米軍式のチャート）
def rjoi(D):
    V = -8
    A = 'RJOI'
    M = 'MYE'

    def ma02(B, t):
        pen = B.pen(t, 15); pen.straight(2.5); pen.R = 1.5; pen.direct(B.p(M), 'R'); B.put('x', pen); B.hold(M, 324, 'R', 4.0)   # MYE の南東、インバウンド 324 右旋回

    t2, t20 = Proc(D, A, 'APP', '', var=V).thr('02'), Proc(D, A, 'APP', '', var=V).thr('20')
    B = Proc(D, A, 'APP', 'ILS or LOC RWY02', var=V)
    B.racetrack('m', 'MUTHA', 194, 'R', nm=4.0, inb_mag=14)   # 東側で折り返す
    B.line('m', 'MUTHA', 'MOOOE', 'BUCKI', 'TAMER', t2)
    B.line('t', 'IWT', B.rd('IWT', 169, 10.0), 'MUTHA'); B.line('t', M, 'MUTHA')
    ma02(B, t2)
    labs(B, {'MUTHA': 'IF/IAF 3300', 'MOOOE': '', 'BUCKI': '', 'TAMER': '', 'MYE': '6000', 'IWT': ''}); done(B)

    B = Proc(D, A, 'APP', 'RNAV (GPS) RWY02', var=V)
    B.hold('PPOPS', 15, 'R', 4.0); B.line('m', 'PPOPS', 'TAZZZ', 'STYNE', 'ORLFD', t2); ma02(B, t2)
    labs(B, {'PPOPS': 'IF/IAF 3200', 'TAZZZ': 'FAF', 'STYNE': '', 'ORLFD': '', 'MYE': '6000'}); done(B)

    B = Proc(D, A, 'APP', 'RNAV (RNP) Z RWY20', var=V)
    B.hold('LOBRY', 270, 'L', 4.0); B.hold('IPMER', 9, 'L', 4.0)
    B.line('m', 'LOBRY', 'GURTA'); B.line('m', 'IPMER', 'GURTA')
    B.line('m', 'GURTA', 'WK001')
    B.line('m', 'WK001', 'WK002', 'SAGPA', 'WK003', 'WK004', t20); B.line('x', t20, 'PPOPS'); B.hold('PPOPS', 15, 'R', 4.0)
    labs(B, {'LOBRY': 'IAF 4300', 'IPMER': 'IAF 4100', 'GURTA': 'IF 3300', 'WK001': '', 'WK002': '', 'SAGPA': 'FAF 1900', 'WK003': '', 'WK004': '', 'PPOPS': '3700'}); done(B)

    B = Proc(D, A, 'SID', 'MATSUYAMA SOUTHEAST', var=V)
    pen = B.dep('02', 1.2, R=1.0); pen.direct(B.p(M), 'R'); B.put('m', pen)
    pen = B.dep('20', 2.5, R=1.0); pen.direct(B.p(M), 'L'); B.put('m', pen)
    kre = B.rd(M, 115, 52.4); B.line('t', M, 'MALTA'); B.line('t', M, kre)
    labs(B, {'MYE': '6000', 'MALTA': 'FL150', 'KRE': ('FL150', kre)}); done(B)


# ------------------------------------------------------------------ RJOZ 小月
def rjoz(D):
    V = -8
    A = 'RJOZ'
    O = 'OCT'
    fill_rw(D, A)
    B = Proc(D, A, 'APP', 'TACAN RWY35', var=V)
    B.hold('UGILA', 262, 'R', 4.0); m = B.rd(O, 153, 0.9)
    rb = (brg(B.p(O), B.p('BODOB')) - V) % 360
    B.arc('m', O, 10.0, 82, rb, 'R'); B.line('m', 'BODOB', 'IDVON', m)
    pen = B.pen(m, 333); pen.straight(0.5); pen.R = 1.2; pen.direct(B.rd(O, 82, 3.0), 'R'); pen.go(B.p('UGILA')); B.put('x', pen)
    labs(B, {'UGILA': 'IAF 4000', 'BODOB': 'IF', 'IDVON': 'FAF 1652', 'MAPt': ('D0.9', m)}); done(B)

    B = Proc(D, A, 'SID', 'OZUKI', var=V)
    pen = B.dep('17', 0.3, R=1.2); icpt(B, pen, O, 166, 3); go_dme(B, pen, O, 3.0); inb_icpt(B, pen, 330, 'R', O, 223, 10)
    pen.go(B.p(O)); pen.h = B.t(43); go_dme(B, pen, O, 4.0); pen.R = 1.5; pen.direct(B.p(O), 'R'); B.put('m', pen)
    x = intercept_course(B.p(O), B.t(173), B.p('DGC'), B.t(82)); B.line('t', O, x, 'DGC')
    x = intercept_course(B.p(O), B.t(173), B.p('IWT'), B.t(263)); B.line('t', O, x, 'IWT')
    labs(B, {'OCT': '', 'DGC': '', 'IWT': ''}); done(B)


# ------------------------------------------------------------------ RJOF 防府
def rjof(D):
    V = -8
    A = 'RJOF'
    F = 'FMT'
    fill_rw(D, A)
    B = Proc(D, A, 'APP', 'TACAN', var=V)
    B.hold('NANYO', 276, 'R', 5.0); m = B.rd(F, 112, 1.0)   # D10.0→D15.0 FMT
    ri = (brg(B.p(F), B.p('ISGIB')) - V) % 360
    B.arc('m', F, 10.0, 96, ri, 'R'); B.line('m', 'ISGIB', 'VETOS', m)
    pen = B.pen(m, 292); pen.straight(0.5); pen.R = 1.2; pen.direct(B.rd(F, 96, 3.0), 'L'); pen.go(B.p('NANYO')); B.put('x', pen)
    labs(B, {'NANYO': 'IAF 4000', 'ISGIB': 'IF', 'VETOS': 'FAF 1700'}); done(B)

    # SID は2枚とも名前が空（HOFU REVERSAL と KUGA）なので、1つにまとめる
    B = Proc(D, A, 'SID', '', var=V)
    pen = B.dep('12', 1.5, R=1.2); pen.direct(B.p(F), 'R'); B.put('m', pen)
    pen = B.dep('30', 1.5, R=1.2); pen.direct(B.p(F), 'L'); B.put('m', pen)
    pen = B.dep('12', 1.2, R=1.2); pen.turn_to_hdg(B.t(60), 'L'); icpt(B, pen, F, 93, 10); pen.go(B.p('IWT')); B.put('t', pen)
    pen = B.dep('30', 1.5, R=1.2); pen.turn_to_hdg(B.t(63), 'L'); icpt(B, pen, F, 93, 10); pen.go(B.p('IWT')); B.put('t', pen)
    labs(B, {'FMT': '≥5000', 'IWT': ''}); done(B)


# ------------------------------------------------------------------ RJDC 山口宇部
def rjdc(D):
    V = -8
    A = 'RJDC'
    U = 'UBE'

    def h(B): B.hold(U, 250, 'R', 3.5)   # UBE の北東、インバウンド 250 右旋回

    def ma(B, m, crs):   # 直進して UBE 3.0DME、右旋回で UBE へ
        pen = B.pen(m, crs); go_dme(B, pen, U, 3.0); pen.R = 1.3; pen.direct(B.p(U), 'R'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('07')
    B = Proc(D, A, 'APP', 'ILS Z or LOC RWY07', var=V)
    h(B); pen = B.tear(U, 265, 10.5, 'L', 69, t, R=1.5); pen.go(B.p('ASPEL')); pen.go(t); B.put('m', pen)
    ma(B, t, 69)
    labs(B, {'UBE': 'IAF 5000', 'ASPEL': 'FAF 1962'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY07', var=V)
    m = B.rd(U, 243, 1.1)
    h(B); pen = B.tear(U, 260, 10.5, 'L', 63, U, R=1.5); pen.go(B.p('GILUS')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 63); pen.go(B.p(U)); pen.h = B.t(73); go_dme(B, pen, U, 3.0); pen.R = 1.3; pen.direct(B.p(U), 'R'); B.put('x', pen)
    labs(B, {'UBE': 'IAF 5000', 'GILUS': 'FAF 1665', 'MAPt': ('D1.1', m)}); done(B)

    B = Proc(D, A, 'SID', 'UBE REVERSAL  HIMEH', var=V)
    pen = B.dep('07', 0.6, R=1.0); hdg_icpt(B, pen, 178, 'R', U, 133, 10); pen.go(B.p('HIMEH')); B.put('m', pen)
    pen = B.dep('25', 0.6, R=1.0); hdg_icpt(B, pen, 88, 'L', U, 133, 10); pen.go(B.p('HIMEH')); B.put('m', pen)
    r4 = B.rd(U, 133, 17.0)    # UBE REVERSAL：R133 で 4000FT（チャートでは HIMEH の手前）から右旋回で UBE へ
    pen = B.pen(r4, 133); pen.R = 1.8; pen.direct(B.p(U), 'R'); B.put('m', pen)
    x = intercept_course(B.p('HIMEH'), B.t(133), B.p('MYE'), B.t(257)); B.line('t', 'HIMEH', x, 'MYE')
    x = intercept_course(B.p('HIMEH'), B.t(133), B.p('TFE'), B.t(38)); B.line('t', 'HIMEH', x, 'MARCO') if x else None
    B.line('t', 'HIMEH', 'TFE')
    labs(B, {'HIMEH': '', 'MYE': '', 'MARCO': '', 'TFE': ''}); done(B)


# ------------------------------------------------------------------ RJOT 高松
def rjot(D):
    V = -8
    A = 'RJOT'
    K = 'KTE'
    reg(D, A, {'KUKAI': ('341509.82N', '1340710.65E')})

    def h(B): B.hold(K, 55, 'L', 3.5)

    def ma(B, m, crs=261):
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 330, 'R', K, 306, 6)
        go_dme(B, pen, K, 6.3); pen.R = 1.3; pen.direct(B.p(K), 'R'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('26')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY26', var=V)
    h(B); pen = B.tear(K, 65, 12.0, 'R', 261, t, R=1.5); pen.go(B.p('SANPO')); pen.go(t); B.put('m', pen); ma(B, t)
    labs(B, {'KTE': 'IAF 5000', 'SANPO': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY26', var=V)
    B.hold('POPAI', 261, 'R', 4.6); B.line('m', 'POPAI', 'SANPO', t); ma(B, t)
    labs(B, {'POPAI': 'IF 3600', 'SANPO': 'FAF', 'KTE': '5000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    B.hold('UTAZU', 124, 'L', 6.0); m = B.rd(K, 304, 2.0); B.line('m', 'UTAZU', 'FUCHU', m)
    pen = B.pen(m, 124); pen.go(B.p(K)); pen.h = B.t(65); go_dme(B, pen, K, 6.0); pen.R = 1.3; pen.direct(B.p(K), 'L'); B.put('x', pen); h(B)
    labs(B, {'UTAZU': 'IF 4000', 'FUCHU': 'FAF', 'MAPt': ('D2.0', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY26', var=V)
    m = B.rd(K, 71, 0.4)
    h(B); pen = B.tear(K, 55, 10.5, 'R', 251, K, R=1.5); pen.go(B.p('KUKAI')); pen.go(m); B.put('m', pen); ma(B, m, 251)
    labs(B, {'KTE': 'IAF 5000', 'KUKAI': 'FAF 2228'}); done(B)

    B = Proc(D, A, 'SID', 'KAGAWA NORTH  KAGAWA REVERSAL', var=V)
    pen = B.dep('26', 1.5, R=1.3); hdg_icpt(B, pen, 37, 'R', K, 352, 8); pen.go(B.p('OYE')); B.put('m', pen)
    pen = B.dep('08', 1.0, R=1.3); hdg_icpt(B, pen, 307, 'L', K, 352, 8); pen.go(B.p('OYE')); B.put('m', pen)
    # KAGAWA REVERSAL：R007 を 13.0DME まで、左旋回で KTE へ
    for rid, hd, tn, nm in (('26', 52, 'R', 1.5), ('08', 322, 'L', 1.0)):
        pen = B.dep(rid, nm, R=1.3); hdg_icpt(B, pen, hd, tn, K, 7, 8); go_dme(B, pen, K, 13.0); pen.R = 1.8; pen.direct(B.p(K), 'L'); B.put('t', pen)
    labs(B, {'OYE': '', 'D13.0': ('', B.rd(K, 7, 13.0))}); done(B)

    B = Proc(D, A, 'STAR', 'KAGAWA', var=V)
    B.line('m', 'WIMPY', K); labs(B, {'WIMPY': '', 'KTE': '≥5000'}); done(B)


# ------------------------------------------------------------------ RJOS 徳島
def rjos(D):
    V = -8
    A = 'RJOS'
    T = 'TSC'

    def h_tsc(B): B.hold(T, 80, 'R', 3.5)
    def h_enses(B): B.hold('ENSES', 320, 'R', 5.0)

    def ma_tsc(B, m, crs=291):     # 左旋回 R160 → D8 → 右旋回 R190 で TSC
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.2
        if not hdg_icpt(B, pen, 185, 'L', T, 160, 6): hdg_icpt(B, pen, 200, 'L', T, 160, 8)
        go_dme(B, pen, T, 8.0); pen.R = 1.2; inb_icpt(B, pen, 300, 'R', T, 190, 6); pen.go(B.p(T)); B.put('x', pen); h_tsc(B)

    def ma_enses(B, m, crs):        # 左旋回 R160 → D20 → 反時計回りの ARC で ENSES
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 185, 'L', T, 160, 8)
        go_dme(B, pen, T, 20.0); B.put('x', pen); B.arc('x', T, 20.0, 160, 140, 'L'); h_enses(B)

    def enses(B, rto):              # ENSES から R140 を TSC へ、D13 ARC を反時計回りに
        h_enses(B); B.line('m', 'ENSES', B.rd(T, 140, 13.0)); B.arc('m', T, 13.0, 140, rto, 'L')
        return B.rd(T, rto, 13.0)

    t = Proc(D, A, 'APP', '', var=V).thr('29')
    B = Proc(D, A, 'APP', 'ILS W OR LOC W RWY29', var=V)
    q = enses(B, 109); B.line('m', q, 'IRTUG', 'GUNVI', t); ma_enses(B, t, 291)
    labs(B, {'ENSES': 'IAF 3000', 'IRTUG': 'IF', 'GUNVI': 'FAF 1964'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Y OR LOC Y RWY29', var=V)
    h_tsc(B); pen = B.tear(T, 123, 11.5, 'L', 291, t, R=1.5); pen.go(B.p('GUNVI')); pen.go(t); B.put('m', pen); ma_tsc(B, t)
    labs(B, {'TSC': 'IAF 3500', 'GUNVI': 'FAF 1964'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z OR LOC Z RWY29', var=V)
    B.line('m', 'LIGSU', 'GUNVI', t); ma_tsc(B, t)
    labs(B, {'LIGSU': 'IF 2500', 'GUNVI': 'FAF 1964', 'TSC': '3500'}); done(B)
    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    m = B.rd(T, 115, 1.0); q = enses(B, 124); B.line('m', q, 'INVUX', 'OTKEV', m); ma_enses(B, m, 295)
    labs(B, {'ENSES': 'IAF 3000', 'INVUX': 'IF', 'OTKEV': 'FAF', 'MAPt': ('D1.0', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY29', var=V)
    m = B.rd(T, 104, 1.0)   # MAPt D1.0 TSC
    h_tsc(B); pen = B.tear(T, 120, 10.5, 'L', 284, T, R=1.5); pen.go(B.p('ADKIP')); pen.go(m); B.put('m', pen); ma_tsc(B, m, 284)
    labs(B, {'TSC': 'IAF 3500', 'ADKIP': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    def two(B, h11, h29, radial):
        pens = []
        pen = B.dep('11', 0.8, R=1.2); hdg_icpt(B, pen, h11, 'R', T, radial, 10); pens.append(pen)
        pen = B.dep('29', 0.8, R=1.2); hdg_icpt(B, pen, h29, 'L', T, radial, 10); pens.append(pen)
        return pens

    B = Proc(D, A, 'SID', 'MISAKI', var=V)
    for pen in two(B, 170, 98, 143): pen.go(B.p('HONMA')); B.put('m', pen)
    B.line('t', 'HONMA', 'KEC'); labs(B, {'HONMA': '≥8000', 'KEC': ''}); done(B)
    B = Proc(D, A, 'SID', 'TOKUSHIMA REVERSAL', var=V)
    for pen in two(B, 205, 115, 160):
        go_dme(B, pen, T, 13.0); pen.R = 1.8; pen.direct(B.p(T), 'R'); B.put('m', pen)
    labs(B, {'TSC': '', 'D13.0': ('3000', B.rd(T, 160, 13.0))}); done(B)
    B = Proc(D, A, 'SID', 'TOSAR', var=V)
    for pen in two(B, 232, 142, 187): pen.go(B.p('TOSAR')); B.put('m', pen)
    labs(B, {'TOSAR': ''}); done(B)

    B = Proc(D, A, 'STAR', 'TOSAR 1', var=V)      # AIRAC 2026-12-24 に TOSAR ARRIVAL → TOSAR 1 ARRIVAL
    B.line('m', 'TOSAR', T); labs(B, {'TOSAR': '', 'TSC': '5000'}); done(B)


# ------------------------------------------------------------------ RJOM 松山
def rjom(D):
    V = -8
    A = 'RJOM'
    M = 'MYE'

    def ma(B, m, crs):    # 右旋回 MYE R255 → 右旋回 MYE 直行
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 230, 'R', M, 255, 8)
        go_dme(B, pen, M, 6.0); pen.R = 1.5; pen.direct(B.p(M), 'R'); B.put('x', pen); B.hold(M, 5, 'L', 3.5)   # MYE：インバウンド 005 左旋回

    t = Proc(D, A, 'APP', '', var=V).thr('14')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY14', var=V)
    pen = B.tear(M, 336, 10.5, 'L', 138, t, R=1.5); pen.go(B.p('MIKAS')); pen.go(t); B.put('m', pen); ma(B, t, 138)
    labs(B, {'MYE': 'IAF 5000', 'MIKAS': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY14', var=V)
    B.hold('ROBIN', 139, 'L', 5.9); B.line('m', 'ROBIN', 'MIKAS', t); ma(B, t, 138)   # D10.1→D16.0 MYE
    labs(B, {'ROBIN': 'IF 2600', 'MIKAS': 'FAF', 'MYE': '5000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY14', var=V)
    m = B.rd(M, 320, 1.0)
    pen = B.tear(M, 336, 10.5, 'L', 140, M, R=1.5); pen.go(B.p('KOFJI')); pen.go(m); B.put('m', pen); ma(B, m, 140)
    labs(B, {'MYE': 'IAF 5000', 'KOFJI': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'MATSUYAMA', var=V)
    pen = B.dep('32', 0.4, R=0.8); pen.turn_to_hdg(B.t(270), 'L'); pen.straight(3.0); pen.R = 0.8; pen.direct(B.p(M), 'L'); B.put('m', pen)
    pen = B.dep('14', 0.8, R=0.8); pen.turn_to_hdg(B.t(270), 'R'); pen.straight(3.0); pen.R = 0.8; pen.direct(B.p(M), 'R'); B.put('m', pen)
    labs(B, {'MYE': '≥6500'}); done(B)

    B = Proc(D, A, 'STAR', 'MASKU', var=V)
    B.line('m', 'MASKU', 'ROBIN'); labs(B, {'MASKU': '≥5000', 'ROBIN': ''}); done(B)


# ------------------------------------------------------------------ RJOK 高知
def rjok(D):
    V = -7
    A = 'RJOK'
    N = 'NAE'

    def h(B): B.hold('SUSAK', 39, 'R', 6.1)   # D14.9→D21.0 NAE
    def h_nae(B): B.hold(N, 139, 'L', 3.5)    # NAE：インバウンド 139 左旋回

    def ma_r219(B, m, crs, hdg):
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, hdg, 'L', N, 219, 15); pen.go(B.p('SUSAK')); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('32')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY32', var=V)
    h(B); h_nae(B)
    pen = B.tear(N, 154, 10.5, 'L', 318, t, R=1.5); pen.go(B.p('NALKO')); pen.go(t); B.put('m', pen); ma_r219(B, t, 318, 174)
    labs(B, {'NAE': 'IAF', 'NALKO': 'FAF', 'SUSAK': '3000'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY32', var=V)
    B.hold('ANPAN', 349, 'L', 3.5); B.line('m', 'ANPAN', 'NALKO', t)
    pen = B.pen(t, 318); pen.straight(1.5); pen.R = 1.3; pen.direct(B.p('SUSAK'), 'L'); B.put('x', pen); h(B)
    labs(B, {'ANPAN': 'IF', 'NALKO': 'FAF', 'SUSAK': '3000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY32', var=V)
    m = B.rd(N, 135, 1.3)    # MAPt D1.3 NAE
    h(B); h_nae(B)
    pen = B.tear(N, 152, 10.5, 'L', 315, N, R=1.5); pen.go(B.p('ELALI')); pen.go(m); B.put('m', pen); ma_r219(B, m, 315, 200)
    labs(B, {'NAE': 'IAF 5000', 'ELALI': 'FAF 1618', 'MAPt': ('D1.3', m), 'SUSAK': '3000'}); done(B)

    B = Proc(D, A, 'SID', 'KOCHI REVERSAL', var=V)
    pen = B.dep('14', 0.3, R=1.0); hdg_icpt(B, pen, 175, 'R', N, 156, 10); go_dme(B, pen, N, 11.0); pen.R = 1.8; pen.direct(B.p(N), 'L'); B.put('m', pen)
    pen = B.dep('32', 1.0, R=1.2); hdg_icpt(B, pen, 201, 'R', N, 156, 10); go_dme(B, pen, N, 11.0); pen.R = 1.8; pen.direct(B.p(N), 'L'); B.put('m', pen)
    labs(B, {'NAE': '≥6000', 'D11.0': ('', B.rd(N, 156, 11.0))}); done(B)


REGION = [rjbb, rjoo, rjbe, rjoy, rjoe, rjbd, rjbt, rjor, rjoh, rjoc, rjno, rjow, rjob, rjoa, rjoi, rjoz, rjof, rjdc, rjot, rjos, rjom, rjok]


def build(D):
    OUT.clear()
    for f in REGION:
        f(D)
    return OUT
