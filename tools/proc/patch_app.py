# 飛行モードの地図に、SID・STAR・アプローチの線（pgeo.js）を重ねる機能を index.html に入れる
# 使い方: python3 patch_app.py index.html [...]
import sys

JS = r'''
/* ---- SID・STAR・アプローチの線を地図に重ねる（pgeo.js：AIPのwaypoint座標・コーディング表とチャートから作った線） ---- */
const PGC={SID:'#3CE07A',STAR:'#FFB020',APP:'#FF6B8B'};
let pgLoading=false;
function pgLoad(){if(window.PGEO||pgLoading)return;pgLoading=true;const here=/github\.io$/.test(location.hostname)||/^(localhost|127\.)/.test(location.hostname);
  const s=document.createElement('script');s.src=(here?'':'https://realbon1-max.github.io/IFR/')+'pgeo.js?v='+PGV;s.onload=()=>{pgLoading=false;req();const M=$('fmApM');if(M&&!M.hidden&&M.dataset.kind)apMenu(M.dataset.k,M.dataset.kind)};s.onerror=()=>{pgLoading=false};document.head.appendChild(s)}
function pgDec(a){const o=[];let la=0,lo=0;for(let i=0;i<a.length;i+=2){la+=a[i];lo+=a[i+1];o.push([la/1e5,lo/1e5])}return o}
function pgFind(apt,kind,name){const D=window.PGEO&&PGEO[apt];if(!D||name==null)return null;const n=nsp(name);for(const k of Object.keys(D)){const i=k.indexOf('|');if(k.slice(0,i)===kind&&nsp(k.slice(i+1))===n)return k.slice(i+1)}return null}
function pgGet(key){const p=key.split('|');const apt=p[0],kind=p[1],name=p.slice(2).join('|');const D=window.PGEO&&PGEO[apt];const G=D&&D[kind+'|'+name];if(!G)return null;if(!G._d)G._d=G.L.map(([s,a])=>[s,pgDec(a)]);return {apt,kind,name,G}}
function pgDraw(s,inV,W,H){const L=FM.pr||[];const b=$('fmPrBtn');if(b){b.hidden=!L.length;b.textContent='手順 '+L.length+' ✕'}
  if(!L.length)return;if(!window.PGEO){pgLoad();return}
  const PP=a=>a.map(q=>scr(q).map(v=>v.toFixed(1)).join(',')).join(' ');const lab=[];
  for(const key of L){const X=pgGet(key);if(!X)continue;const col=PGC[X.kind]||'#fff';
    for(const [st,pts] of X.G._d){if(pts.length<2)continue;const w=st==='m'?4:st==='t'?3:st==='x'?2.6:2;const da=st==='x'?' stroke-dasharray="9 6"':st==='h'?' stroke-dasharray="3 4"':'';
      s.push('<polyline points="'+PP(pts)+'" fill="none" stroke="#000" stroke-opacity=".6" stroke-width="'+(w+3.5)+'" stroke-linejoin="round"/><polyline points="'+PP(pts)+'" fill="none" stroke="'+col+'" stroke-width="'+w+'" stroke-linejoin="round"'+da+'/>');
      // 進む向きの矢印
      if(st==='m'||st==='t'){const sp=pts.map(scr);let acc=70;for(let i=1;i<sp.length;i++){const [ax,ay]=sp[i-1],[bx,by]=sp[i];const Ln=Math.hypot(bx-ax,by-ay);if(!Ln)continue;let t=acc;while(t<Ln){const x=ax+(bx-ax)*t/Ln,y=ay+(by-ay)*t/Ln;if(x>-20&&y>-20&&x<W+20&&y<H+20){const g=Math.atan2(by-ay,bx-ax)*180/Math.PI;s.push('<path transform="translate('+x.toFixed(1)+','+y.toFixed(1)+') rotate('+g.toFixed(1)+')" d="M-6,-6 L4,0 L-6,6" fill="none" stroke="#000" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" stroke-opacity=".6"/><path transform="translate('+x.toFixed(1)+','+y.toFixed(1)+') rotate('+g.toFixed(1)+')" d="M-6,-6 L4,0 L-6,6" fill="none" stroke="'+col+'" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')}t+=150}acc=t-Ln}}}
    if(FM.z>=8)for(const f of X.G.F){const p=[f[1],f[2]];if(!inV(p))continue;const [x,y]=scr(p);
      s.push(f[4]?'<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="6.5" fill="#fff" stroke="'+col+'" stroke-width="2.5"/><circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="2.5" fill="'+col+'"/>':'<path d="M'+x.toFixed(1)+','+(y-7).toFixed(1)+'L'+(x+6.5).toFixed(1)+','+(y+5).toFixed(1)+'L'+(x-6.5).toFixed(1)+','+(y+5).toFixed(1)+'Z" fill="#fff" stroke="'+col+'" stroke-width="2.5"/>');
      lab.push([x,y,f[0],f[3]||'',col])}}
  // waypoint名と高度（重なりを少し避ける）
  const used=[];for(const [x,y,n,a,col] of lab){let yy=y+4;for(let k=0;k<4&&used.some(u=>Math.abs(u[0]-x)<70&&Math.abs(u[1]-yy)<14);k++)yy+=15;used.push([x,yy]);
    s.push('<text x="'+(x+10).toFixed(1)+'" y="'+yy.toFixed(1)+'" font-size="12.5" font-weight="800" fill="#fff" stroke="#000" stroke-width="3" paint-order="stroke">'+esc(n)+(a&&FM.z>=9?'<tspan fill="'+col+'" font-weight="700"> '+esc(a)+'</tspan>':'')+'</text>')}}
'''
PGV = None


def patch(path, ver):
    s = open(path, encoding='utf-8').read()
    R = [
        ('<button type="button" id="fmMvaBtn" hidden>MVA</button>',
         '<button type="button" id="fmMvaBtn" hidden>MVA</button>\n    <button type="button" id="fmPrBtn" hidden title="地図に重ねた手順をすべて消す">手順</button>'),
        ('#fmApM[hidden]{display:none}',
         '#fmApM[hidden]{display:none}\n#fmApM .prw{display:flex;gap:6px;align-items:stretch}#fmApM .prw>.it{flex:1;min-width:0}#fmApM .prw>.ov{flex:none;width:78px;border-radius:10px;border:1px solid rgba(127,212,255,.45);background:rgba(127,212,255,.08);color:#7FD4FF;font:inherit;font-size:12.5px;font-weight:800;line-height:1.2;padding:4px 2px}#fmApM .prw>.ov.on{background:#2F6FB2;border-color:#7FB2E8;color:#fff}#fmApM .prw>.ov small{display:block;font-size:10.5px;font-weight:600;opacity:.85}#fmApM .prw>.ov:disabled{opacity:.35}#fmApM p.prn{font-size:12px;color:#C9D6E3;margin:2px 2px 8px;line-height:1.5}'),
        ("['up','base','ad','adOp','z','pl','tfc','erc','ercOp','mva'].forEach",
         "['up','base','ad','adOp','z','pl','tfc','erc','ercOp','mva','pr'].forEach"),
        ("erc:FM.erc,ercOp:FM.ercOp,mva:FM.mva}",
         "erc:FM.erc,ercOp:FM.ercOp,mva:FM.mva,pr:FM.pr}"),
        ("""bd+=items.map(([c,lab])=>'<button type="button" class="it" data-apc="'+esc(c[1])+'">'+esc(lab)+(c[2].length>1?'<small>'+c[2].length+'ページ</small>':'')+'</button>').join('')}}""",
         """bd+=items.map(([c,lab])=>{const nm=pgFind(k,kind,c[1]);const key=nm?k+'|'+kind+'|'+nm:'';const on=key&&(FM.pr||[]).includes(key);const q=nm&&PGEO[k][kind+'|'+nm].q;
        return '<div class="prw"><button type="button" class="it" data-apc="'+esc(c[1])+'">'+esc(lab)+(c[2].length>1?'<small>'+c[2].length+'ページ</small>':'')+'</button>'+(window.PGEO?(nm?'<button type="button" class="ov'+(on?' on':'')+'" data-apo="'+esc(key)+'">'+(on?'重ね中':'地図に')+'<small>'+(q==='v'?'チャートから':'AIP座標')+'</small></button>':'<button type="button" class="ov" disabled>地図<small>準備中</small></button>'):'')+'</div>'}).join('')}
    if(kind!=='AD'&&kind!=='MVA')bd='<p class="prn">「地図に」で手順の線を重ねます。waypointはAIPの座標どおり、旋回・機首方位の区間は描き方の目安です。'+(window.PGEO?'':'（線のデータを読み込み中）')+'</p>'+bd}"""),
        ("else if(b.dataset.apc!=null)chartOpen(k,M.dataset.kind,b.dataset.apc,0)});",
         "else if(b.dataset.apo){const key=b.dataset.apo;const L=FM.pr=(FM.pr||[]).slice();const i=L.indexOf(key);if(i>=0)L.splice(i,1);else{L.push(key);const X=pgGet(key);if(X){/* 重ねた手順が見えるように寄せる */const pts=X.G._d.flatMap(x=>x[1]);if(pts.length){let a=90,b2=-90,c=180,d=-180;pts.forEach(q=>{a=Math.min(a,q[0]);b2=Math.max(b2,q[0]);c=Math.min(c,q[1]);d=Math.max(d,q[1])});FM.follow=false;FM.c=[(a+b2)/2,(c+d)/2];const [W,H]=size();const span=Math.max((b2-a)*111,(d-c)*111*Math.cos(FM.c[0]*R),5);FM.z=Math.max(8,Math.min(13,Math.log2(Math.min(W,H)*0.8*156.543*Math.cos(FM.c[0]*R)/span)))}}}saveP();req();apMenu(k,M.dataset.kind)}\n  else if(b.dataset.apc!=null)chartOpen(k,M.dataset.kind,b.dataset.apc,0)});"),
        ("  if(FM.z>=7.5)for(const k of Object.keys(DB)){const A=DB[k];if(!A||!A.p||!inV(A.p))continue;const [x,y]=scr(A.p);if(FM.z<13.5)",
         "  try{pgDraw(s,inV,W,H)}catch(e){}\n  if(FM.z>=7.5)for(const k of Object.keys(DB)){const A=DB[k];if(!A||!A.p||!inV(A.p))continue;const [x,y]=scr(A.p);if(FM.z<13.5)"),
        ("$('fmMvaBtn').onclick=()=>{FM.mva='';saveP();req()};",
         "$('fmMvaBtn').onclick=()=>{FM.mva='';saveP();req()};\n$('fmPrBtn').onclick=()=>{FM.pr=[];saveP();req()};"),
        ("function apMenu(k,kind){const M=$('fmApM');if(!k){M.hidden=true;return}", "function apMenu(k,kind){const M=$('fmApM');if(!k){M.hidden=true;return}if(kind&&kind!=='AD'&&kind!=='MVA')pgLoad();"),
    ]
    # 線を描く関数のかたまり（const PGV= から function drawVec( の手前まで）は毎回入れ替える
    import re as _re
    blk = "const PGV='" + ver + "';" + JS
    i = s.find("const PGV='")
    if i >= 0:
        j = s.index("function drawVec(){", i)
        s = s[:i] + blk + s[j:]
    else:
        assert s.count("function drawVec(){") == 1
        s = s.replace("function drawVec(){", blk + "function drawVec(){")
    for a, b in R:
        if b in s:
            continue
        n = s.count(a)
        assert n == 1, (path, a[:70], n)
        s = s.replace(a, b)
    import re
    s = re.sub(r"const PGV='[^']*';", "const PGV='" + ver + "';", s)
    open(path, 'w', encoding='utf-8').write(s)
    print('ok', path)


ver = sys.argv[1]
for p in sys.argv[2:]:
    patch(p, ver)
