# ヘリコプター用計器飛行方式（試行運用）を、AIP SUP（2026-12-24 版のまとめ）から各空港に足す。
#   HTML=… CHARTS=…/charts SUP=…/SUP_20261224.pdf python3 sup_copter.py
# 何度流しても同じ結果になる（COPTER の方式は消してから入れ直す）。AIRAC の作り直し（run.sh）のあとにも流す。
# - DB：sid と iac に「COPTER …」の名前で追加。ミニマは CAT H だけ（c.H）。cop=1、sup=SUP 番号。
# - NAV.F：SUP で一時設定された位置通報点（FAF）を追加。
# - PLD：進入復行の文（ブリーフィング用）。
# - CHX と charts/<空港>/SUP_*.webp：SUP のチャートのページ（と試行運用の条件のページ）を画像にして足す。
# - 線（PGEO）は tools/proc/conv_copter.py が作る。
import json, os, re, subprocess, hashlib
from PIL import Image

P = os.environ['HTML']; CH = os.environ.get('CHARTS'); SUP = os.environ.get('SUP')
h = open(P, encoding='utf-8').read()


def get(name):
    i = h.index('const %s=' % name) + len('const %s=' % name); o, e = json.JSONDecoder().raw_decode(h[i:]); return o, i, i + e


def dms(la, lo):
    f = lambda s, n: (int(s[:n]) + int(s[n:n + 2]) / 60 + float(s[n + 2:-1]) / 3600) * (1 if s[-1] in 'NE' else -1)
    return [round(f(la, 2), 5), round(f(lo, 3), 5)]


# 空港ごとの SUP（番号・適用日・条件のページ・チャートのページ）と位置通報点
S = {
    'RJSK': ('NR035/24', '2024-04-18', [9, 13], {'BONGA': ('393704.95N', '1400837.69E')}),
    'RJCB': ('NR038/24', '2024-04-18', [14, 17], {'ATAKU': ('424038.51N', '1431446.42E'), 'ENSIS': ('424639.83N', '1431115.39E')}),
    'RJCK': ('NR058/24', '2024-05-16', [18, 20], {'APOKA': ('430638.05N', '1440923.17E')}),
    'RJSF': ('NR161/24', '2024-09-05', [23, 27], {'ASINA': ('371623.31N', '1402523.54E'), 'HATTO': ('371036.27N', '1402502.97E'), 'YASSI': ('370906.07N', '1402527.63E')}),
    'RJBD': ('NR162/24', '2024-10-01', [28, 31], {'TEPAK': ('334210.77N', '1351926.19E'), 'VENEK': ('333709.28N', '1352524.16E')}),
    'RJOR': ('NR165/24', '2024-09-05', [32, 35], {'IKEBA': ('353205.23N', '1340437.05E')}),
    'RJSI': ('NR188/24', '2024-11-28', [36, 40], {'DUDEM': ('392917.65N', '1410859.83E'), 'ESNAK': ('392345.86N', '1410748.78E')}),
    'RJFM': ('NR082/25', '2025-06-12', [48, 50], {'AKDAN': ('315258.59N', '1313147.46E')}),
    'RJEC': ('NR156/25', '2025-10-02', [57, 61], {'OMLEP': ('434230.18N', '1422454.52E')}),
    'RJNS': ('NR207/25', '2025-10-30', [72, 75], {'RUPIX': ('344610.94N', '1381605.57E')}),
    'RJSA': ('NR018/26', '2026-03-19', [113, 117], {'OSULO': ('404245.31N', '1403906.74E'), 'PONJA': ('404645.83N', '1404557.77E')}),
}


def mins(*rows):
    out = []
    for l, hf, vf, a, v in rows:
        out.append({'l': l, 'hf': hf, 'vf': vf, 'ok': 1, 'c': {'H': [a, v]}})
    return out


ILS = lambda da, rv, mda, rv2: mins(('CAT I', 'DA(H)', 'RVR/CMV', da, rv), ('LOC', 'MDA(H)', 'RVR/CMV', mda, rv2))
VOR = lambda mda, v, vf='CMV': mins(('STRAIGHT-IN', 'MDA(H)', vf, mda, v))

# 進入：空港, 名前, 種類, 滑走路, ページ, ミニマ, FAF, FAF高度, FAF→THR(NM), IAF(VOR), 旋回DME, [out,inb], 待機高度, 復行の文
APP = [
    ('RJSK', 'COPTER ILS X or LOC X RWY28', ['ILS', 'LOC'], '28', 11, ILS('514 (200)', '550', '810 (505)', '1000'), 'KYOWA', 1500, 3.5, 'UWE', 8.5, [112, 286], 4000,
     'Climb to 800FT on HDG286°, via UWE R286 to UWE 4.8DME, turn right, direct to UWE VOR/DME and hold at 4000FT. Contact SHIRAKAMI APP.'),
    ('RJSK', 'COPTER VOR Y RWY10', ['VOR'], '10', 12, VOR('680 (391)', '1200'), 'BONGA', 1305, 2.8, 'UWE', 6.0, [269, 100], 4000,
     'Climb via UWE R100 to UWE 5.0DME, turn right, direct to UWE VOR/DME and hold at 4000FT. Contact SHIRAKAMI APP.'),
    ('RJCB', 'COPTER ILS X or LOC X RWY35', ['ILS', 'LOC'], '35', 15, ILS('705 (200)', '550', '840 (350)', '900'), 'ATAKU', 1500, 2.9, 'OBE', 6.6, [160, 349], 3000,
     'Climb to 900FT on HDG349°, turn right, via OBE R176 to OBE 5.4DME, turn right, direct to OBE VOR/DME and hold at 3000FT. Cross OBE R176/5.4DME at 3000FT. Contact HIDAKA APP.'),
    ('RJCB', 'COPTER VOR Y RWY17', ['VOR'], '17', 16, VOR('860 (390)', '1200'), 'ENSIS', 1404, 2.3, 'OBE', 6.0, [329, 161], 3000,
     'Turn right, climb via OBE R176 to OBE 7.3DME, turn right, direct to OBE VOR/DME and hold at 3000FT. Cross OBE R176/7.3DME at 3000FT. Contact HIDAKA APP.'),
    ('RJCK', 'COPTER ILS W or LOC W RWY17', ['ILS', 'LOC'], '17', 19, ILS('523 (200)', '550', '570 (259)', '800'), 'APOKA', 1600, 3.8, 'TCE', 7.0, [337, 168], 3500,
     'Climb on HDG168° to TCE 5.5DME, turn left, direct to TCE VOR/DME and hold at 3500FT. Contact HIDAKA APP.'),
    ('RJSF', 'COPTER ILS X or LOC X RWY01', ['ILS', 'LOC'], '01', 24, ILS('1400 (200)', '550', '1560 (360)', '900'), 'YASSI', 2500, 3.9, 'FKE', 6.4, [205, 10], 4200,
     'Climb via FKE R008 to 3000FT, turn left, direct to FKE VOR/DME and hold at 4200FT. Contact FUKUSHIMA RADIO.'),
    ('RJSF', 'COPTER VOR RWY01', ['VOR'], '01', 25, VOR('1580 (380)', '900', 'RVR/CMV'), 'HATTO', 2011, 2.4, 'FKE', 6.0, [217, 26], 4200,
     'Climb via FKE R008 to 3000FT, turn left, direct to FKE VOR/DME and hold at 4200FT. Contact FUKUSHIMA RADIO.'),
    ('RJSF', 'COPTER VOR Y RWY19', ['VOR'], '19', 26, VOR('1550 (341)', '1200'), 'ASINA', 1912, 2.1, 'FKE', 6.0, [7, 175], 4000,
     'Climb via FKE R175 to 3000FT, turn right, direct to FKE VOR/DME and hold at 4000FT. Contact FUKUSHIMA RADIO.'),
    ('RJBD', 'COPTER LOC Y RWY15', ['LOC'], '15', 29, mins(('STRAIGHT-IN', 'MDA(H)', 'CMV', '570 (277)', '800')), 'TEPAK', 1171, 2.6, 'NKE', 5.1, [316, 146], 3000,
     'Climb on HDG146° to NKE 3.0DME, turn right, direct to NKE VOR/DME and hold at 3000FT. Contact NANKI RADIO. Missed APCH climb gradient MNM 5.0%.'),
    ('RJBD', 'COPTER VOR RWY33', ['VOR'], '33', 30, VOR('740 (466)', '1500'), 'VENEK', 2331, 3.4, 'NKE', 6.1, [146, 315], 3000,
     'Climb via NKE R315 to NKE 3.0DME, turn left, direct to NKE VOR/DME and hold at 3000FT. Contact NANKI RADIO. Missed APCH climb gradient MNM 5.0%.'),
    ('RJOR', 'COPTER ILS Y or LOC Y RWY10', ['ILS', 'LOC'], '10', 34, ILS('229 (200)', '550', '350 (321)', '900'), 'IKEBA', 1300, 3.8, 'TRE', 7.4, [292, 101], 3000,
     'Climb on HDG101° to 600FT, turn left, via TRE R030 to TRE 5.0DME, turn left, direct to TRE VOR/DME and hold at 3000FT. Contact TOTTORI RADIO.'),
    ('RJSI', 'COPTER ILS X or LOC X RWY20', ['ILS', 'LOC'], '20', 38, ILS('498 (200)', '550', '640 (346)', '900'), 'DUDEM', 1300, 3.0, 'HPE', 6.3, [10, 199], 3000,
     'Climb via HPE R197 to HPE 3.5DME, turn left, direct to HPE VOR/DME and hold at 3000FT. Contact SHIRAKAMI APP.'),
    ('RJSI', 'COPTER VOR Y RWY02', ['VOR'], '02', 39, VOR('670 (387)', '1200'), 'ESNAK', 1107, 1.3, 'HPE', 4.7, [178, 13], 3000,
     'Climb via HPE R013 to HPE 3.5DME, turn right, direct to HPE VOR/DME and hold at 3000FT. Contact SHIRAKAMI APP.'),
    ('RJFM', 'COPTER ILS X or LOC X RWY27', ['ILS', 'LOC'], '27', 49,
     mins(('CAT I', 'DA(H)', 'RVR/CMV', '221 (200)', '1000'), ('LOC', 'MDA(H)', 'RVR/CMV', '270 (251)', '1500'), ('CIRCLING', 'MDA(H)', 'VIS', '520 (501)', '1600')),
     'AKDAN', 1200, 3.5, 'MZE', 6.8, [103, 272], 4500,
     'Climb to 500FT on HDG272°, turn right, via MZE R138 to MZE 6.8DME, turn right, direct to MZE and hold at 4500FT. Contact KAGOSHIMA APP.'),
    ('RJEC', 'COPTER ILS X or LOC X RWY34', ['ILS', 'LOC'], '34', 59, ILS('921 (200)', '550', '1370 (680)', '1200'), 'BOUZU', 2300, 4.7, 'AWE', 7.1, [175, 344], 5000,
     'Climb on HDG344° to 1200FT, turn right to intercept and proceed via AWE R040 to 7.0DME, turn right, direct to AWE VOR/DME and hold at 5000FT. Contact HIDAKA APP. Missed APCH climb gradient MNM 5.0%.'),
    ('RJEC', 'COPTER VOR RWY16', ['VOR'], '16', 60, VOR('1000 (340)', '1200'), 'OMLEP', 2295, 2.0, 'AWE', 5.1, [346, 153], 5000,
     'Climb via AWE R153 to 3000FT, turn right, direct to AWE VOR/DME and hold at 5000FT. Contact HIDAKA APP. Missed APCH climb gradient MNM 5.0%. The final approach airspeed must not exceed 70KIAS.'),
    ('RJNS', 'COPTER ILS X or LOC X RWY30', ['ILS', 'LOC'], '30', 74,
     mins(('CAT I', 'DA(H)', 'RVR/CMV', '613 (200)', '550'), ('LOC', 'MDA(H)', 'RVR/CMV', '670 (257)', '800'), ('CIRCLING', 'MDA(H)', 'VIS', '900 (467)', '1600')),
     'RUPIX', 1600, 3.5, 'SZE', 8.0, [130, 300], 7000,
     'Climb to 1200FT on HDG300°, turn left HDG116° to intercept and proceed via SZE R161 to 7.0DME, turn left, direct to SZE VOR/DME and hold at 7000FT. Contact SHIZUOKA RADIO.'),
    ('RJSA', 'COPTER ILS X or LOC X RWY24', ['ILS', 'LOC'], '24', 115, ILS('864 (200)', '550', '910 (260)', '800'), 'PONJA', 1900, 3.7, 'MRE', 6.3, [50, 241], 3500,
     'Climb on HDG241° to MRE 3.0DME, turn right, direct to MRE VOR/DME and hold at 3500FT. Contact SHIRAKAMI APP.'),
    ('RJSA', 'COPTER VOR X RWY06', ['VOR'], '06', 116, VOR('1140 (490)', '1400', 'RVR/CMV'), 'OSULO', 1456, 1.3, 'MRE', 5.5, [259, 66], 3000,
     'Climb to 3000FT, via MRE R246 to MRE VOR/DME, turn left, via MRE R014 to MRE 2.0DME, turn left, direct to MRE VOR/DME and hold. Contact SHIRAKAMI APP.'),
]

# SID：空港, 短い名前, 正式名, ページ, [[滑走路], [fix…], 最初の高度, 旋回]…
SID = [
    ('RJSK', 'COPTER KOMACHI REVERSAL', 'COPTER KOMACHI REVERSAL ONE DEPARTURE', 10, [(['10'], ['UWE105008', 'UWE'], 900, 'L'), (['28'], ['UWE285007', 'UWE'], 900, 'R')]),
    ('RJOR', 'COPTER KURAYOSHI REVERSAL', 'COPTER KURAYOSHI REVERSAL ONE DEPARTURE', 33, [(['10'], ['TRE030008', 'TRE'], 500, 'L'), (['28'], ['TRE030008', 'TRE'], 500, 'L')]),
    ('RJSI', 'COPTER KITAKAMI REVERSAL', 'COPTER KITAKAMI REVERSAL ONE DEPARTURE', 37, [(['02'], ['HPE'], 2800, 'R'), (['20'], ['HPE'], 2800, 'L')]),
    ('RJEC', 'COPTER HIGUMA REVERSAL', 'COPTER HIGUMA REVERSAL ONE DEPARTURE', 58, [(['16'], ['AWE'], 3500, 'L'), (['34'], ['AWE005008', 'AWE'], 1200, 'R')]),
    ('RJNS', 'COPTER MAKINOHARA REVERSAL', 'COPTER MAKINOHARA REVERSAL TWO DEPARTURE', 73, [(['12'], ['SZE161010', 'SZE'], 900, 'L'), (['30'], ['SZE161010', 'SZE'], 1200, 'L')]),
    ('RJSA', 'COPTER TSUGARU REVERSAL', 'COPTER TSUGARU REVERSAL THREE DEPARTURE', 114, [(['06'], ['MRE331007', 'MRE'], 1100, 'L'), (['24'], ['MRE331007', 'MRE'], 1100, 'L')]),
]
SIDALT = {'RJSK': 6000, 'RJOR': 7000, 'RJSI': 6000, 'RJEC': 5000, 'RJNS': 7000, 'RJSA': 6000}

DB, a, b = get('DB')
for ap in S: DB[ap]['iac'] = [x for x in DB[ap].get('iac', []) if not x['n'].startswith('COPTER ')]; DB[ap]['sid'] = [x for x in DB[ap].get('sid', []) if not x[0].startswith('COPTER ')]
for ap, n, t, rw, pg, m, faf, fa, fl, nav, dme, btc, mha, ma in APP:
    nr, eff = S[ap][0], S[ap][1]
    DB[ap]['iac'].append({'n': n, 't': t, 'rw': rw, 'ar': 0, 'c2': 0, 'hi': 0, 'st': 'ok', 'eff': eff, 'cop': 1, 'sup': nr, 'm': m, 'fl': fl,
                          'r': {'IAF': [nav], 'FAF': [faf]}, 'ma': [nav], 'mat': [None], 'bt': [nav, dme], 'alts': {faf: fa, nav: mha},
                          'deg': sorted(set(btc)), 'maalt': mha, 'mha': [mha], 'btc': btc})
for ap, short, full, pg, legs in SID:
    rows = [[rw, fx, alt, None, t, 0, None, full, [None] * (len(fx) - 1) + [t]] for rw, fx, alt, t in legs]
    DB[ap]['sid'].append([short, 0, rows, [full], {fx[-1]: ['+', SIDALT[ap], None] for rw, fx, alt, t in legs[:1]}])
h = h[:a] + json.dumps(DB, ensure_ascii=False, separators=(',', ':')) + h[b:]

NAV, a, b = get('NAV')
for ap, (_, _, _, pts) in S.items():
    for k, (la, lo) in pts.items(): NAV['F'][k] = dms(la, lo) + [0]
h = h[:a] + json.dumps(NAV, ensure_ascii=False, separators=(',', ':')) + h[b:]

PLD, a, b = get('PLD')
for ap in S: PLD[ap] = [z for z in PLD.get(ap, []) if not str(z[1]).startswith('COPTER ')]
for ap, n, t, rw, pg, m, faf, fa, fl, nav, dme, btc, mha, ma in APP: PLD[ap].append(['APP', n, [], [], [], ma])
h = h[:a] + json.dumps(PLD, ensure_ascii=False, separators=(',', ':')) + h[b:]

# チャート画像（SUP のページ → webp）。条件のページ（位置通報点・対象航空機）も 2 枚目に付ける
CHX, a, b = get('CHX')
for ap in S: CHX[ap] = [z for z in CHX.get(ap, []) if not str(z[1]).startswith('COPTER ')]


def render(ap, kind, short, pages):
    fs = []
    for k, pg in enumerate(pages, 1):
        slug = 'SUP_' + re.sub(r'[^A-Za-z0-9]+', '_', f'{kind}_{short}').strip('_')[:60] + '_' + hashlib.md5(f'{ap}{short}{pg}'.encode()).hexdigest()[:4]
        name = f'{slug}-{k}.webp'
        if CH and SUP:
            os.makedirs(f'{CH}/{ap}', exist_ok=True)
            subprocess.run(['pdftoppm', '-f', str(pg), '-l', str(pg), '-r', '140', '-gray', '-png', SUP, '/tmp/supc'], stderr=subprocess.DEVNULL)
            src = [f for f in os.listdir('/tmp') if f.startswith('supc-')][0]
            Image.open('/tmp/' + src).save(f'{CH}/{ap}/{name}', 'WEBP', quality=55, method=6); os.remove('/tmp/' + src)
        fs.append(name)
    return fs


for ap, n, t, rw, pg, *_ in APP: CHX[ap].append(['APP', n, render(ap, 'APP', n, [pg, S[ap][2][0]])])
for ap, short, full, pg, legs in SID: CHX[ap].append(['SID', short, render(ap, 'SID', short, [pg, S[ap][2][0]])])
h = h[:a] + json.dumps(CHX, ensure_ascii=False, separators=(',', ':')) + h[b:]
open(P, 'w', encoding='utf-8').write(h)
print('COPTER:', len(APP), 'APP,', len(SID), 'SID,', sum(len(v[3]) for v in S.values()), 'reporting points')
