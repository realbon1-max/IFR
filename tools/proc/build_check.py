# 照合ページ（check.html）用のデータ check.js を作る
#   python3 build_check.py data.json ../../check.js
# 空港ごとに：名前・地方・滑走路末端・SID/STAR/進入の [種類, 名前, チャートの画像ファイル]
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coded
from conv_kanto import fill_rw

D = coded.load(sys.argv[1])
ORDER = ['北海道', '東北', '関東', '中部', '関西', '中国', '四国', '九州', '沖縄']
out = {}
for apt, cs in sorted(D['CHX'].items()):
    P = [[c[0], c[1], c[2]] for c in cs if c[0] in ('SID', 'STAR', 'APP')]
    if not P:
        continue
    A = D['DB'].get(apt) or {}
    try:
        fill_rw(D, apt)
    except Exception:
        pass
    rw = [[r['id'], round(r['t'][0], 5), round(r['t'][1], 5)] for r in (A.get('rw') or []) if r.get('t')]
    out[apt] = {'n': A.get('n') or apt, 'r': A.get('r') or '', 'p': A.get('p'), 'rw': rw, 'P': P}
js = ('/* 照合ページ用：空港ごとの方式とチャート画像（tools/proc/build_check.py が作る） */\n'
      'window.CK=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
      'window.CKR=' + json.dumps(ORDER, ensure_ascii=False) + ';\n')
open(sys.argv[2], 'w', encoding='utf-8').write(js)
print(len(out), sum(len(v['P']) for v in out.values()), len(js))
