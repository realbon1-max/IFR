# 中部（東海・北陸）の従来型の方式（コーディング表がないもの）を、AIPチャートを1枚ずつ読んで線にする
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
    return (brg(B.p(nav), B.p(fix)) - B.var) % 360


def arc_to_radial_of_line(B, st, nav, r, rad0, turn, a, a_mag, lim=300):
    """DME アークを、a を通る a_mag（°M）の線と交わるところまで回る。終わりのラジアルを返す"""
    return arc_to_line(B, st, nav, r, rad0, turn, a, a_mag, lim)


# ------------------------------------------------------------------ RJGG 中部
def rjgg(D):
    V = -8
    A = 'RJGG'
    C, K = 'CBE', 'KCC'

    def h_cbe18(B): B.hold(C, 1, 'L', 3.5)
    def h_cbe36(B): B.hold(C, 181, 'R', 3.5)
    def h_quest(B): B.hold('QUEST', 177, 'L', 5.6)
    def h_probe(B): B.hold('PROBE', 357, 'R', 5.6)
    def h_poker(B): B.hold('POKER', 178, 'L', 5.6)
    def h_pixie(B): B.hold('PIXIE', 355, 'R', 5.6)

    t18, t36 = Proc(D, A, 'APP', '', var=V).thr('18'), Proc(D, A, 'APP', '', var=V).thr('36')

    def ma18(B, m):       # HDG177 → CBE R175 で PRADA → 右旋回 CBE 直行
        pen = B.pen(m, 177); pen.go(B.p('PRADA')); pen.R = 1.5; pen.direct(B.p(C), 'R'); B.put('x', pen); h_cbe18(B)

    def ma36(B, m):       # HDG357 → CBE R358 で RALPH → 左旋回 CBE 直行
        pen = B.pen(m, 357); pen.go(B.p('RALPH')); pen.R = 1.5; pen.direct(B.p(C), 'L'); B.put('x', pen); h_cbe36(B)

    def ma18_arc(B, m, crs, fix):   # 右 HDG016 → CBE R331 → 右旋回 16.4DME ARC（時計回り）で fix
        pen = B.pen(m, crs); pen.straight(0.8); pen.R = 1.3; hdg_icpt(B, pen, 16, 'R', C, 331, 8)
        go_dme(B, pen, C, 16.4); B.put('x', pen); B.arc('x', C, 16.4, 331, rad(B, C, fix), 'R')

    def ma36_arc(B, m, crs, fix):   # 左 HDG166 → CBE R211 → 左旋回 16.4DME ARC（反時計回り）で fix
        pen = B.pen(m, crs); pen.straight(0.8); pen.R = 1.3; hdg_icpt(B, pen, 166, 'L', C, 211, 8)
        go_dme(B, pen, C, 16.4); B.put('x', pen); B.arc('x', C, 16.4, 211, rad(B, C, fix), 'L')

    # ---- 進入
    B = Proc(D, A, 'APP', 'ILS X or LOC X RWY18 CAT II', var=V)
    B.line('m', 'MINEL', 'MALUS'); B.line('m', 'MOANA', 'MALUS'); B.line('m', 'MALUS', 'RALPH', t18); ma18(B, t18)
    labs(B, {'MINEL': 'IAF 3500', 'MOANA': 'IAF 3500', 'MALUS': 'IF', 'RALPH': 'FAF', 'PRADA': '', 'CBE': '3000'}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY18 CAT II', var=V)
    h_cbe18(B); pen = B.tear(C, 331, 7.5, 'R', 177, t18, R=1.5); pen.go(B.p('FENDI')); pen.go(t18); B.put('m', pen); ma18(B, t18)
    labs(B, {'CBE': 'IAF 3000', 'FENDI': 'FAF 1700', 'PRADA': ''}); done(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY36 CAT II & CAT III', var=V)
    h_cbe36(B); B.line('m', C, B.rd(C, 211, 11.0))
    r = arc_to_line(B, 'm', C, 11.0, 211, 'L', t36, 177); B.line('m', B.rd(C, r, 11.0), 'YUUNO', 'PRADA', t36); ma36(B, t36)
    labs(B, {'CBE': 'IAF 3000', 'YUUNO': 'IF', 'PRADA': 'FAF', 'RALPH': ''}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY18 CAT II', var=V)
    h_quest(B); B.line('m', 'QUEST', 'ORVIL', t18); ma18_arc(B, t18, 177, 'QUEST')
    labs(B, {'QUEST': 'IF 4000', 'ORVIL': 'FAF', 'D11.0': ('4000', B.rd(C, 331, 11.0))}); done(B)

    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY36 CAT II & CAT III', var=V)
    h_probe(B); B.line('m', 'PROBE', 'WILBA', t36); ma36_arc(B, t36, 357, 'PROBE')
    labs(B, {'PROBE': 'IF 4000', 'WILBA': 'FAF', 'D11.0': ('4000', B.rd(C, 211, 11.0))}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY18', var=V)
    m = B.rd(C, 358, 1.0); h_poker(B); B.line('m', 'POKER', 'ELSAH', 'SUVEN', m)
    pen = B.pen(m, 178); pen.go(B.p(C)); B.put('x', pen); ma18_arc(B, B.p(C), 178, 'POKER')
    labs(B, {'POKER': 'IAF 4000', 'ELSAH': 'IF 3500', 'SUVEN': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR RWY36', var=V)
    m = B.rd(C, 175, 0.9); h_pixie(B); B.line('m', 'PIXIE', 'NIMOH', 'DOLLY', m)
    pen = B.pen(m, 355); pen.go(B.p(C)); B.put('x', pen); ma36_arc(B, B.p(C), 355, 'PIXIE')
    labs(B, {'PIXIE': 'IAF 4000', 'NIMOH': 'IF 3500', 'DOLLY': 'FAF', 'MAPt': ('D0.9', m)}); done(B)

    # ---- SID
    def s18(B):           # RWY18：CBE R182 を 7.0DME → 右旋回 9.0DME ARC（時計回り）→ R251 で CBE
        pen = B.dep('18', 0.3, R=1.3); icpt(B, pen, C, 182, 3); go_dme(B, pen, C, 7.0); B.put('m', pen)
        B.line('m', B.rd(C, 182, 7.0), B.rd(C, 194, 9.0))   # 右旋回して 9.0DME ARC に乗る
        B.arc('m', C, 9.0, 194, 251, 'R'); B.line('m', B.rd(C, 251, 9.0), C)

    def s36(B, r_to, st_to=True):   # RWY36：左 HDG260 → KCC R214 を CBE R256 まで → 左旋回 9.0DME ARC（反時計回り）
        pen = B.dep('36', 0.8, R=1.3); hdg_icpt(B, pen, 260, 'L', K, 214, 15); pen.go(B.rd(C, 256, 9.0)); B.put('m', pen)
        B.arc('m', C, 9.0, 256, r_to, 'L')
        if st_to: B.line('m', B.rd(C, r_to, 9.0), C)

    def s18_south(B):     # RWY18：CBE R182 を 13.6DME → 左旋回 16.0DME ARC（反時計回り）
        pen = B.dep('18', 0.3, R=1.3); icpt(B, pen, C, 182, 3); go_dme(B, pen, C, 13.6); B.put('m', pen)
        B.line('m', B.rd(C, 182, 13.6), B.rd(C, 171, 16.0))   # 左旋回して 16.0DME ARC に乗る

    B = Proc(D, A, 'SID', 'CASTLE', var=V)
    s18(B); s36(B, 199); B.line('m', C, K); labs(B, {'CBE': '≥7000', 'KCC': ''}); done(B)
    B = Proc(D, A, 'SID', 'FOREST', var=V)
    s18(B); s36(B, 199); B.line('m', C, 'MORIZ'); labs(B, {'CBE': '≥7000', 'MORIZ': ''}); done(B)
    B = Proc(D, A, 'SID', 'HIKNE  IKAROS', var=V)
    pen = B.dep('18', 0.8, R=1.3); hdg_icpt(B, pen, 359, 'R', C, 314, 10); pen.go(B.p('HIKNE')); B.put('m', pen)
    pen = B.dep('36', 0.3, R=1.3); icpt(B, pen, C, 351, 3); go_dme(B, pen, C, 6.0); hdg_icpt(B, pen, 270, 'L', C, 314, 15); pen.go(B.p('HIKNE')); B.put('m', pen)
    s18(B); s36(B, 199); B.line('t', C, 'HIKNE'); B.line('t', 'HIKNE', 'KOSEI', 'YME')
    labs(B, {'HIKNE': '', 'KOSEI': '', 'YME': '', 'CBE': '≥7000'}); done(B)
    B = Proc(D, A, 'SID', 'ESPAN', var=V)
    pen = B.dep('18', 0.8, R=1.3); hdg_icpt(B, pen, 215, 'R', C, 203, 6); pen.go(B.p('FTAMI')); B.put('m', pen)
    s36(B, 203, False); B.line('m', B.rd(C, 203, 9.0), 'FTAMI', 'ESPAN'); B.line('t', 'ESPAN', 'KEC')
    labs(B, {'FTAMI': '', 'ESPAN': '', 'KEC': ''}); done(B)
    B = Proc(D, A, 'SID', 'MODEL', var=V)
    s18_south(B); B.arc('m', C, 16.0, 171, 115, 'L'); B.line('m', B.rd(C, 115, 16.0), 'MODEL')
    s36(B, 115, False); B.line('m', B.rd(C, 115, 9.0), B.rd(C, 115, 16.0))
    labs(B, {'MODEL': '', 'D13.6': ('≥3500', B.rd(C, 182, 13.6))}); done(B)

    def kcc180(B):        # 16.0DME ARC（反時計回り）を KCC R180 の線まで
        return arc_to_line(B, 'm', C, 16.0, 171, 'L', K, 180)

    B = Proc(D, A, 'SID', 'MORIZ', var=V)
    s18_south(B); r = kcc180(B); B.line('m', B.rd(C, r, 16.0), 'ANJYO', 'MORIZ')
    pen = B.dep('36', 0.3, R=1.3); icpt(B, pen, C, 351, 3); go_dme(B, pen, C, 12.0); B.put('m', pen)
    B.line('m', B.rd(C, 351, 12.0), B.rd(C, 4, 14.0)); B.arc('m', C, 14.0, 4, 67, 'R'); B.line('m', B.rd(C, 67, 14.0), 'ANJYO')
    labs(B, {'ANJYO': '', 'MORIZ': ''}); done(B)
    B = Proc(D, A, 'SID', 'NAGOYA', var=V)
    s18_south(B); r = kcc180(B); B.line('m', B.rd(C, r, 16.0), K)
    pen = B.dep('36', 0.3, R=1.3); icpt(B, pen, C, 351, 3); go_dme(B, pen, C, 12.0); pen.R = 1.5; pen.direct(B.p(K), 'R'); B.put('m', pen)
    labs(B, {'KCC': ''}); done(B)
    B = Proc(D, A, 'SID', '', var=V)      # トランジション（KROBE・GOHEI・CHAUS・ENSYU）
    B.line('t', K, 'STRAW', 'KROBE'); B.line('t', K, 'SOBAR', 'GOHEI'); B.line('t', 'MORIZ', 'TSUGU', 'CHAUS'); B.line('t', 'MODEL', 'ENSYU')
    labs(B, {'KCC': '', 'STRAW': 'FL200', 'KROBE': '', 'SOBAR': 'FL200', 'GOHEI': '', 'MORIZ': '', 'TSUGU': '', 'CHAUS': 'FL190', 'MODEL': '', 'ENSYU': ''}); done(B)

    # ---- STAR（21.0DME ARC）
    ent = [('CARDS', 225), ('CHESS', 340), ('SWING', 42), ('SLIDE', 56), ('TRIKE', 106), ('BIWWA', 308)]
    for nm, endfix, turns in (('NORTH', 'QUEST', {'CARDS': 'R', 'CHESS': 'R', 'SWING': 'L', 'SLIDE': 'L', 'TRIKE': 'L', 'BIWWA': 'R'}),
                              ('SOUTH', 'PROBE', {'CARDS': 'L', 'CHESS': 'L', 'SWING': 'R', 'SLIDE': 'R', 'TRIKE': 'R', 'BIWWA': 'L'})):
        B = Proc(D, A, 'STAR', nm, var=V)
        re_ = rad(B, C, endfix)
        for f, r0 in ent:
            B.line('m', f, B.rd(C, r0, 21.0)); B.arc('m', C, 21.0, r0, re_, turns[f])
        B.line('m', B.rd(C, re_, 21.0), endfix)
        alt = 'POKER' if nm == 'NORTH' else 'PIXIE'
        B.line('t', B.rd(C, re_, 21.0), alt)
        (h_quest if nm == 'NORTH' else h_probe)(B)
        # 入口フィックスの待機（チャートの図より：D33/D39→+6NM 等）
        for f, inb, tn, lg in (('CARDS', 45, 'R', 6.0), ('CHESS', 160, 'R', 6.0), ('SWING', 222, 'L', 6.0),
                               ('SLIDE', 236, 'R', 6.0), ('TRIKE', 286, 'R', 6.0), ('BIWWA', 128, 'R', 5.9)):
            B.hold(f, inb, tn, lg)
        labs(B, dict({f: '' for f, _ in ent}, **{endfix: '', alt: ''})); done(B)


# ------------------------------------------------------------------ RJNA 名古屋（小牧）
def rjna(D):
    V = -8
    A = 'RJNA'
    K = 'KCC'

    def h(B): B.hold(K, 113, 'R', 3.5)

    def ma230(B, m, crs, hdg, turn):   # HDG で KCC R230 に乗り 6.0DME → 左旋回 KCC 直行
        pen = B.pen(m, crs); pen.straight(0.6); pen.R = 1.2; hdg_icpt(B, pen, hdg, turn, K, 230, 8)
        go_dme(B, pen, K, 6.0); pen.R = 1.3; pen.direct(B.p(K), 'L'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('34')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY34', var=V)
    h(B); pen = B.tear(K, 143, 10.5, 'R', 341, t, R=1.5); pen.go(B.p('DOALA')); pen.go(t); B.put('m', pen); ma230(B, t, 341, 185, 'L')
    labs(B, {'KCC': 'IAF 3000', 'DOALA': 'FAF 1867'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY34', var=V)
    B.hold('EXPOH', 339, 'L', 6.1); B.line('m', 'EXPOH', 'DOALA', t); ma230(B, t, 341, 185, 'L')   # EXPOH D10.9→D17.0 KCC
    labs(B, {'EXPOH': 'IF 1900', 'DOALA': 'FAF 1867', 'KCC': '3000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY34', var=V)
    m = B.rd(K, 157, 1.5)
    h(B); pen = B.tear(K, 142, 10.5, 'R', 337, K, R=1.5); pen.go(B.p('EMITT')); pen.go(m); B.put('m', pen); ma230(B, m, 337, 185, 'L')
    labs(B, {'KCC': 'IAF 3000', 'EMITT': 'FAF 1698', 'MAPt': ('D1.5', m)}); done(B)

    def yadar(B):         # KCC から R302 → 12.0DME ARC（時計回り）で YADAR → 161 で RAIKO → KCC
        B.line('m', K, B.rd(K, 302, 12.0)); B.arc('m', K, 12.0, 302, rad(B, K, 'YADAR'), 'R'); B.line('m', 'YADAR', 'RAIKO', K)

    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    B.hold('SHATI', 271, 'L', 9.0); B.line('m', 'SHATI', K); yadar(B)   # SHATI D10.0→D19.0 KCC
    pen = B.pen(K, 161); pen.R = 1.2; pen.turn_to_hdg(B.t(131), 'L'); icpt(B, pen, K, 131, 3); go_dme(B, pen, K, 15.0); B.put('x', pen)
    B.arc('x', K, 15.0, 131, 91, 'L'); B.line('x', B.rd(K, 91, 15.0), 'SHATI')
    labs(B, {'SHATI': 'IAF 4100', 'YADAR': 'IF', 'RAIKO': 'FAF', 'KCC': 'MAPt'}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    B.hold(K, 313, 'R', 3.5); yadar(B)
    pen = B.pen(K, 161); pen.straight(0.5); pen.R = 1.2; hdg_icpt(B, pen, 275, 'R', K, 230, 8); go_dme(B, pen, K, 6.0); pen.R = 1.3; pen.direct(B.p(K), 'L'); B.put('x', pen)
    labs(B, {'YADAR': 'IF', 'RAIKO': 'FAF', 'KCC': 'MAPt 3000'}); done(B)

    def out(B, radial, n16='L', n34='R'):
        r = B.rd(K, radial, 5.0)
        pen = B.dep('16', 1.0, R=1.2); pen.direct(r, n16); B.put('m', pen)
        pen = B.dep('34', 1.0, R=1.2); pen.direct(r, n34); B.put('m', pen)
        return r

    B = Proc(D, A, 'SID', 'HOUBA', var=V)
    pen = B.dep('16', 0.5, R=1.0); hdg_icpt(B, pen, 349, 'L', K, 34, 10); pen.go(B.p('HOUBA')); B.put('m', pen)   # 左 HDG349 → R034
    pen = B.dep('34', 1.0, R=1.0); hdg_icpt(B, pen, 79, 'R', K, 34, 10); pen.go(B.p('HOUBA')); B.put('m', pen)    # 右 HDG079 → R034
    B.line('t', 'HOUBA', 'STRAW', 'KROBE', 'GTC')
    labs(B, {'HOUBA': '', 'STRAW': 'FL200', 'KROBE': '', 'GTC': ''}); done(B)
    B = Proc(D, A, 'SID', 'MORIZ', var=V)
    pen = B.dep('16', 0.5, R=1.0); hdg_icpt(B, pen, 120, 'L', K, 137, 8); pen.go(B.p('MORIZ')); B.put('m', pen)   # 左旋回で R137
    pen = B.dep('34', 1.0, R=1.0); hdg_icpt(B, pen, 182, 'R', K, 137, 12); pen.go(B.p('MORIZ')); B.put('m', pen)  # 右 HDG182 → R137
    B.line('t', 'MORIZ', 'LHT'); B.line('t', 'MORIZ', 'TSUGU', 'CHAUS'); B.line('t', 'TSUGU', 'MUGEN', 'ALPUS')
    B.arc('t', 'CBE', 23.9, 67, 205, 'R'); B.line('t', B.rd('CBE', 205, 23.9), 'SHIMA')
    labs(B, {'MORIZ': '7000', 'LHT': '', 'TSUGU': '', 'CHAUS': '', 'MUGEN': '', 'ALPUS': '', 'SHIMA': ''}); done(B)
    B = Proc(D, A, 'SID', 'NAGOYA', var=V)
    pen = B.dep('16', 1.0, R=1.2); pen.direct(B.p(K), 'L'); B.put('m', pen)
    pen = B.dep('34', 1.5, R=1.2); pen.direct(B.p(K), 'R'); B.put('m', pen)
    pen = B.dep('16', 0.3, R=1.2); go_dme(B, pen, K, 3.5); pen.direct(B.p(K), 'R'); B.put('t', pen)
    pen = B.dep('34', 1.5, R=1.2); pen.direct(B.p(K), 'L'); B.put('t', pen)
    labs(B, {'KCC': '≥3000'}); done(B)
    B = Proc(D, A, 'SID', 'TALMI', var=V)
    pen = B.dep('16', 0.3, R=1.3); go_dme(B, pen, K, 3.5); hdg_icpt(B, pen, 4, 'R', K, 319, 10); pen.go(B.p('TALMI')); B.put('m', pen)
    pen = B.dep('34', 1.0, R=1.0); hdg_icpt(B, pen, 300, 'L', K, 319, 10); pen.go(B.p('TALMI')); B.put('m', pen)
    labs(B, {'TALMI': ''}); done(B)

    B = Proc(D, A, 'STAR', 'EXPOH', var=V)
    B.arc('m', K, 18.4, rad(B, K, 'SWING'), 159, 'R'); B.line('m', B.rd(K, 159, 18.4), 'EXPOH')
    r = arc_to_line(B, 'm', 'CBE', 24.0, 205, 'L', K, 159); B.line('m', 'SHIMA', B.rd('CBE', 205, 24.0))
    B.line('m', B.rd('CBE', r, 24.0), 'EXPOH')
    labs(B, {'SWING': '', 'SHIMA': '', 'EXPOH': '≥2500'}); done(B)


# ------------------------------------------------------------------ RJNG 岐阜
def rjng(D):
    V = -8
    A = 'RJNG'
    G = 'GFT'
    fill_rw(D, A)
    B = Proc(D, A, 'APP', 'TACAN RWY28', var=V)
    B.hold('MEIHO', 176, 'R', 6.0); m = B.rd(G, 95, 1.7)   # D13→D19 GFT
    B.arc('m', G, 13.0, 356, 95, 'R'); B.line('m', B.rd(G, 95, 13.0), 'KANII', m)
    pen = B.pen(m, 275); pen.go(B.p(G)); pen.straight(2.5); pen.R = 1.3; pen.turn_to_hdg(B.t(60), 'R'); icpt(B, pen, G, 31, 6)
    go_dme(B, pen, G, 12.0); B.put('x', pen); B.line('x', B.rd(G, 31, 12.0), B.rd(G, 26, 13.0))   # R031 → 左旋回で 13DME ARC（反時計回り）
    B.arc('x', G, 13.0, 26, 356, 'L')
    labs(B, {'MEIHO': 'IAF 6000', 'KANII': '', 'MAPt': ('D1.7', m)}); done(B)

    def dep10(B, nm=7.0):
        pen = B.dep('10', 0.3, R=1.3); go_dme(B, pen, G, nm); return pen

    def dep28(B, nm=6.0):
        pen = B.dep('28', 0.3, R=1.3); go_dme(B, pen, G, nm); return pen

    B = Proc(D, A, 'SID', 'HOUBA  IBUKI', var=V)
    pen = dep10(B); hdg_icpt(B, pen, 360, 'L', G, 45, 15); pen.go(B.p('HOUBA')); B.put('m', pen)
    pen = dep28(B); hdg_icpt(B, pen, 90, 'R', G, 45, 15); pen.go(B.p('HOUBA')); B.put('m', pen)
    pen = dep10(B); hdg_icpt(B, pen, 264, 'L', G, 309, 15); pen.go(B.p('IBUKI')); B.put('m', pen)
    pen = dep28(B); hdg_icpt(B, pen, 354, 'R', G, 309, 15); pen.go(B.p('IBUKI')); B.put('m', pen)
    labs(B, {'HOUBA': '', 'IBUKI': ''}); done(B)
    B = Proc(D, A, 'SID', 'NAGOYA', var=V)
    pen = dep10(B); pen.R = 1.5; pen.direct(B.p('KCC'), 'R'); B.put('m', pen)
    pen = dep28(B); pen.R = 1.5; pen.direct(B.p('KCC'), 'L'); B.put('m', pen)
    labs(B, {'KCC': '≥3000'}); done(B)
    B = Proc(D, A, 'SID', 'TRANSITION', var=V)
    ri = rad(B, 'KCC', 'IBUKI')
    B.arc('t', 'KCC', 29.5, ri, 262, 'L'); B.line('t', B.rd('KCC', 262, 29.5), 'ADGUN')
    B.arc('t', 'KCC', 29.5, ri, 348, 'R'); B.line('t', B.rd('KCC', 348, 29.5), 'OHNNO')
    B.line('t', 'HOUBA', 'STRAW', 'KROBE', 'GTC'); B.line('t', 'KCC', 'ALPUS')
    labs(B, {'IBUKI': '', 'ADGUN': '', 'OHNNO': '', 'HOUBA': '', 'STRAW': 'FL200', 'KROBE': '', 'GTC': '', 'KCC': '', 'ALPUS': ''}); done(B)


# ------------------------------------------------------------------ RJNH 浜松
def rjnh(D):
    V = -8
    A = 'RJNH'
    L = 'LHT'
    fill_rw(D, A)

    def h_vepup(B): B.hold('VEPUP', 345, 'R', 5.0)
    def h_ekovi(B): B.hold('EKOVI', 45, 'R', 5.0)

    def arcs(B, rto, turn_v, turn_e):
        h_vepup(B); h_ekovi(B)
        B.line('m', 'VEPUP', B.rd(L, 165, 13.0)); B.arc('m', L, 13.0, 165, rto, turn_v)
        B.arc('m', L, 13.0, 225, rto, turn_e)

    B = Proc(D, A, 'APP', 'TACAN RWY 09', var=V)
    m = B.rd(L, 284, 1.5); rd_ = rad(B, L, 'DOGAT')
    arcs(B, rd_, 'R', 'R'); B.line('m', 'DOGAT', 'OVTIV', m)
    pen = B.pen(m, 104); pen.go(B.p(L)); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 210, 'R', L, 165, 8); pen.go(B.p('VEPUP')); B.put('x', pen)
    labs(B, {'VEPUP': 'IAF 3000', 'EKOVI': 'IAF 3000', 'DOGAT': 'IF', 'OVTIV': 'FAF 2036', 'MAPt': ('D1.5', m)}); done(B)
    B = Proc(D, A, 'APP', 'TACAN RWY 27', var=V)
    m = B.rd(L, 89, 1.0); rv = rad(B, L, 'VAPLO')
    arcs(B, rv, 'L', 'L'); B.line('m', 'VAPLO', 'GOVSO', m)
    pen = B.pen(m, 269); pen.go(B.p(L)); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 190, 'L', L, 225, 8); pen.go(B.p('EKOVI')); B.put('x', pen)
    labs(B, {'VEPUP': 'IAF 3000', 'EKOVI': 'IAF 3000', 'VAPLO': 'IF', 'GOVSO': 'FAF 1990', 'MAPt': ('D1.0', m)}); done(B)

    def two(B, h09, h27, radial):
        P = []
        pen = B.dep('09', 0.3, R=1.3); go_dme(B, pen, L, 3.4); hdg_icpt(B, pen, h09, 'R', L, radial, 15); P.append(pen)
        pen = B.dep('27', 0.3, R=1.3); go_dme(B, pen, L, 4.0); hdg_icpt(B, pen, h27, 'L', L, radial, 15); P.append(pen)
        return P

    B = Proc(D, A, 'SID', 'HAMAMATSU REVERSAL', var=V)
    for pen in two(B, 265, 175, 220):
        go_dme(B, pen, L, 20.0); pen.R = 2.0; pen.direct(B.p(L), 'L'); B.put('m', pen)
    B.line('t', L, 'CHAUS'); B.line('t', L, 'MIKKA')
    labs(B, {'LHT': '', 'CHAUS': 'FL190', 'MIKKA': ''}); done(B)
    B = Proc(D, A, 'SID', 'KOWA', var=V)
    for pen in two(B, 270, 180, 225):
        go_dme(B, pen, L, 30.0); B.put('m', pen)
    B.line('m', B.rd(L, 225, 30.0), 'XMT'); labs(B, {'D30.0': ('', B.rd(L, 225, 30.0)), 'XMT': ''}); done(B)
    B = Proc(D, A, 'SID', 'OSHIMA', var=V)
    for pen in two(B, 201, 111, 156):
        pen.go(B.p('LELIN')); B.put('m', pen)
    B.line('m', 'LELIN', 'XAC'); labs(B, {'LELIN': '', 'XAC': ''}); done(B)


# ------------------------------------------------------------------ RJNS 静岡
def rjns(D):
    V = -8
    A = 'RJNS'
    S = 'SZE'

    def h_sze(B): B.hold(S, 117, 'L', 3.5)
    def h_ohcha(B): B.hold('OHCHA', 300, 'L', 6.0)   # D14.0→D20.0 SZE、アウトバウンドは南側

    def r161(B, m, crs, nm):     # 左 HDG116 → SZE R161
        pen = B.pen(m, crs); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 116, 'L', S, 161, 8); go_dme(B, pen, S, nm); return pen

    t = Proc(D, A, 'APP', '', var=V).thr('30')

    def ma_ils(B):
        pen = r161(B, t, 300, 14.0); B.put('x', pen); B.arc('x', S, 14.0, 161, 120, 'L'); h_ohcha(B)

    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY30', var=V)
    h_sze(B); pen = B.tear(S, 136, 11.5, 'L', 300, t, R=1.5); pen.go(B.p('KAMRU')); pen.go(t); B.put('m', pen); ma_ils(B)
    labs(B, {'SZE': 'IAF 7000', 'KAMRU': 'FAF', 'OHCHA': '4000'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY30', var=V)
    h_ohcha(B); B.line('m', 'OHCHA', 'KAMRU', t); ma_ils(B)
    labs(B, {'OHCHA': 'IF 4000', 'KAMRU': 'FAF'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY30', var=V)
    m = B.rd(S, 125, 1.0)
    h_sze(B); pen = B.tear(S, 140, 11.5, 'L', 305, S, R=1.5); pen.go(B.p('ENPOM')); pen.go(m); B.put('m', pen)
    pen = B.pen(m, 305); pen.go(B.p(S)); pen.h = B.t(305); B.put('x', pen)
    pen = r161(B, B.p(S), 305, 10.0); pen.R = 1.5; pen.direct(B.p(S), 'L'); B.put('x', pen)
    labs(B, {'SZE': 'IAF 7000', 'ENPOM': 'FAF 2054', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'SID', 'SHIZUOKA REVERSAL', var=V)
    pen = B.dep('12', 1.0, R=1.2); hdg_icpt(B, pen, 200, 'R', S, 161, 8); go_dme(B, pen, S, 14.0); pen.R = 2.0; pen.direct(B.p(S), 'L'); B.put('m', pen)
    pen = B.dep('30', 1.0, R=1.2); hdg_icpt(B, pen, 116, 'L', S, 161, 8); go_dme(B, pen, S, 14.0); pen.R = 2.0; pen.direct(B.p(S), 'L'); B.put('m', pen)
    B.line('t', S, 'CHAUS'); labs(B, {'SZE': '≥7000', 'CHAUS': ''}); done(B)

    B = Proc(D, A, 'STAR', 'ENSYU', var=V)
    pen = B.pen('ENSYU', None); pen.h = brg(B.p('KCC'), B.p('ENSYU'))
    go_dme(B, pen, S, 30.0, 80); B.put('m', pen)
    r0 = (brg(B.p(S), pen.p) - V) % 360
    B.arc('m', S, 30.0, r0, 120, 'L'); B.line('m', 'SUZKI', 'OHCHA')
    B.hold('ENSYU', 136, 'R', 8.1); B.hold('SUZKI', 300, 'L', 5.0)   # チャートの待機は ENSYU と SUZKI
    labs(B, {'ENSYU': 'FL150', 'SUZKI': '', 'OHCHA': '≥4000'}); done(B)


# ------------------------------------------------------------------ RJNY 静浜（CAT H を含む）
def rjny(D):
    V = -8
    A = 'RJNY'
    Y = 'YZT'
    fill_rw(D, A)

    def h_pikum(B): B.hold('PIKUM', 280, 'R', 5.0)   # D15→D20 YZT
    def h_udoku(B): B.hold('UDOKU', 351, 'R', 5.0)
    def h_rilgi(B): B.hold('RILGI', 241, 'R', 5.0)

    m = Proc(D, A, 'APP', '', var=V).rd(Y, 100, 1.0)

    def fin(B):
        B.line('m', 'IDALU', 'OKADO', m)
        pen = B.pen(m, 280); pen.go(B.rd(Y, 280, 1.0)); pen.R = 1.3; hdg_icpt(B, pen, 145, 'R', Y, 100, 8); pen.go(B.p('PIKUM')); B.put('x', pen); h_pikum(B)

    ri = rad(Proc(D, A, 'APP', '', var=V), Y, 'IDALU')
    B = Proc(D, A, 'APP', 'TACAN X RWY27', var=V)
    h_udoku(B); B.line('m', 'UDOKU', B.rd(Y, 171, 11.0)); B.arc('m', Y, 11.0, 171, ri, 'L'); fin(B)
    labs(B, {'UDOKU': 'IAF 3000', 'IDALU': 'IF', 'OKADO': 'FAF', 'MAPt': ('D1.0', m), 'PIKUM': '4000'}); done(B)
    B = Proc(D, A, 'APP', 'TACAN Y RWY27', var=V)
    h_rilgi(B); B.line('m', 'RILGI', B.rd(Y, 61, 11.0)); B.arc('m', Y, 11.0, 61, ri, 'R'); fin(B)
    labs(B, {'RILGI': 'IAF 4500', 'IDALU': 'IF', 'OKADO': 'FAF', 'MAPt': ('D1.0', m), 'PIKUM': '4000'}); done(B)
    B = Proc(D, A, 'APP', 'TACAN Z RWY27', var=V)
    B.line('m', 'PIKUM', 'IDALU'); fin(B)
    labs(B, {'PIKUM': 'IAF 4000', 'IDALU': 'IF', 'OKADO': 'FAF', 'MAPt': ('D1.0', m)}); done(B)

    B = Proc(D, A, 'APP', 'VOR A', var=V)
    S = 'SZE'; mv = B.rd(S, 99, 6.3); B.hold(S, 118, 'L', 3.5)
    pen = B.tear(S, 118, 12.5, 'L', 279, 'ODENN', R=1.5); pen.go(B.p('ODENN')); pen.go(mv); B.put('m', pen)
    B.line('x', mv, S); labs(B, {'SZE': 'IAF 4000', 'ODENN': 'FAF', 'MAPt': ('D6.3', mv)}); done(B)

    B = Proc(D, A, 'SID', '', var=V)
    pen = B.dep('09', 0.5, R=1.2); icpt(B, pen, Y, 104, 3); B.put('m', pen)
    pen = B.dep('27', 0.8, R=1.2); hdg_icpt(B, pen, 149, 'R', Y, 104, 10); B.put('m', pen)
    B.line('m', B.rd(Y, 104, 5.0), 'XAC'); d13 = B.rd(Y, 104, 13.0)
    pen = B.pen(d13, 104); pen.R = 2.0; pen.direct(B.p(Y), 'L'); B.put('t', pen)
    labs(B, {'XAC': '', 'D13.0': ('', d13)}); done(B)

    B = Proc(D, A, 'STAR', '', var=V)
    B.line('m', Y, B.rd(Y, 31, 15.0)); B.arc('m', Y, 15.0, 31, 61, 'R'); B.line('m', B.rd(Y, 61, 15.0), 'RILGI')
    B.line('m', Y, B.rd(Y, 141, 15.0)); B.arc('m', Y, 15.0, 141, 171, 'R'); B.line('m', B.rd(Y, 171, 15.0), 'UDOKU')
    labs(B, {'YZT': '', 'RILGI': '≥5000', 'UDOKU': '≥3000'}); done(B)


# ------------------------------------------------------------------ RJNK 小松
def rjnk(D):
    V = -9
    A = 'RJNK'
    K = 'KMC'

    def h(B): B.hold(K, 233, 'R', 3.5)

    def ma(B, m, crs):          # HDG063（R055）→ 左旋回 KMC R035 を 7.0DME → 左旋回 KMC 直行
        pen = B.pen(m, crs); pen.straight(0.8); pen.R = 1.2; hdg_icpt(B, pen, 15, 'L', K, 35, 6)
        go_dme(B, pen, K, 7.0); pen.R = 1.3; pen.direct(B.p(K), 'L'); B.put('x', pen); h(B)

    def ma_puben(B, m):
        pen = B.pen(m, 59); pen.straight(1.0); pen.R = 1.2; hdg_icpt(B, pen, 345, 'L', K, 15, 6); pen.go(B.p('PUBEN')); B.put('x', pen)
        B.hold('PUBEN', 195, 'R', 6.0)

    t = Proc(D, A, 'APP', '', var=V).thr('06')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY06', var=V)
    h(B); pen = B.tear(K, 258, 10.5, 'L', 63, t, R=1.5); pen.go(B.p('AMAGO')); pen.go(t); B.put('m', pen); ma(B, t, 63)
    labs(B, {'KMC': 'IAF 4000', 'AMAGO': 'FAF 2000'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY06', var=V)
    B.line('m', 'DAIJO', 'AMAGO', t); ma(B, t, 63)
    labs(B, {'DAIJO': 'IF', 'AMAGO': 'FAF 2000', 'KMC': '4000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY06', var=V)
    m = B.rd(K, 235, 0.7)
    h(B); pen = B.tear(K, 251, 10.5, 'L', 55, K, R=1.5); pen.go(B.p('HERAI')); pen.go(m); B.put('m', pen); ma(B, m, 55)
    labs(B, {'KMC': 'IAF 4000', 'HERAI': 'FAF', 'MAPt': ('D0.7', m)}); done(B)

    B = Proc(D, A, 'APP', 'TACAN A', var=V)
    m = B.rd(K, 20, 1.0); B.hold('UGARA', 200, 'R', 10.0)   # D25→D35 KMC
    B.line('m', 'UGARA', 'KABOL', 'PUSAT', m)
    pen = B.pen(m, 200); pen.straight(0.5); pen.R = 1.0; pen.direct(B.rd(K, 286, 2.0), 'R'); pen.go(B.p('GOZEN')); B.put('x', pen)
    B.hold('GOZEN', 106, 'R', 6.0)   # D10→D16 KMC
    labs(B, {'UGARA': 'IAF 4000', 'KABOL': 'IF', 'PUSAT': 'FAF', 'MAPt': ('D1.0', m), 'GOZEN': '3000'}); done(B)

    m = Proc(D, A, 'APP', '', var=V).rd(K, 239, 0.7)
    B = Proc(D, A, 'APP', 'TACAN Y RWY06', var=V)
    B.hold('SUSLU', 40, 'R', 5.0); B.arc('m', K, 15.0, 220, rad(B, K, 'SUDOP'), 'R'); B.line('m', 'SUDOP', 'ONOSO', m); ma_puben(B, m)
    labs(B, {'SUSLU': 'IAF 5000', 'SUDOP': 'IF', 'ONOSO': 'FAF 2402', 'MAPt': ('D0.7', m), 'PUBEN': '2000'}); done(B)
    B = Proc(D, A, 'APP', 'TACAN Z RWY06', var=V)
    B.hold('GUGOS', 120, 'R', 5.0); B.line('m', 'GUGOS', B.rd(K, 300, 15.0)); B.arc('m', K, 15.0, 300, rad(B, K, 'SUDOP'), 'L')
    B.line('m', 'SUDOP', 'ONOSO', m); ma_puben(B, m)
    labs(B, {'GUGOS': 'IAF 5000', 'SUDOP': 'IF', 'ONOSO': 'FAF 2402', 'MAPt': ('D0.7', m), 'PUBEN': '2000'}); done(B)

    def two(B, h06, h24, radial):
        P = []
        pen = B.dep('06', 0.8, R=1.2); hdg_icpt(B, pen, h06, 'L', K, radial, 15); P.append(pen)
        pen = B.dep('24', 0.8, R=1.2); hdg_icpt(B, pen, h24, 'R', K, radial, 15); P.append(pen)
        return P

    B = Proc(D, A, 'SID', 'NOTO  KOMATSU  KAGA', var=V)
    x = intercept_course(B.p(K), B.t(16), B.p('NTE'), B.t(244))
    for pen in two(B, 331, 61, 16): pen.go(x); B.put('m', pen)
    B.line('m', x, 'NTE')
    for pen in two(B, 306, 36, 351):
        go_dme(B, pen, K, 15.0); pen.R = 2.0; pen.direct(B.p(K), 'L'); B.put('t', pen)
    for pen in two(B, 216, 300, 261): pen.go(B.p('SONBU')); B.put('m', pen)
    B.line('t', 'SONBU', 'OGEKO', 'YME')
    labs(B, {'NTE': '', 'KMC': '', 'SONBU': '', 'OGEKO': '', 'YME': ''}); done(B)


# ------------------------------------------------------------------ RJNT 富山
def rjnt(D):
    V = -8
    A = 'RJNT'
    T = 'TOE'

    def h_toe(B): B.hold(T, 40, 'L', 3.5)
    def h_medic(B): B.hold('MEDIC', 201, 'R', 5.6)

    def ma_medic(B, m):
        pen = B.pen(m, 202); pen.straight(0.5); pen.R = 1.2; hdg_icpt(B, pen, 336, 'L', T, 21, 6); pen.go(B.p('MEDIC')); B.put('x', pen); h_medic(B)

    m = Proc(D, A, 'APP', '', var=V).rd(T, 30, 1.2)
    B = Proc(D, A, 'APP', 'LOC Y RWY 20', var=V)
    h_toe(B); pen = B.tear(T, 5, 10.5, 'R', 202, m, R=1.5); pen.go(B.p('EBUSI')); pen.go(m); B.put('m', pen); ma_medic(B, m)
    labs(B, {'TOE': 'IAF 6000', 'EBUSI': 'FAF 1728', 'MAPt': ('D1.0', m), 'MEDIC': '3000'}); done(B)
    B = Proc(D, A, 'APP', 'LOC Z RWY 20', var=V)
    h_medic(B); B.line('m', 'MEDIC', 'EBUSI', m); ma_medic(B, m)
    labs(B, {'MEDIC': 'IF 3000', 'EBUSI': 'FAF 1728', 'MAPt': ('D1.0', m)}); done(B)
    B = Proc(D, A, 'APP', 'VOR A', var=V)
    mv = B.rd(T, 35, 0.5)
    h_toe(B); pen = B.tear(T, 19, 10.5, 'R', 215, T, R=1.5); pen.go(B.p('GANDO')); pen.go(mv); B.put('m', pen)
    pen = B.pen(mv, 215); pen.straight(0.5); pen.R = 1.2; hdg_icpt(B, pen, 355, 'L', T, 40, 6); go_dme(B, pen, T, 5.0); pen.R = 1.3; pen.direct(B.p(T), 'L'); B.put('x', pen)
    labs(B, {'TOE': 'IAF 6000', 'GANDO': 'FAF 1700'}); done(B)

    B = Proc(D, A, 'SID', 'IKUJI', var=V)
    pen = B.dep('02', 0.3, R=1.2); icpt(B, pen, T, 10, 3); go_dme(B, pen, T, 7.0); B.put('m', pen)
    pen = B.dep('20', 0.8, R=1.2); hdg_icpt(B, pen, 55, 'R', T, 10, 8); go_dme(B, pen, T, 7.0); B.put('m', pen)
    pen = B.pen(B.rd(T, 10, 7.0), 10); pen.R = 1.3; hdg_icpt(B, pen, 85, 'R', T, 40, 15); pen.go(B.p('IKUJI')); B.put('m', pen)
    B.line('t', 'IKUJI', 'HISUI'); labs(B, {'IKUJI': '', 'HISUI': ''}); done(B)
    B = Proc(D, A, 'SID', 'URUSI REVERSAL', var=V)
    pen = B.dep('02', 0.8, R=1.2); hdg_icpt(B, pen, 320, 'L', T, 352, 8); pen.go(B.p('NANAO')); B.put('m', pen)
    pen = B.dep('20', 0.8, R=1.2); hdg_icpt(B, pen, 37, 'R', T, 352, 8); pen.go(B.p('NANAO')); B.put('m', pen)
    pen = B.pen('NANAO', 352); pen.R = 1.8; pen.turn_to_hdg(B.t(150), 'R'); inb_icpt(B, pen, 150, 'R', T, 10, 15)   # 右旋回で R010 を TOE へ
    go_dme(B, pen, T, 14.5); pen.R = 1.8; pen.direct(B.p('URUSI'), 'R'); B.put('m', pen)                         # D14.5 から KMC R061 で URUSI
    labs(B, {'NANAO': '', 'URUSI': ''}); done(B)
    B = Proc(D, A, 'STAR', 'OHANA  TOYAMA', var=V)
    B.line('m', 'OHANA', 'MEDIC'); pen = B.pen('URUSI', 352); pen.go(B.rd(T, 352, 14.5)); pen.R = 2.0; pen.direct(B.p('MEDIC'), 'R'); B.put('m', pen)
    B.hold('NOBEL', 201, 'R', 6.0)   # STAR の待機は NOBEL（MEDIC の待機は廃止）
    labs(B, {'OHANA': '', 'NOBEL': '', 'URUSI': '', 'MEDIC': '≥3000'}); done(B)


# ------------------------------------------------------------------ RJNW 能登
def rjnw(D):
    V = -9
    A = 'RJNW'
    N = 'NTE'

    def h(B, inb=58): B.hold(N, inb, 'R', 3.5)

    def ma25(B, m):
        pen = B.pen(m, 255); pen.straight(3.5); pen.R = 1.5; pen.direct(B.p(N), 'L'); B.put('x', pen); h(B)

    t = Proc(D, A, 'APP', '', var=V).thr('25')
    B = Proc(D, A, 'APP', 'ILS Y or LOC Y RWY25', var=V)
    h(B); pen = B.tear(N, 58, 10.5, 'R', 255, t, R=1.5); pen.go(B.p('NONOC')); pen.go(t); B.put('m', pen); ma25(B, t)
    labs(B, {'NTE': 'IAF 3000', 'NONOC': 'FAF 2663'}); done(B)
    B = Proc(D, A, 'APP', 'ILS Z or LOC Z RWY25', var=V)
    B.hold('NOPPY', 255, 'L', 5.6); B.line('m', 'NOPPY', 'NONOC', t); ma25(B, t)   # D11.4→D17.0 INT
    labs(B, {'NOPPY': 'IF 3000', 'NONOC': 'FAF 2663', 'NTE': '3000'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY07', var=V)
    h(B, 282); pen = B.tear(N, 282, 9.5, 'L', 84, N, R=1.5); pen.go(B.p('SIZMI')); pen.go(B.p(N)); B.put('m', pen)
    pen = B.pen(N, 84); pen.straight(3.0); pen.R = 1.3; pen.direct(B.p(N), 'R'); B.put('x', pen)
    labs(B, {'NTE': 'IAF MAPt 3000', 'SIZMI': 'FAF 2188'}); done(B)
    B = Proc(D, A, 'APP', 'VOR RWY25', var=V)
    h(B); pen = B.tear(N, 58, 10.5, 'R', 250, N, R=1.5); pen.go(B.p('HALKI')); pen.go(B.p(N)); B.put('m', pen)
    pen = B.pen(N, 250); pen.straight(3.5); pen.R = 1.5; pen.direct(B.p(N), 'L'); B.put('x', pen)
    labs(B, {'NTE': 'IAF MAPt 3000', 'HALKI': 'FAF'}); done(B)

    B = Proc(D, A, 'SID', 'HISUI', var=V)
    pen = B.dep('07', 1.5, R=1.3); hdg_icpt(B, pen, 90, 'R', N, 77, 10); pen.go(B.p('HISUI')); B.put('m', pen)
    pen = B.dep('25', 1.5, R=1.3); hdg_icpt(B, pen, 32, 'L', N, 77, 10); pen.go(B.p('HISUI')); B.put('m', pen)   # 左 HDG032
    labs(B, {'HISUI': ''}); done(B)
    B = Proc(D, A, 'SID', 'URUSI', var=V)
    pen = B.dep('07', 1.5, R=1.3); hdg_icpt(B, pen, 217, 'R', N, 172, 10); pen.go(B.p('URUSI')); B.put('m', pen)   # 右 HDG217
    pen = B.dep('25', 1.5, R=1.3); hdg_icpt(B, pen, 127, 'L', N, 172, 10); pen.go(B.p('URUSI')); B.put('m', pen)   # 左 HDG127
    labs(B, {'URUSI': ''}); done(B)


REGION = [rjgg, rjna, rjng, rjnh, rjns, rjny, rjnk, rjnt, rjnw]


def build(D):
    OUT.clear()
    for f in REGION:
        f(D)
    return OUT
