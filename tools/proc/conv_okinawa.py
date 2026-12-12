# 沖縄・奄美の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
# 位置はチャートに書かれた waypoint の座標、VOR のラジアル／DME、滑走路の末端から作る。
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


def back_to(B, st, pen, nav, nm, turn, R=1.2):
    """今の針路で nm 進んでから turn の向きに回って nav へ直行"""
    pen.straight(nm); pen.R = R; pen.direct(B.p(nav), turn); return B.put(st, pen)


def rf(B, st, a, b, cin, cout, n=16):
    """RF レグ：a を針路 cin（°M）で出て b に針路 cout で着く円弧を、2本の針路の交点を使った曲線で描く"""
    pa, pb = B.p(a), B.p(b)
    x = intercept_course(pa, B.t(cin), pb, B.t(cout + 180)) or [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2]
    P = []
    for i in range(n + 1):
        t = i / n
        P.append([(1 - t) ** 2 * pa[0] + 2 * t * (1 - t) * x[0] + t * t * pb[0],
                  (1 - t) ** 2 * pa[1] + 2 * t * (1 - t) * x[1] + t * t * pb[1]])
    B.pts(st, P); return pb


# ------------------------------------------------------------------ RJKB 沖永良部
def rjkb(D):
    V = -6
    A = 'RJKB'
    O = 'ONC'

    def h(B): B.hold(O, 228, 'L', 3.0)          # ONC の北東、インバウンド 228 左旋回

    T = Proc(D, A, 'APP', '', var=V)
    t04, t22 = T.thr('04'), T.thr('22')

    B = Proc(D, A, 'APP', 'VOR RWY04', var=V)
    m = B.rd(O, 205, 1.3)
    h(B); pen = tear1(B, O, 227, 7.5, 25); pen.go(B.p('ADPAB')); pen.go(m); B.put('m', pen)
    # 復行：R025 で ONC 1.0DME → 右旋回で R070 → 2000FT で右旋回 ONC へ
    pen = B.pen(m, 25); pen.go(B.p(O)); go_dme(B, pen, O, 1.0); pen.R = 0.8; hdg_icpt(B, pen, 100, 'R', O, 70, 6)
    go_dme(B, pen, O, 5.5); pen.R = 1.2; pen.direct(B.p(O), 'R'); B.put('x', pen)
    labs(B, {O: 'IAF 2000', 'ADPAB': 'FAF 1700', 'MAPt': ('D1.3', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY22', var=V)
    m = B.rd(O, 51, 0.8)
    h(B); B.hold('KUNIG', 208, 'L', 6.0)        # D9.0→D15.0 ONC
    B.arc('m', O, 9.0, 28, 51, 'R'); B.line('m', 'FUCHA', 'EMIKO', m)
    pen = B.pen(m, 231); pen.go(B.p(O)); back_to(B, 'x', pen, O, 3.5, 'L')
    labs(B, {'KUNIG': 'IAF 3000', 'FUCHA': 'IF 2000', 'EMIKO': 'FAF 1231', 'MAPt': ('D0.8', m)}); done(B)

    B = Proc(D, A, 'SID', 'ERABU REVERSAL', var=V)
    pen = B.dep('04', 0.3, R=1.0); hdg_icpt(B, pen, 120, 'R', O, 90, 10); go_dme(B, pen, O, 12.0)
    pen.R = 2.0; inb_icpt(B, pen, 250, 'R', O, 110, 15); pen.go(B.p(O)); B.put('m', pen)
    pen = B.dep('22', 1.0, R=1.0); hdg_icpt(B, pen, 87, 'L', O, 132, 12); go_dme(B, pen, O, 12.0)
    pen.R = 2.0; inb_icpt(B, pen, 330, 'L', O, 110, 15); pen.go(B.p(O)); B.put('m', pen)
    labs(B, {O: '', 'D12.0': ('', B.rd(O, 90, 12.0))}); done(B)


# ------------------------------------------------------------------ RORY 与論
def rory(D):
    V = -6
    A = 'RORY'
    Y = 'YRE'
    reg(D, A, {'NUPDA': ('265904.27N', '1282747.30E'), 'ASATO': ('271054.18N', '1283014.69E'),
               'UPNAX': ('270721.89N', '1282455.61E'), 'OVNON': ('271055.78N', '1282120.57E'),
               'VEMBU': ('270826.71N', '1281815.42E'), 'GUMRI': ('270529.18N', '1282114.00E'),
               'RY453': ('270314.92N', '1282328.90E'), 'RY454': ('270033.96N', '1282610.48E')})

    def h14(B): B.hold(Y, 304, 'R', 3.0)       # YRE の東、インバウンド 304 右旋回
    def h32(B): B.hold(Y, 164, 'L', 3.0)       # YRE の北西、インバウンド 164 左旋回

    B = Proc(D, A, 'APP', 'RNP RWY14', var=V)
    h14(B); B.hold('ASATO', 221, 'L', 3.0)
    B.line('m', 'ASATO', 'OVNON', 'VEMBU', 'GUMRI', 'RY453'); B.line('m', Y, 'UPNAX', 'OVNON')
    B.line('x', 'RY453', 'RY454'); pen = B.pen('RY454', 133); pen.R = 1.2; pen.direct(B.p(Y), 'L'); B.put('x', pen)
    labs(B, {'ASATO': 'IAF', 'YRE': 'IAF/MAHF 3000', 'UPNAX': '1300', 'VEMBU': 'IF 1200', 'GUMRI': 'FAF 1200', 'RY453': 'MAPt', 'RY454': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY14', var=V)
    m = B.rd(Y, 327, 0.8)
    h14(B); pen = tear1(B, Y, 304, 7.5, 147); pen.go(B.p('ELBIP')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 147); pen.go(B.p(Y)); back_to(B, 'x', pen, Y, 3.5, 'L')
    labs(B, {Y: 'IAF 2000', 'ELBIP': 'FAF 1200', 'MAPt': ('D0.8', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY32', var=V)
    h32(B); pen = tear1(B, Y, 164, 7.5, 322); pen.go(B.p('NUPDA')); pen.go(B.p(Y)); B.put('m', pen)
    pen = B.pen(Y, 322); back_to(B, 'x', pen, Y, 3.5, 'R')
    labs(B, {Y: 'IAF 2000 / MAPt', 'NUPDA': 'FAF 1400'}); done(B)

    B = Proc(D, A, 'SID', 'YORON REVERSAL', var=V)
    pen = B.dep('14', 0.8, R=1.0); icpt(B, pen, Y, 143, 5); go_dme(B, pen, Y, 8.8); pen.R = 1.5; pen.direct(B.p(Y), 'L'); B.put('m', pen)
    pen = B.dep('32', 0.6, R=1.0); icpt(B, pen, Y, 325, 5); go_dme(B, pen, Y, 9.0); pen.R = 1.5; pen.direct(B.p(Y), 'R'); B.put('m', pen)
    labs(B, {Y: '', 'D8.8': ('', B.rd(Y, 143, 8.8)), 'D9.0': ('', B.rd(Y, 325, 9.0))}); done(B)


# ------------------------------------------------------------------ ROKJ 久米島
def rokj(D):
    V = -6
    A = 'ROKJ'
    K = 'KXC'
    reg(D, A, {'MEEFU': ('261538.45N', '1264010.65E')})

    def h_doris(B): B.hold('DORIS', 10, 'L', 5.1)   # D17.9→D23.0 KXC

    t03 = Proc(D, A, 'APP', '', var=V).thr('03')
    B = Proc(D, A, 'APP', 'LOC RWY03', var=V)
    m = dest(t03, 201.17, 0.4)                       # MAPt D1.6 IKX（末端の 0.4NM 手前）
    h_doris(B); B.hold('DUFFY', 45, 'L', 5.1)
    B.arc('m', K, 17.9, 225, 207, 'L'); B.arc('m', K, 17.9, 190, 207, 'R')
    B.line('m', 'KOEBI', 'MEEFU', m)
    pen = B.pen(m, 25); pen.straight(0.8); pen.R = 1.0; hdg_icpt(B, pen, 145, 'L', K, 190, 10); pen.go(B.p('DORIS')); B.put('x', pen)
    labs(B, {'DUFFY': 'IAF 4000', 'DORIS': 'IAF/MAHF 3000', 'KOEBI': 'IF 2000', 'MEEFU': 'FAF 2000', 'MAPt': ('D1.6 IKX', m)}); done(B)

    B = Proc(D, A, 'SID', 'SOUTH', var=V)
    pen = B.dep('03', 0.5, R=0.9); hdg_icpt(B, pen, 145, 'L', K, 190, 10); pen.go(B.p('DORIS')); B.put('m', pen)
    pen = B.dep('21', 0.5, R=0.9); pen.turn_to_hdg(B.t(170), 'L'); icpt(B, pen, K, 190, 10); pen.go(B.p('DORIS')); B.put('m', pen)
    labs(B, {'DORIS': '≥3000'}); done(B)


# ------------------------------------------------------------------ ROMD 南大東
def romd(D):
    V = -6
    A = 'ROMD'
    M = 'MDE'
    reg(D, A, {'SAYAK': ('254720.46N', '1311455.78E'), 'NACKY': ('255359.92N', '1311713.56E')})

    B = Proc(D, A, 'APP', 'VOR RWY02', var=V)
    B.hold(M, 219, 'L', 3.0)                        # MDE の北東、インバウンド 219 左旋回
    pen = tear1(B, M, 219, 7.5, 16); pen.go(B.p('SAYAK')); pen.go(B.p(M)); B.put('m', pen)
    pen = B.pen(M, 16); back_to(B, 'x', pen, M, 3.5, 'R')
    labs(B, {M: 'IAF 2000 / MAPt', 'SAYAK': 'FAF 1400'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY20', var=V)
    B.hold(M, 7, 'R', 3.0)                          # MDE の南、インバウンド 007 右旋回
    pen = tear1(B, M, 7, 7.5, 209); pen.go(B.p('NACKY')); pen.go(B.p(M)); B.put('m', pen)
    pen = B.pen(M, 209); back_to(B, 'x', pen, M, 3.5, 'L')
    labs(B, {M: 'IAF 2000 / MAPt', 'NACKY': 'FAF 1400'}); done(B)

    B = Proc(D, A, 'SID', 'POKOL', var=V)
    pen = B.dep('02', 0.8, R=1.2); hdg_icpt(B, pen, 234, 'L', M, 279, 12); pen.go(B.p('POKOL')); B.put('m', pen)
    pen = B.dep('20', 0.8, R=1.2); hdg_icpt(B, pen, 324, 'R', M, 279, 12); pen.go(B.p('POKOL')); B.put('m', pen)
    labs(B, {'POKOL': '≥3000'}); done(B)


# ------------------------------------------------------------------ RORT 多良間
def rort(D):
    V = -5
    A = 'RORT'
    reg(D, A, {'UMAKI': ('243721.70N', '1245115.01E'), 'KROWA': ('244647.68N', '1244354.56E'),
               'MINNA': ('244617.48N', '1243932.93E'), 'RT851': ('244248.48N', '1244001.92E'),
               'RW18': ('243937.89N', '1244028.34E'), 'RT852': ('243638.74N', '1244053.16E')})
    B = Proc(D, A, 'APP', 'RNP RWY18', var=V)
    B.hold('UMAKI', 254, 'L', 3.0)
    B.line('m', 'UMAKI', 'KROWA', 'MINNA', 'RT851', 'RW18'); B.line('x', 'RW18', 'RT852', 'UMAKI')
    labs(B, {'UMAKI': 'IAF/MAHF 2000', 'KROWA': '', 'MINNA': 'IF 1200', 'RT851': 'FAF 1100', 'RW18': 'MAPt', 'RT852': 'MATF'}); done(B)


# ------------------------------------------------------------------ ROYN 与那国
def royn(D):
    V = -5
    A = 'ROYN'
    Y = 'YNE'
    reg(D, A, {'YEELY': ('242942.30N', '1230544.36E'), 'WADAH': ('243022.29N', '1230437.99E'),
               'ABASA': ('242621.02N', '1231508.36E'), 'ANGAI': ('243109.20N', '1231145.46E'),
               'YUUNA': ('242942.46N', '1230542.97E'), 'YN650': ('242823.76N', '1230015.09E'),
               'YN651': ('242737.85N', '1225704.20E')})

    def h_abasa(B, leg=6.0): B.hold('ABASA', 281, 'R', leg)     # D14→D20 YNE
    def h_iseki(B): B.hold('ISEKI', 202, 'L', 5.0)              # D11→D16 YNE

    T = Proc(D, A, 'APP', '', var=V); t26 = T.thr('26')

    def ma_arc(B, m):   # 右旋回で R046 → 10.0DME 時計回り ARC → R101 で ABASA
        pen = B.pen(m, 255); pen.straight(0.3); pen.R = 0.9; pen.direct(B.rd(Y, 46, 3.0), 'R')
        pen.h = B.t(46); go_dme(B, pen, Y, 10.0); B.put('x', pen); B.arc('x', Y, 10.0, 46, 101, 'R'); B.line('x', B.rd(Y, 101, 10.0), 'ABASA')

    B = Proc(D, A, 'APP', 'LOC RWY26', var=V)
    m = dest(t26, 75.27, 1.0)                         # MAPt D2.2 IYN（末端の 1.0NM 手前）
    h_iseki(B); h_abasa(B)
    B.arc('m', Y, 11.0, 22, 78, 'R'); B.line('m', 'ABASA', B.rd(Y, 96, 11.0)); B.arc('m', Y, 11.0, 96, 78, 'L')
    B.line('m', 'AGARI', 'YEELY', m); ma_arc(B, m)
    labs(B, {'ISEKI': 'IAF 3000', 'ABASA': 'IAF 3000', 'AGARI': 'IF 1900', 'YEELY': 'FAF 1900', 'MAPt': ('D2.2 IYN', m)}); done(B)

    B = Proc(D, A, 'APP', 'RNP Y RWY26', var=V)
    h_abasa(B, 3.0); B.line('m', 'ABASA', 'ANGAI', 'YUUNA', 'YN650')
    B.line('x', 'YN650', 'YN651'); pen = B.pen('YN651', 255); pen.R = 1.3; pen.direct(B.p('ABASA'), 'L'); B.put('x', pen)
    labs(B, {'ABASA': 'IAF/MAHF 3000', 'ANGAI': 'IF 1200', 'YUUNA': 'FAF 2000', 'YN650': 'MAPt', 'YN651': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY26', var=V)
    m = B.rd(Y, 65, 2.0)
    h_iseki(B); h_abasa(B)
    B.arc('m', Y, 11.0, 22, 65, 'R'); B.line('m', 'ABASA', B.rd(Y, 96, 11.0)); B.arc('m', Y, 11.0, 96, 65, 'L')
    B.line('m', 'GOTOH', 'WADAH', m)
    pen = B.pen(m, 245); pen.straight(0.3); pen.R = 1.0; hdg_icpt(B, pen, 131, 'R', Y, 101, 10); pen.go(B.p('ABASA')); B.put('x', pen)
    labs(B, {'ISEKI': 'IAF 3000', 'ABASA': 'IAF 3000', 'GOTOH': 'IF 1700', 'WADAH': 'FAF 1700', 'MAPt': ('D2.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'TAKZO  ABASA', var=V)
    pen = B.dep('08', 0.3, R=1.0); go_dme(B, pen, Y, 2.7); pen.R = 1.3; hdg_icpt(B, pen, 330, 'L', Y, 22, 10); pen.go(B.p('TAKZO')); B.put('m', pen)
    pen = B.dep('26', 0.5, R=1.0); pen.turn_to_hdg(B.t(60), 'R'); icpt(B, pen, Y, 22, 10); pen.go(B.p('TAKZO')); B.put('m', pen)
    pen = B.dep('08', 0.3, R=1.0); go_dme(B, pen, Y, 2.7); pen.R = 1.0; hdg_icpt(B, pen, 120, 'R', Y, 101, 10); pen.go(B.p('ABASA')); B.put('t', pen)
    pen = B.dep('26', 0.5, R=1.0); pen.turn_to_hdg(B.t(130), 'R'); icpt(B, pen, Y, 101, 10); pen.go(B.p('ABASA')); B.put('t', pen)
    labs(B, {'TAKZO': 'TAKZO', 'ABASA': 'ABASA'}); done(B)


# ------------------------------------------------------------------ RORK 北大東
def rork(D):
    V = -6
    A = 'RORK'
    M = 'MDE'
    reg(D, A, {'POKOL': ('255203.25N', '1310446.65E'), 'EZAKI': ('254949.53N', '1311559.59E'),
               'AKIBA': ('255332.23N', '1311756.86E'), 'RW03': ('255618.86N', '1311924.69E'),
               'RK150': ('255923.88N', '1311640.20E'), 'RK350': ('255356.96N', '1311553.59E')})

    def h_pokol(B): B.hold('POKOL', 121, 'L', 3.0)
    def h_mde(B): B.hold(M, 241, 'L', 3.0)             # MDE の北東、インバウンド 241 左旋回

    T = Proc(D, A, 'APP', '', var=V); t21 = T.thr('21'); t03 = T.thr('03')

    B = Proc(D, A, 'APP', 'RNP RWY21(AR)', var=V)
    h_pokol(B); B.line('m', 'POKOL', 'RK150', 'RK151'); rf(B, 'm', 'RK151', 'RK152', 61, 211); B.line('m', 'RK152', t21)
    pen = B.pen(t21, 211); pen.straight(1.5); pen.R = 1.5; pen.direct(B.p('POKOL'), 'R'); B.put('x', pen)
    labs(B, {'POKOL': 'IF/MAHF 3000', 'RK150': 'FAF 2300', 'RK151': '', 'RK152': '', 'RW21': ('', t21)}); done(B)

    B = Proc(D, A, 'APP', 'RNP Y RWY03', var=V)
    h_pokol(B); h_mde(B); B.line('m', 'POKOL', 'EZAKI', 'AKIBA', 'RW03')
    pen = B.pen('RW03', 31); pen.straight(0.5); pen.R = 1.5; pen.direct(B.p(M), 'L'); B.put('x', pen)
    labs(B, {'POKOL': 'IAF 3000', 'EZAKI': 'IF 1300', 'AKIBA': 'FAF 1100', 'RW03': 'MAPt', M: 'MAHF'}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY03(AR)', var=V)
    h_pokol(B); B.line('m', 'POKOL', 'RK350', 'RK351'); rf(B, 'm', 'RK351', 'RK352', 85, 31); B.line('m', 'RK352', t03)
    pen = B.pen(t03, 31); pen.straight(1.8); pen.R = 1.8; pen.direct(B.p('POKOL'), 'L'); B.put('x', pen)
    labs(B, {'POKOL': 'IF/MAHF 3000', 'RK350': 'FAF 1500', 'RK351': '', 'RK352': '', 'RW03': ('', t03)}); done(B)

    def ma_vor(B, m):   # R038 で 500FT → 右旋回で MDE へ
        pen = B.pen(m, 38); pen.straight(0.6); pen.R = 1.2; pen.direct(B.p(M), 'R'); B.put('x', pen); h_mde(B)

    B = Proc(D, A, 'APP', 'VOR Y RWY03', var=V)
    m = B.rd(M, 38, 5.2)
    B.line('m', 'CORCO', B.rd(M, 279, 7.0)); B.arc('m', M, 7.0, 279, 218, 'L'); B.line('m', 'TUBAS', M, m); ma_vor(B, m)
    labs(B, {'CORCO': 'IAF 5000', 'TUBAS': 'IF 1200', M: 'FAF 2030', 'MAPt': ('D5.2', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR Z RWY03', var=V)
    m = B.rd(M, 38, 5.2)
    pen = tear1(B, M, 241, 7.5, 38); pen.go(B.p(M)); pen.go(m); B.put('m', pen); ma_vor(B, m)
    labs(B, {M: 'IAF 2000 / FAF', 'MAPt': ('D5.2', m)}); done(B)

    B = Proc(D, A, 'SID', 'SOUTH', var=V)
    pen = B.dep('03', 0.6, R=1.3); pen.direct(B.p(M), 'R'); B.put('m', pen)
    pen = B.dep('21', 0.1, R=1.0); pen.direct(B.p(M), 'R'); B.put('m', pen)
    labs(B, {M: '≥2400'}); done(B)


# ------------------------------------------------------------------ ROIG 石垣
def roig(D):
    V = -5
    A = 'ROIG'
    G = 'IGE'

    def h_ige(B): B.hold(G, 201, 'L', 3.5)        # IGE の北、インバウンド 201 左旋回（RNAV 待機は 203）
    T = Proc(D, A, 'APP', '', var=V); t04 = T.thr('04')
    m_loc = dest(t04, 215.87, 0.5)                  # MAPt(LOC) D0.7 IIG（末端の 0.5NM 手前）

    def ma_ils(B, m):   # HDG040 で 800FT → 左旋回で R040 → 2000FT で右旋回 IGE へ
        pen = B.pen(m, 40); pen.straight(1.0); pen.R = 0.8; hdg_icpt(B, pen, 10, 'L', G, 40, 6)
        go_dme(B, pen, G, 4.5); pen.R = 1.3; pen.direct(B.p(G), 'R'); B.put('x', pen)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY04', var=V)
    h_ige(B); pen = tear1(B, G, 201, 10.5, 40); pen.go(B.p('BALAS')); pen.go(t04); B.put('m', pen)
    ma_ils(B, m_loc)
    labs(B, {G: 'IAF 3000', 'BALAS': 'FAF 2000', 'MAPt': ('D0.7 IIG', m_loc)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY04', var=V)
    B.hold('BANNA', 128, 'L', 4.0); B.hold('KOHAM', 96, 'L', 4.0); B.hold('MASAN', 245, 'L', 4.0)
    B.hold('JOTTO', 41, 'R', 4.0); B.hold(G, 203, 'L', 3.5)
    B.line('m', 'BANNA', 'VENAD'); B.line('m', 'KOHAM', 'VENAD', 'JOTTO'); B.line('m', 'MASAN', 'YAIMA', 'JOTTO')
    B.line('m', 'JOTTO', 'BALAS', t04)
    pen = B.pen(m_loc, 41); pen.straight(4.5); pen.R = 1.3; pen.direct(B.p(G), 'R'); B.put('x', pen)
    labs(B, {'BANNA': 'IAF 5000', 'KOHAM': 'IAF 4000', 'MASAN': 'IAF 3000', 'VENAD': '', 'YAIMA': '',
             'JOTTO': 'IF 3000', 'BALAS': 'FAF 2000', 'MAPt': ('D0.7 IIG', m_loc)}); done(B)

    B = Proc(D, A, 'APP', 'RNP Z RWY22', var=V)
    B.hold('DENSA', 200, 'R', 4.0); B.hold('ELKIV', 222, 'R', 4.0); B.hold('MASAN', 245, 'L', 4.0)
    B.line('m', 'DENSA', 'ELKIV'); B.line('m', 'MASAN', 'ELKIV', 'ORION', 'IG250')
    B.line('x', 'IG250', 'IG200'); pen = B.pen('IG200', 216); pen.R = 1.5; pen.direct(B.p('MASAN'), 'L'); B.put('x', pen)
    labs(B, {'DENSA': 'IAF 3000', 'MASAN': 'IAF/MAHF 3000', 'ELKIV': 'IF 3000', 'ORION': 'FAF 2200', 'IG250': 'MAPt', 'IG200': 'MATF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY04', var=V)
    m = B.rd(G, 208, 1.5)
    h_ige(B); pen = tear1(B, G, 191, 10.5, 28); pen.go(B.p('ANPAL')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 28); pen.go(B.p(G)); go_dme(B, pen, G, 4.0); pen.R = 1.3; pen.direct(B.p(G), 'R'); B.put('x', pen)
    labs(B, {G: 'IAF 3000', 'ANPAL': 'FAF 1763', 'MAPt': ('D1.5', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY22', var=V)
    m = B.rd(G, 48, 2.1)
    B.hold(G, 34, 'L', 3.5)                          # IGE の南西、インバウンド 034 左旋回
    pen = tear1(B, G, 64, 10.5, 228); pen.go(B.p('MARPE')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 228); pen.go(B.p(G)); pen.h = B.t(215); go_dme(B, pen, G, 4.0); pen.R = 1.2; pen.direct(B.p(G), 'L'); B.put('x', pen)
    labs(B, {G: 'IAF 3000', 'MARPE': 'FAF 1520', 'MAPt': ('D2.1', m)}); done(B)

    B = Proc(D, A, 'SID', 'ISHIGAKI REVERSAL', var=V)
    pen = B.dep('04', 0.6, R=0.8); hdg_icpt(B, pen, 15, 'L', G, 40, 6); go_dme(B, pen, G, 4.0); pen.R = 1.4; pen.direct(B.p(G), 'R'); B.put('m', pen)
    pen = B.dep('22', 0.3, R=0.8); hdg_icpt(B, pen, 240, 'R', G, 214, 5); go_dme(B, pen, G, 5.5); pen.R = 1.2; pen.direct(B.p(G), 'L'); B.put('m', pen)
    labs(B, {G: '≥4000', 'D5.5': ('', B.rd(G, 214, 5.5))}); done(B)


# ------------------------------------------------------------------ ROMY 宮古
def romy(D):
    V = -5
    A = 'ROMY'
    M = 'MJC'

    def h_s(B): B.hold(M, 28, 'R', 3.5)          # MJC の南、インバウンド 028 右旋回
    T = Proc(D, A, 'APP', '', var=V); t22 = T.thr('22')
    m_loc = dest(t22, 38.31, 0.4)                  # MAPt(LOC) D0.6 IMY（末端の 0.4NM 手前）

    def ma_ils(B, m):   # HDG223 で 600FT → 左 HDG125 で R170 → 2000FT で左旋回 MJC へ
        pen = B.pen(m, 223); pen.straight(1.7); pen.R = 0.8; hdg_icpt(B, pen, 125, 'L', M, 170, 6)
        go_dme(B, pen, M, 5.0); pen.R = 1.2; pen.direct(B.p(M), 'L'); B.put('x', pen); h_s(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY22', var=V)
    pen = tear1(B, M, 58, 10.5, 223); pen.go(B.p('UTIMA')); pen.go(t22); B.put('m', pen); ma_ils(B, m_loc)
    labs(B, {M: 'IAF 3000', 'UTIMA': 'FAF 1600', 'MAPt': ('D0.6 IMY', m_loc)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY22', var=V)
    B.hold('MIBAI', 223, 'R', 5.5)                 # D9.5→D15.0 IMY
    B.line('m', 'MIBAI', 'UTIMA', t22); ma_ils(B, m_loc)
    labs(B, {'MIBAI': 'IF 1600', 'UTIMA': 'FAF 1600', 'MAPt': ('D0.6 IMY', m_loc)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY04', var=V)
    B.hold(M, 210, 'L', 3.5)                       # MJC の北東、インバウンド 210 左旋回
    pen = tear1(B, M, 210, 10.5, 47); pen.go(B.p('KOHMA')); pen.go(B.p(M)); B.put('m', pen)
    pen = B.pen(M, 47); go_dme(B, pen, M, 5.0); pen.R = 1.3; pen.direct(B.p(M), 'L'); B.put('x', pen)
    labs(B, {M: 'IAF 3000 / MAPt', 'KOHMA': 'FAF 1600'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY22', var=V)
    m = B.rd(M, 38, 0.9)
    h_s(B); pen = tear1(B, M, 55, 10.5, 218); pen.go(B.p('SORYU')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 218); pen.R = 0.8; hdg_icpt(B, pen, 140, 'L', M, 170, 4); go_dme(B, pen, M, 5.0); pen.R = 1.2; pen.direct(B.p(M), 'L'); B.put('x', pen)
    labs(B, {M: 'IAF 3000', 'SORYU': 'FAF 1600', 'MAPt': ('D0.9', m)}); done(B)

    B = Proc(D, A, 'SID', 'NAHA  WEST', var=V)
    pen = B.dep('04', 1.0, R=1.0); hdg_icpt(B, pen, 90, 'R', M, 60, 10); pen.go(B.p('PAYAO')); B.put('m', pen)
    pen = B.dep('22', 0.6, R=0.9); hdg_icpt(B, pen, 15, 'L', M, 60, 10); pen.go(B.p('PAYAO')); B.put('m', pen)
    pen = B.dep('04', 1.0, R=2.0); hdg_icpt(B, pen, 290, 'R', M, 253, 10); pen.go(B.p('SHUJI')); B.put('t', pen)
    pen = B.dep('22', 0.6, R=1.0); hdg_icpt(B, pen, 265, 'R', M, 253, 10); pen.go(B.p('SHUJI')); B.put('t', pen)
    labs(B, {'PAYAO': 'NAHA（PAYAO）', 'SHUJI': 'WEST ≥3000'}); done(B)


# ------------------------------------------------------------------ RORS 下地島
def rors(D):
    V = -5
    A = 'RORS'
    S_ = 'SJE'

    def h_s(B): B.hold(S_, 336, 'L', 3.5)         # SJE の南、インバウンド 336 左旋回
    def h_n(B): B.hold(S_, 187, 'R', 3.5)         # SJE の北、インバウンド 187 右旋回
    T = Proc(D, A, 'APP', '', var=V); t17 = T.thr('17')
    m_loc = dest(t17, 345.5, 0.5)                  # MAPt(LOC) D0.6 ISB（末端の 0.5NM 手前）

    def ma_ils(B):      # HDG171 で 2000FT → 右旋回で SJE へ
        pen = B.pen(m_loc, 171); pen.straight(4.5); pen.R = 1.3; pen.direct(B.p(S_), 'R'); B.put('x', pen); h_s(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY17', var=V)
    pen = tear1(B, S_, 336, 10.5, 171); pen.go(B.p('AYAGU')); pen.go(t17); B.put('m', pen); ma_ils(B)
    labs(B, {S_: 'IAF 2000', 'AYAGU': 'FAF 1600', 'MAPt': ('D0.6 ISB', m_loc)}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY17', var=V)
    B.hold('DIANA', 171, 'R', 6.0)                 # D10→D16 ISB
    B.line('m', 'DIANA', 'AYAGU', t17); ma_ils(B)
    labs(B, {'DIANA': 'IF 1600', 'AYAGU': 'FAF 1600', 'MAPt': ('D0.6 ISB', m_loc)}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY35', var=V)
    B.hold('DIANA', 172, 'R', 3.5); B.hold('CHIMI', 351, 'L', 3.5); h_n(B)
    B.line('m', 'DIANA', 'TAIKO', 'NUUSI', 'CHIMI', 'PINZA', 'RS550')
    B.line('x', 'RS550', 'RS551'); pen = B.pen('RS551', 346); pen.R = 1.2; pen.direct(B.p(S_), 'L'); B.put('x', pen)
    labs(B, {'DIANA': 'IAF 1600', 'TAIKO': '', 'NUUSI': '', 'CHIMI': 'IF 1600', 'PINZA': 'FAF 1600', 'RS550': 'MAPt', 'RS551': 'MATF', S_: 'MAHF 2000'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY17', var=V)
    h_s(B); pen = tear1(B, S_, 339, 10.5, 175); pen.go(B.p('YOJIL')); pen.go(B.p(S_)); B.put('m', pen)
    pen = B.pen(S_, 175); go_dme(B, pen, S_, 5.0); pen.R = 1.3; pen.direct(B.p(S_), 'R'); B.put('x', pen)
    labs(B, {S_: 'IAF 2000 / MAPt', 'YOJIL': 'FAF 1310'}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY35', var=V)
    h_n(B); pen = tear1(B, S_, 184, 10.5, 347); pen.go(B.p('MIJIL')); pen.go(B.p(S_)); B.put('m', pen)
    pen = B.pen(S_, 347); go_dme(B, pen, S_, 5.0); pen.R = 1.3; pen.direct(B.p(S_), 'L'); B.put('x', pen)
    labs(B, {S_: 'IAF 2000 / MAPt', 'MIJIL': 'FAF 1527'}); done(B)

    B = Proc(D, A, 'SID', 'ANNIE', var=V)
    pen = B.dep('17', 0.4, R=1.0); hdg_icpt(B, pen, 37, 'R', S_, 352, 8); pen.go(B.p('ANNIE')); B.put('m', pen)
    pen = B.dep('35', 0.2, R=1.0); icpt(B, pen, S_, 352, 5); pen.go(B.p('ANNIE')); B.put('m', pen)
    labs(B, {'ANNIE': 'D30.1'}); done(B)

    B = Proc(D, A, 'SID', 'BETTY', var=V)
    pen = B.dep('17', 0.2, R=1.0); icpt(B, pen, S_, 172, 5); pen.go(B.p('BETTY')); B.put('m', pen)
    pen = B.dep('35', 0.4, R=1.0); hdg_icpt(B, pen, 127, 'L', S_, 172, 8); pen.go(B.p('BETTY')); B.put('m', pen)
    labs(B, {'BETTY': 'D38.0'}); done(B)

    B = Proc(D, A, 'SID', 'MIYAKOJIMA', var=V)
    pen = B.dep('17', 0.4, R=1.0); pen.direct(B.p('MJC'), 'L'); B.put('m', pen)
    pen = B.dep('35', 0.4, R=1.0); pen.direct(B.p('MJC'), 'R'); B.put('m', pen)
    labs(B, {'MJC': '≥3000'}); done(B)

    B = Proc(D, A, 'STAR', 'ANNIE  BETTY', var=V)
    B.line('m', 'ANNIE', 'DIANA')
    d30 = B.rd('MJC', 184, 30.0); B.line('m', 'BETTY', d30, 'CHIMI')
    labs(B, {'ANNIE': '', 'DIANA': '≥1600', 'BETTY': '', 'CHIMI': '≥1600'}); done(B)


# ------------------------------------------------------------------ RODN 嘉手納（米軍 DoD チャート）
def rodn(D):
    V = -5.7
    A = 'RODN'
    K = 'KAD'
    T = Proc(D, A, 'APP', '', var=V)
    t05L, t05R, t23L, t23R = T.thr('05L'), T.thr('05R'), T.thr('23L'), T.thr('23R')
    P = D['PCD'].setdefault(A, {})
    for n, r, d in (('SHOGN', 275, 13), ('SEBAM', 238, 1.6), ('GOROK', 230, 2.3), ('TUCOF', 235, 10), ('JILEE', 66, 14.4),
                    ('EKAHI', 224, 5.8), ('EKOLU', 224, 14), ('SNUUP', 235, 6.4), ('OSREG', 236, 4.9)):
        P[n] = T.rd(K, r, d)
    P['CUNEK'] = dest(P['TUCOF'], (236 + 180 + V) % 360, 5.0)
    P['CAMDA'] = dest(t23L, (55 + V) % 360, 5.2); P['HIVAS'] = dest(P['CAMDA'], (73 + V) % 360, 8.4)
    # IGPUM・IRNEN・ENLIN はチャートに座標がないため、図の位置から推定（目安）
    P['IGPUM'] = dest(t23L, 229.3, 5.8); P['IRNEN'] = dest(t23R, 229.3, 5.8); P['ENLIN'] = dest(t23R, 229.3, 10.8)

    def h_imono(B): B.hold('IMONO', 235, 'R', 10.0)     # D20→D30 KAD
    def h_idmek(B): B.hold('IDMEK', 55, 'L', 10.0)
    def h_byyrd(B): B.hold('BYYRD', 235, 'R', 9.0)
    def h_adyek(B): B.hold('ADYEK', 55, 'L', 9.0)
    def ma05(B, m):     # R055 で IMONO へ
        B.line('x', m, K, 'IMONO'); h_imono(B)

    B = Proc(D, A, 'APP', 'ILS or LOC RWY05L', var=V)
    h_idmek(B); B.line('m', 'IDMEK', 'EBLIR', t05L); ma05(B, t05L)
    labs(B, {'IDMEK': 'IAF 6000', 'EBLIR': 'IF 3000', 'IMONO': 'MAHF'}); done(B)

    B = Proc(D, A, 'APP', 'ILS or LOC RWY23R', var=V)
    h_imono(B); B.line('m', 'IMONO', 'LETOX', 'NUGAP', t23R)
    pen = B.pen(t23R, 236); pen.go(B.p('OSREG')); pen.R = 1.3; hdg_icpt(B, pen, 205, 'L', K, 235, 10); pen.go(B.p('IDMEK')); B.put('x', pen); h_idmek(B)
    labs(B, {'IMONO': 'IAF 6000', 'LETOX': 'IF 3000', 'NUGAP': 'FAF', 'OSREG': '≥2200', 'IDMEK': 'MAHF'}); done(B)

    for nm, faf, t in (('RNAV (GPS) RWY05L', 'WITOT', t05L), ('RNAV (GPS) RWY05R', 'COUCH', t05R)):
        B = Proc(D, A, 'APP', nm, var=V)
        h_adyek(B); h_byyrd(B); B.line('m', 'ADYEK', 'CIRUG', faf, t)
        pen = B.pen(t, 55); pen.straight(1.5); pen.R = 1.5; pen.direct(B.p('BYYRD'), 'R'); B.put('x', pen)
        labs(B, {'ADYEK': 'IAF 6000', 'CIRUG': 'IF 3000', faf: 'FAF 2200', 'BYYRD': 'MAHF'}); done(B)
    for nm, faf, t, mx, mh in (('RNAV (GPS) RWY23L', 'CEBIT', t23L, 'IGPUM', 'ADYEK'), ('RNAV (GPS) RWY23R', 'MISAE', t23R, 'IRNEN', 'ENLIN')):
        B = Proc(D, A, 'APP', nm, var=V)
        h_byyrd(B); B.line('m', 'BYYRD', 'CITIK', faf, t); B.line('x', t, mx, mh); B.hold(mh, 55, 'L', 9.0)
        labs(B, {'BYYRD': 'IAF 6000', 'CITIK': 'IF 3000', faf: 'FAF', mx: '≥2200（位置は目安）', mh: 'MAHF'}); done(B)

    B = Proc(D, A, 'APP', 'VOR or TACAN RWY05L', var=V)
    B.hold('SHOGN', 95, 'R', 7.0); h_idmek(B)
    B.arc('m', K, 13.0, 275, 238, 'L'); B.line('m', 'IDMEK', 'ALSUR', 'SEBAM'); ma05(B, 'SEBAM')
    labs(B, {'SHOGN': 'IAF 3000', 'IDMEK': 'IAF 6000', 'ALSUR': 'IF 3000', 'SEBAM': 'D1.6'}); done(B)
    B = Proc(D, A, 'APP', 'VOR or TACAN RWY05R', var=V)
    B.hold('SHOGN', 95, 'R', 7.0); h_idmek(B)
    B.arc('m', K, 13.0, 275, 230, 'L'); B.line('m', 'IDMEK', 'AVOLA', 'GOROK'); ma05(B, 'GOROK')
    labs(B, {'SHOGN': 'IAF 3000', 'IDMEK': 'IAF 6000', 'AVOLA': 'IF 3000', 'GOROK': 'D2.3'}); done(B)

    B = Proc(D, A, 'SID', 'CUNEK (RNAV)', var=V)
    pen = B.dep('23L', 0.3, R=1.0); pen.go(B.p('CUNEK')); B.put('m', pen); B.line('m', 'CUNEK', 'TUCOF')
    labs(B, {'CUNEK': '≥2200', 'TUCOF': '≥2200'}); done(B)
    B = Proc(D, A, 'SID', 'EKOLU', var=V)
    for r in ('23L', '23R'):
        pen = B.dep(r, 0.5, R=1.0); hdg_icpt(B, pen, 200, 'L', K, 224, 6); pen.go(B.p('EKOLU')); B.put('m', pen)
    labs(B, {'EKAHI': '≥2200', 'EKOLU': '≥2700'}); done(B)
    B = Proc(D, A, 'SID', 'HIVAS (RNAV)', var=V)
    pen = B.dep('05R', 0.3, R=1.0); pen.go(B.p('CAMDA')); B.put('m', pen); B.line('m', 'CAMDA', 'HIVAS')
    labs(B, {'CAMDA': '', 'HIVAS': '≥2800'}); done(B)
    B = Proc(D, A, 'SID', 'JILEE', var=V)
    for r in ('05L', '05R'):
        pen = B.dep(r, 0.3, R=1.0); pen.h = B.t(55); go_dme(B, pen, K, 5.0); pen.R = 1.0
        hdg_icpt(B, pen, 90, 'R', K, 66, 6); pen.go(B.p('JILEE')); B.put('m', pen)
    labs(B, {'JILEE': '≤10000'}); done(B)
    B = Proc(D, A, 'SID', 'TUCOF', var=V)
    for r in ('23L', '23R'):
        pen = B.dep(r, 0.3, R=1.0); icpt(B, pen, K, 235, 4) or hdg_icpt(B, pen, 230, 'L', K, 235, 6); pen.go(B.p('TUCOF')); B.put('m', pen)
    labs(B, {'SNUUP': '≥2700', 'TUCOF': '≤10000'}); done(B)


# ------------------------------------------------------------------ ROAH 那覇
def roah(D):
    V = -5
    A = 'ROAH'
    N = 'NHC'
    reg(D, A, {'H6L51': ('261634.46N', '1273133.01E'), 'H6L50': ('260951.15N', '1273803.23E'),
               'H6R51': ('261035.10N', '1273848.40E')})
    T = Proc(D, A, 'APP', '', var=V)
    t36L, t36R, t18R, t18L = T.thr('36L'), T.thr('36R'), T.thr('18R'), T.thr('18L')

    def h_olval(B): B.hold('OLVAL', 61, 'R', 6.0)       # D15→D21 NHC
    def h_viger(B): B.hold('VIGER', 16, 'R', 6.0)
    def h_utaki(B): B.hold('UTAKI', 32, 'R', 5.8)
    def h_seifa(B): B.hold('SEIFA', 334, 'L', 6.0)
    def h_eisar(B): B.hold('EISAR', 161, 'R', 6.0)       # D18→D24 NHC
    def h_kukul(B): B.hold('KUKUL', 179, 'R', 5.6)
    def h_theta(B): B.hold('THETA', 148, 'L', 6.2)
    def ccw_arc_olval(B, p0, rad0):                       # 15DME 反時計回り ARC で OLVAL
        B.arc('x', N, 15.0, rad0, rad(B, N, 'OLVAL'), 'L'); h_olval(B)

    def ma36L(B, m):    # 左旋回 R308 → D15 反時計回り ARC → OLVAL
        pen = B.pen(m, 357); pen.straight(0.3); pen.R = 0.9; pen.direct(B.rd(N, 308, 2.0), 'L')
        pen.h = B.t(308); go_dme(B, pen, N, 15.0); B.put('x', pen); ccw_arc_olval(B, None, 308)

    def ma36R(B, m, crs=2):   # HDG002 → D2.4 で左旋回 R341 → D15 反時計回り ARC → OLVAL
        pen = B.pen(m, crs); go_dme(B, pen, N, 2.4); pen.R = 0.9; pen.direct(B.rd(N, 341, 4.0), 'L')
        pen.h = B.t(341); go_dme(B, pen, N, 15.0); B.put('x', pen); ccw_arc_olval(B, None, 341)

    def arc_viger(B, rid_end):  # OLVAL→15DME 時計回り（南へ）→VIGER の先で回り込み
        B.arc('m', N, 15.0, rad(B, N, 'OLVAL'), 196, 'L')

    m36L = dest(t36L, 177.3, 0.5); m36R = dest(t36R, 177.3, 0.7)
    for nm, x in (('ILS X or LOC X RWY36L', 0), ('ILS Y or LOC Y RWY36L', 1)):
        B = Proc(D, A, 'APP', nm, var=V)
        h_olval(B); h_viger(B); B.arc('m', N, 15.0, rad(B, N, 'OLVAL'), 196, 'L')
        pen = B.pen('VIGER', 106); pen.R = 1.2; pen.turn_to_hdg(B.t(3), 'L'); B.put('m', pen)
        B.line('m', pen.p, 'BLISS', 'BOOST', t36L); ma36L(B, m36L)
        labs(B, {'OLVAL': 'IAF', 'VIGER': 'IAF ' + ('4400' if x == 0 else '2000'), 'BLISS': 'IF 2000', 'BOOST': 'FAF 1300', 'MAPt': ('D0.6 IOW', m36L)}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY36L', var=V)
    h_olval(B); h_viger(B); h_utaki(B); h_seifa(B)
    for f in ('UTAKI', 'SEIFA', 'VIGER'): B.line('m', f, 'BLISS')
    B.line('m', 'BLISS', 'BOOST', t36L); ma36L(B, m36L)
    labs(B, {'UTAKI': 'IAF 2000', 'SEIFA': 'IAF 2000', 'VIGER': 'IAF 2000', 'BLISS': 'IF 2000', 'BOOST': 'FAF 1300', 'MAPt': ('D0.6 IOW', m36L)}); done(B)

    for nm, va in (('ILS X or LOC X RWY36R', '4400'), ('ILS Y or LOC Y RWY36R', '2000')):
        B = Proc(D, A, 'APP', nm, var=V)
        h_olval(B); h_viger(B); B.arc('m', N, 15.0, rad(B, N, 'OLVAL'), 196, 'L')
        pen = B.pen('VIGER', 106); pen.R = 1.2; pen.turn_to_hdg(B.t(2), 'L'); B.put('m', pen)
        B.line('m', pen.p, 'DEIJI', 'NATON', t36R); ma36R(B, m36R)
        labs(B, {'OLVAL': 'IAF', 'VIGER': 'IAF ' + va, 'DEIJI': 'IF 2000', 'NATON': 'FAF 1300', 'MAPt': ('D0.9 IOK', m36R)}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY36R', var=V)
    h_olval(B); h_viger(B); h_utaki(B); h_seifa(B)
    for f in ('UTAKI', 'SEIFA', 'VIGER'): B.line('m', f, 'DEIJI')
    B.line('m', 'DEIJI', 'NATON', t36R); ma36R(B, m36R)
    labs(B, {'UTAKI': 'IAF 2000', 'SEIFA': 'IAF 2000', 'VIGER': 'IAF 2000', 'DEIJI': 'IF 2000', 'NATON': 'FAF 1300', 'MAPt': ('D0.9 IOK', m36R)}); done(B)

    def ma18R(B, m):    # 右旋回 R226 → D15 時計回り ARC → OLVAL
        pen = B.pen(m, 182); pen.straight(0.5); pen.R = 0.9; pen.direct(B.rd(N, 226, 3.0), 'R')
        pen.h = B.t(226); go_dme(B, pen, N, 15.0); B.put('x', pen)
        B.arc('x', N, 15.0, 226, rad(B, N, 'OLVAL'), 'R'); h_olval(B)
    m18R = dest(t18R, 357.3, 0.6)
    B = Proc(D, A, 'APP', 'ILS or LOC RWY18R', var=V)
    h_olval(B); h_eisar(B); h_kukul(B); h_theta(B)
    B.arc('m', N, 15.0, rad(B, N, 'OLVAL'), 266, 'R'); B.arc('m', N, 15.0, 266, 351, 'R'); B.line('m', 'EISAR', B.rd(N, 341, 15.0))
    B.arc('m', N, 15.0, 341, 351, 'R'); B.line('m', B.rd(N, 351, 15.0), 'SALSA')
    B.line('m', 'KUKUL', 'SALSA'); B.line('m', 'THETA', 'SALSA'); B.line('m', 'SALSA', 'PARTY', t18R); ma18R(B, m18R)
    labs(B, {'OLVAL': 'IAF', 'LAVON': 'IAF', 'EISAR': 'IAF', 'KUKUL': 'IAF 2000', 'THETA': 'IAF 2000', 'SALSA': 'IF 1200', 'PARTY': 'FAF 1200', 'MAPt': ('D0.7 ION', m18R)}); done(B)

    B = Proc(D, A, 'APP', 'RNP RWY18L', var=V)
    h_kukul(B); h_theta(B); B.hold('OLVAL', 62, 'R', 3.5)
    B.line('m', 'KUKUL', 'RYCOM'); B.line('m', 'THETA', 'RYCOM', 'KAMJI', 'H8L50'); B.line('x', 'H8L50', 'H8L51', 'H8L52', 'OLVAL')
    labs(B, {'KUKUL': 'IAF 2000', 'THETA': 'IAF 2000', 'RYCOM': 'IF 1200', 'KAMJI': 'FAF 1200', 'H8L50': 'MAPt', 'H8L51': 'MATF', 'OLVAL': 'MAHF'}); done(B)
    B = Proc(D, A, 'APP', 'RNP RWY18R', var=V)
    h_kukul(B); h_theta(B); B.hold('OLVAL', 62, 'R', 3.5)
    B.line('m', 'KUKUL', 'JOINT'); B.line('m', 'THETA', 'JOINT', 'FEVER', 'H8R50')
    pen = B.pen('H8R50', 183); pen.R = 1.0; pen.direct(B.p('H8R51'), 'R'); B.put('x', pen); B.line('x', 'H8R51', 'OLVAL')
    labs(B, {'KUKUL': 'IAF 2000', 'THETA': 'IAF 2000', 'JOINT': 'IF 1200', 'FEVER': 'FAF 1200', 'H8R50': 'MAPt', 'H8R51': '', 'OLVAL': 'MAHF'}); done(B)
    B = Proc(D, A, 'APP', 'RNP RWY36L', var=V)
    h_utaki(B); h_seifa(B); h_viger(B); B.hold('OLVAL', 62, 'R', 3.5)
    for f in ('UTAKI', 'SEIFA', 'VIGER'): B.line('m', f, 'BLISS')
    B.line('m', 'BLISS', 'KICKS', 'H6L50')
    pen = B.pen('H6L50', 357); pen.R = 1.0; pen.direct(B.p('H6L51'), 'L'); B.put('x', pen); B.line('x', 'H6L51', 'GELMA', 'LAVON', 'OLVAL')
    labs(B, {'UTAKI': 'IAF 2000', 'SEIFA': 'IAF 2000', 'VIGER': 'IAF 2000', 'BLISS': 'IF 2000', 'KICKS': 'FAF 1300', 'H6L50': 'MAPt', 'GELMA': '', 'LAVON': '', 'OLVAL': 'MAHF'}); done(B)
    B = Proc(D, A, 'APP', 'RNP RWY36R', var=V)
    h_utaki(B); h_seifa(B); h_viger(B); B.hold('OLVAL', 62, 'R', 3.5)
    for f in ('UTAKI', 'SEIFA', 'VIGER'): B.line('m', f, 'NAMIE')
    B.line('m', 'NAMIE', 'ISIJI', 'H6R50', 'H6R51'); B.line('x', 'H6R51', 'H6R00')
    pen = B.pen('H6R00', 357); pen.R = 1.0; pen.direct(B.p('KIZNA'), 'L'); B.put('x', pen); B.line('x', 'KIZNA', 'GELMA', 'LAVON', 'OLVAL')
    labs(B, {'UTAKI': 'IAF 2000', 'SEIFA': 'IAF 2000', 'VIGER': 'IAF 2000', 'NAMIE': 'IF 2000', 'ISIJI': 'FAF 1300', 'H6R51': 'MAPt', 'KIZNA': '', 'GELMA': '', 'OLVAL': 'MAHF'}); done(B)

    for nm in ('TACAN D', 'VOR C'):
        B = Proc(D, A, 'APP', nm, var=V)
        m = B.rd(N, 185, 1.8)
        h_olval(B); h_viger(B); B.arc('m', N, 15.0, rad(B, N, 'OLVAL'), 196, 'L')
        pen = B.pen('VIGER', 106); pen.R = 1.2; pen.turn_to_hdg(B.t(5), 'L'); B.put('m', pen); B.line('m', pen.p, 'ELIEE', 'SIOTY', m)
        pen = B.pen(m, 5); go_dme(B, pen, N, 0.1); pen.go(B.rd(N, 5, 2.4)); pen.R = 0.9; pen.direct(B.rd(N, 341, 4.0), 'L')
        pen.h = B.t(341); go_dme(B, pen, N, 15.0); B.put('x', pen); ccw_arc_olval(B, None, 341)
        labs(B, {'OLVAL': 'IAF 2000', 'VIGER': 'IAF ' + ('4400' if nm == 'TACAN D' else '2000'), 'ELIEE': 'IF 1200', 'SIOTY': 'FAF 1200', 'MAPt': ('D1.8', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR A or TACAN B', var=V)
    h_olval(B); h_eisar(B)
    B.arc('m', N, 15.0, rad(B, N, 'OLVAL'), rad(B, N, 'LAVON'), 'R'); B.arc('m', N, 15.0, rad(B, N, 'LAVON'), 359, 'R')
    B.line('m', 'EISAR', B.rd(N, 341, 15.0)); B.line('m', B.rd(N, 359, 15.0), 'ZAKMI', 'PARCO', N)
    B.line('x', N, B.rd(N, 182, 15.0)); B.arc('x', N, 15.0, 182, rad(B, N, 'OLVAL'), 'R')
    labs(B, {'OLVAL': 'IAF 2000', 'LAVON': 'IAF 2000', 'EISAR': 'IAF 2000', 'ZAKMI': 'IF 2000', 'PARCO': 'FAF 1200', N: 'MAPt'}); done(B)

    B = Proc(D, A, 'SID', 'NAHA NORTH  LAVON  OLVAL  NAHA SOUTHWEST', var=V)
    # NAHA NORTH（36R/36L → R341 → EISAR）＋ SCUBA トランジション
    for r, d in (('36R', None), ('36L', 0.5)):
        pen = B.dep(r, 0.3, R=0.9)
        if d is None: go_dme(B, pen, N, 2.4)
        pen.direct(B.rd(N, 341, 5.0), 'L'); pen.h = B.t(341); pen.go(B.p('EISAR')); B.put('m', pen)
    pen = B.pen('EISAR', 341); go_dme(B, pen, N, 24.1); pen.R = 1.5; hdg_icpt(B, pen, 360, 'R', N, 344, 10); pen.go(B.p('SCUBA')); B.put('t', pen)
    # LAVON / OLVAL（36 側は R308／R341 → 15DME 反時計回り、18 側は R196／R211 → 15DME 時計回り）
    pen = B.dep('36L', 0.3, R=0.9); pen.direct(B.rd(N, 308, 4.0), 'L'); pen.h = B.t(308); go_dme(B, pen, N, 15.0); B.put('m', pen)
    B.arc('m', N, 15.0, 308, rad(B, N, 'OLVAL'), 'L')
    pen = B.dep('18L', 0.3, R=0.9); go_dme(B, pen, N, 4.7); pen.direct(B.rd(N, 196, 7.0), 'R'); pen.h = B.t(196); go_dme(B, pen, N, 15.0); B.put('m', pen)
    pen = B.dep('18R', 0.3, R=0.9); pen.direct(B.rd(N, 211, 4.0), 'R'); pen.h = B.t(211); go_dme(B, pen, N, 15.0); B.put('m', pen)
    B.arc('m', N, 15.0, 196, rad(B, N, 'LAVON'), 'R')
    # NAHA SOUTHWEST（18L/18R → R196 → LAFTY）
    pen = B.pen(B.rd(N, 196, 15.0), 196); pen.go(B.p('LAFTY')); B.put('m', pen)
    labs(B, {'EISAR': 'NORTH', 'SCUBA': '≥4000', 'LAVON': 'LAVON', 'OLVAL': 'OLVAL', 'LAFTY': 'SOUTHWEST'}); done(B)

    B = Proc(D, A, 'STAR', 'SCUBA  LAVON  LAFTY', var=V)
    B.hold('SCUBA', 164, 'R', 9.0); B.hold('LAFTY', 16, 'R', 9.9)
    pen = B.pen('SCUBA', 164); go_dme(B, pen, N, 28.1); pen.R = 1.5; inb_icpt(B, pen, 170, 'R', N, 341, 10); pen.go(B.p('EISAR')); B.put('m', pen)
    B.arc('m', N, 15.0, rad(B, N, 'LAVON'), 196, 'L'); B.line('m', 'LAFTY', 'VIGER')
    labs(B, {'SCUBA': '', 'D28.1': ('≥3000', B.rd(N, 344, 28.1)), 'EISAR': '≥2000', 'LAVON': '', 'LAFTY': '', 'VIGER': '≥2000'}); done(B)


REGION = [rjkb, rory, rokj, romd, rort, royn, rork, roig, romy, rors, rodn, roah]


def build(D):
    OUT.clear()
    for f in REGION:
        f(D)
    return OUT
