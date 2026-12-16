P='/mnt/user-data/outputs/ifr_briefing.html'
h=open(P,encoding='utf-8').read()
def rep(a,b):
    global h
    assert h.count(a)==1,(a[:90],h.count(a));h=h.replace(a,b)
# --- state / menu entries
rep("const VFR={on:false,d3:false,c:{twr:true,oth:true,nav:true,fix:true,awy:false}};",
    "const VFR={on:false,d3:false,c:{twr:true,oth:true,nav:true,fix:true,awy:false,ctr:true,iz:true,pca:true,trn:true,mil:true,rst:true}};")
rep("const VFRK=[['twr','飛行場（管制塔あり）','tw','青'],['oth','飛行場（その他）','ot','マゼンタ'],['nav','無線施設（VOR・NDBなど）','nv','記号と識別符号'],['fix','fix（位置通報点など）','fx','三角と名前'],['awy','航空路','aw','線と路線名']];",
    "const VFRK=[['twr','飛行場（管制塔あり）','Twr','青'],['oth','飛行場（その他）','Oth','マゼンタ'],['nav','無線施設（VOR・NDBなど）','Nav','記号と識別符号'],['fix','fix（位置通報点など）','Fix','三角と名前'],['awy','航空路','Awy','線と路線名'],"
    "['ctr','管制圏（クラスD）','Ctr','青の破線'],['iz','情報圏（クラスE）','Iz','マゼンタの破線'],['pca','PCA 特別管制区（クラスC）','Pca','紫'],['trn','民間訓練試験空域','Trn','黄'],['mil','自衛隊 低高度訓練空域','Mil','オレンジの点線'],['rst','制限空域・空域制限','Rst','赤']];\n"
    "/* 空域（asp.js：AIP ENR 5.1〜5.3 と各飛行場の AD 2.17／AD 3.16 から作図）。VFRレイヤーがONで空域の種類を1つ以上選んだときだけ読み込む */\n"
    "const ASPC={CTR:['ctr','管制圏',9],IZ:['iz','情報圏',9],PCA:['pca','PCA',9],TRN:['trn','',8.5],MIL:['mil','',8.5],R:['rst','',8.5]};let aspLoading=false;\n"
    "function aspLoad(){if(window.ASP||aspLoading)return;aspLoading=true;const here=/github\\.io$/.test(location.hostname)||/^(localhost|127\\.)/.test(location.hostname);\n"
    "  const s=document.createElement('script');s.src=(here?'':'https://realbon1-max.github.io/IFR/')+'asp.js?v='+PGV;s.onload=()=>{aspLoading=false;req()};s.onerror=()=>{aspLoading=false};document.head.appendChild(s)}\n"
    "const aspDec=a=>{const o=[];let la=0,lo=0;for(let i=0;i<a.length;i+=2){la+=a[i];lo+=a[i+1];o.push([la/1e4,lo/1e4])}return o};")
# menu rows use the var suffix directly
rep("VFRK.map(([k,lab,cl,sub])=>'<button type=\"button\" class=\"vi'+(VFR.c[k]?' on':'')+'\" data-vk=\"'+k+'\" style=\"color:var(--v'+({tw:'Twr',ot:'Oth',nv:'Nav',fx:'Fix',aw:'Awy'}[cl])+')\"><i></i>",
    "VFRK.map(([k,lab,cl,sub],i)=>(i===5?'<h5>空域</h5>':'')+'<button type=\"button\" class=\"vi'+(VFR.c[k]?' on':'')+'\" data-vk=\"'+k+'\" style=\"color:var(--v'+cl+')\"><i></i>")
rep("'<p>空域（管制圏・情報圏・PCA・訓練空域・制限空域など）は、アプリのAIRACデータに範囲と高度が入っていないため表示しません。拡大すると名前と標高が出ます。参考表示です。</p>';",
    "'<p>空域は AIP の ENR 5.1〜5.3（2026年12月1日版）と、各飛行場の AD 2.17・AD 3.16 から作図しています。拡大すると名前と上限・下限が出ます。川・海岸線・道路などに沿う境界は直線で近似しています（名前に※）。PCA は、座標が文章で示されている関西・神戸・中部・名古屋・大阪のみ表示しています（ほかは添付図だけのため未表示）。高高度の自衛隊訓練空域（FL200以上）、ACA・TCA は表示しません。参考表示です。最新の航空図と NOTAM で確認してください。</p>';")
# --- drawing: airspace first (under everything else in the VFR layer)
rep("  // 航空路（細い線、拡大すると路線名）\n",
r"""  // 空域（ONの種類だけ。範囲の外は描かない）
  if(z>=6&&Object.values(ASPC).some(c=>VFR.c[c[0]])){if(!window.ASP)aspLoad();else{
    const cs=[[0,0],[W,0],[0,H],[W,H]].map(([x,y])=>unscr(x,y));const pad=VFR.d3?0.6:0.15;
    const la0=Math.min(...cs.map(c=>c[0]))-pad,la1=Math.max(...cs.map(c=>c[0]))+pad,lo0=Math.min(...cs.map(c=>c[1]))-pad,lo1=Math.max(...cs.map(c=>c[1]))+pad;
    const lab=[];
    for(const a of ASP.a){const C=ASPC[a.t];if(!C||!VFR.c[C[0]])continue;const b=a.bb;if(b[2]<la0||b[0]>la1||b[3]<lo0||b[1]>lo1)continue;
      if(!a.G)a.G=a.g.map(aspDec);
      s.push('<path class="as '+a.t+'" fill-rule="evenodd" d="'+a.G.map(r=>'M'+r.map(q=>{const p=scr(q);return p[0].toFixed(1)+','+p[1].toFixed(1)}).join('L')+'Z').join('')+'"/>');
      if(z>=C[2]){const [x,y]=scr(a.p);if(x>0&&y>0&&x<W&&y<H){const n=esc((C[1]?a.k+' '+C[1]:a.k)+(a.x?' ※':''));const al=esc((a.l==='SFC'||a.l==='GND'?'SFC':a.l)+'–'+a.u);const w=Math.max(n.length,al.length)*7+6;
        if(fits(x,y,w,28))lab.push(T(x,y-3,n,'l'+a.t,11,'middle')+T(x,y+10,al,'l'+a.t,10.5,'middle'))}}}
    s.push(...lab)}}
  // 航空路（細い線、拡大すると路線名）
""")
# --- CSS
rep("#fmVfr .tw{fill:var(--vTwr)}#fmVfr .ot{fill:var(--vOth)}#fmVfr .nv{fill:var(--vNav)}#fmVfr .fx{fill:var(--vFix)}#fmVfr .aw{fill:var(--vAwy)}",
r"""#fmVfr .tw{fill:var(--vTwr)}#fmVfr .ot{fill:var(--vOth)}#fmVfr .nv{fill:var(--vNav)}#fmVfr .fx{fill:var(--vFix)}#fmVfr .aw{fill:var(--vAwy)}
#fm{--vCtr:#5AAEFF;--vIz:#E25CCB;--vPca:#9C7BFF;--vTrn:#FFD23D;--vMil:#FF9A3D;--vRst:#FF5A6A}
:root[data-theme="tac"] #fm{--vCtr:#5FCB86;--vIz:#B46AAB;--vPca:#8C86C8;--vTrn:#C9B347;--vMil:#C98A4A;--vRst:#C85A62}
#fmVfr .as{stroke-width:1.7;fill-opacity:.09;stroke-linejoin:round}
#fmVfr .as.CTR{stroke:var(--vCtr);fill:var(--vCtr);stroke-dasharray:7 4}#fmVfr .as.IZ{stroke:var(--vIz);fill:var(--vIz);stroke-dasharray:7 4}
#fmVfr .as.PCA{stroke:var(--vPca);fill:var(--vPca);stroke-width:2.2}#fmVfr .as.TRN{stroke:var(--vTrn);fill:var(--vTrn);fill-opacity:.07}
#fmVfr .as.MIL{stroke:var(--vMil);fill:var(--vMil);stroke-dasharray:3 3;fill-opacity:.06}#fmVfr .as.R{stroke:var(--vRst);fill:var(--vRst);fill-opacity:.13}
#fmVfr .lCTR{fill:var(--vCtr)}#fmVfr .lIZ{fill:var(--vIz)}#fmVfr .lPCA{fill:var(--vPca)}#fmVfr .lTRN{fill:var(--vTrn)}#fmVfr .lMIL{fill:var(--vMil)}#fmVfr .lR{fill:var(--vRst)}
#fm #fmVfrM h5{margin:10px 2px 6px;font-size:11px;color:var(--fmLab);letter-spacing:.1em;font-weight:700}""")
open(P,'w',encoding='utf-8').write(h);print('ok')
