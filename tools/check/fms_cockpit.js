// 回帰テスト：飛行モードのコックピット表示（PFD）。2026-12-27
// ・シミュレーターの縦の動き：上昇→巡航→STAR/進入の高度制限でステップダウン→FAF 手前は ALT・VGP ARM→FAF から VGP で降下→末端＋50ft 付近
// ・TEMP COMP を入れると FAF の高度が補正後（1870）になる
// ・AFCS パネル：ALT で保持、VS＋ALTA で選択高度に捕捉、HDG でバグへ旋回、NAV で戻る、APP で VGP を捕捉して FAF からパスどおり降下
// ・ILS：ナビソース FMS2 では VGP UNAVAILABLE、PFD の FMS2 を押して LOC2 にすると LOC・GS。さらに押すと FMS1（クロスサイド）→ FMS2。FMS の地図の FMS2 はオンサイドなのでマゼンタ
// ・アプリの「FMS」ボタンは飛行モードの FMS に一本化（FMS の上の題名なし）。タブの名前は FD・DC・RIC
// ・下のバーの「PFD」「FMS」：押すとその画面、もう一度押すと地図。FMS も下のバーの上に開くのでボタンの場所が変わらない。行き来してもシミュレーターは止まらない
// ・「飛行モードで見る」でシミュレーターが止まらない／PFD ボタンで地図と切り替え／GPS だけのときは ATT の旗
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>{localStorage.removeItem('ifr-fms');localStorage.setItem('ifr-fm-ck','0')});await p.reload();await p.waitForTimeout(1500);await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
const r=await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'RNP Z RWY10',arrMode:'full'};save();renderAll();window.fmsOpen();
 const D=fmsDbg,F=D.F();F.posOk=true;F.src='SIM';D.reset();F.sim.run=true;F.sim.x=16;const o={max:0,preFaf:null,fin:[],lastAlt:null,modes:new Set()};
 for(let k=0;k<3000;k++){D.tick();if(!F.sim.run)break;const c=fmsCockpit();const L=fmsLegs();const a=L[F.act];o.max=Math.max(o.max,c.alt||0);if(c.fmsAnn&&c.fmsAnn.app)o.annApp=(o.annApp||0)+1;o.modes.add(c.ver+'/'+(c.verA||'-'));
   if(a&&a.id==='FOIRU'&&c.dist<1.5)o.preFaf=c.ver+'/'+c.verA+'/'+c.alt;if(a&&a.id==='RW10'){o.fin.push([c.ver,c.alt,c.vs,+c.dist.toFixed(2)]);o.lastAlt=c.alt}}
 o.modes=[...o.modes];o.fin=[o.fin[0],o.fin[o.fin.length-1]];return o});
// TEMP COMP（-11°C）を ACTIVATE したときの FAF 手前の高度
const tc=await p.evaluate(()=>{const D=fmsDbg,F=D.F();D.reset();D.go('LAND',0);F.sp='-11';D.key('LSKL2');D.go('TCOMP',0);
 const t=document.querySelector('#fmsScr').innerText;let act=false;for(let pg=0;pg<4&&!act;pg++){D.go('TCOMP',pg);const txt=document.querySelector('#fmsScr').innerText;if(/ACTIVATE/.test(txt)){for(const k of ['LSKR6','LSKL6']){const before=JSON.stringify(F.vc);D.key(k);if(JSON.stringify(F.vc)!==before){act=true;break}}}}
 F.sim.run=true;F.sim.x=16;let a=null;for(let k=0;k<3000;k++){D.tick();if(!F.sim.run)break;const L=fmsLegs();const l=L[F.act];if(l&&l.id==='FOIRU'){const c=fmsCockpit();if(c.dist<1.0){a=c.alt;break}}}return {act,a,vc:Object.keys(F.vc).length}});
// AFCS パネル
const ap=await p.evaluate(()=>{const D=fmsDbg,F=D.F();D.reset();F.sim.run=true;F.sim.x=4;const c=()=>fmsCockpit();const o={};for(let k=0;k<200;k++)D.tick();
 fmsAp('ALT');for(let k=0;k<20;k++)D.tick();o.alt=c().alt+'/'+c().ver;
 fmsApState().altSel=2500;fmsAp('VS');fmsApSet('vs',-500);o.vsA=c().verA;for(let k=0;k<150;k++)D.tick();o.cap=c().ver+'/'+c().alt;
 fmsApSet('hdg','sync');const h0=c().hdgB;fmsApSet('hdg',90);fmsAp('HDG');for(let k=0;k<40;k++)D.tick();o.hdg=Math.round(((c().hdg-h0-90)%360+540)%360-180);o.lat=c().lat;
 fmsAp('NAV');for(let k=0;k<60;k++)D.tick();o.nav=c().lat;
 fmsApState().altSel=5000;fmsAp('VNAV');for(let k=0;k<200;k++)D.tick();o.vnavClb=c().alt;fmsApState().altSel=1700;for(let k=0;k<2000&&F.sim.run;k++){D.tick();const L=fmsLegs();if(L[F.act]&&L[F.act].id==='KODOH')break}
 o.app=fmsAp('APP')||'armed';o.armed=c().verA;let cap=null,faf=null,last=null;for(let k=0;k<900&&F.sim.run;k++){D.tick();const q=c();const L=fmsLegs();if(!cap&&q.ver==='VGP')cap=q.alt;if(L[F.act]&&L[F.act].id==='RW10'&&faf==null)faf=q.alt;last=q}
 o.vgpCap=cap;o.fafAlt=faf;o.end=last&&(last.ver+'/'+last.alt);o.unk=fmsAp('HOV');return o});
// ILS（秋田 ILS Y RWY28）と DC・RIC（PRIMUS EPIC パイロットガイド 4 章）
// ・ナビソース FMS2 で APP → VGP UNAVAILABLE（ローカライザーの進入）。DC の PRV で LOC2 を予告して APP → LOC・GS ARM、横は LNAV のまま → LOC 捕捉でナビソースが LOC2 に → GS 捕捉して降下
// ・DC の NAV でナビソースを LOC2（横は HDG に）、LNAV で FMS2→FMS1（副操縦士と同じなのでアンバー）→FMS2
// ・パネルを触らない ILS は FAF 手前で PRV LOC2・LOC/GS ARM、最終は LOC2 で LOC・GS（FMS では最終を飛べない）。周回進入は VGP の角度なし。RNP の最終で FMS の APP 表示
// ・ALT SEL 1 クリック 50ft、DH は最初 200ft→10ft ずつ、BARO で表示高度がずれる、WX/TERR は NO WX/TAWS INSTALL
const il=await p.evaluate(()=>{const D=fmsDbg,F=D.F();const apps=(DB.RJSK.iac||[]).map(x=>x.n);const n=apps.find(x=>/^ILS Y/.test(x));const sv=[S.route.dep,S.route.dst,S.route.rte,JSON.stringify(S.proc)];
 S.route.dep='RJSN';S.route.dst='RJSK';S.route.rte='';S.proc={drw:'10',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:n,arrMode:'full'};save();D.reset();F.sim.run=true;F.sim.x=4;const o={};
 const L0=fmsLegs();const fi=L0.findIndex(l=>l.role==='FAF');for(let k=0;k<3000&&F.sim.run;k++){D.tick();if(F.act>=fi-1)break}
 {const c0=fmsCockpit();o.leg=[c0.verA,c0.latA,c0.lat,c0.src2,c0.prvLbl,c0.fmsAnn&&c0.fmsAnn.app].join('/')}o.src0=fmsCockpit().src2+'/'+fmsCockpit().srcCol;o.dis=fmsAp('APP');fmsDcState().prv='';o.fms=fmsAp('APP');o.prv=fmsDc('PRV');o.loc=fmsAp('APP')||'armed';const q=fmsCockpit();o.arm=q.verA+'/'+q.latA+'/'+q.lat+'/'+q.src2+'/'+q.prvLbl;
 const R=Math.PI/180,L2=fmsLegs(),ri=L2.findIndex((l,i)=>i>fi&&(/^RW/.test(l.id)||l.role==='MAPt'));const thr=L2[ri].pos,f=L2[fi].pos;
 const brg=(a,b)=>{const y=Math.sin((b[1]-a[1])*R)*Math.cos(b[0]*R),x=Math.cos(a[0]*R)*Math.sin(b[0]*R)-Math.sin(a[0]*R)*Math.cos(b[0]*R)*Math.cos((b[1]-a[1])*R);return (Math.atan2(y,x)/R+360)%360};
 const dst=(p,b,nm)=>{const d=nm/3440.065,br=b*R,la=p[0]*R,lo=p[1]*R;const la2=Math.asin(Math.sin(la)*Math.cos(d)+Math.cos(la)*Math.sin(d)*Math.cos(br));return [la2/R,(lo+Math.atan2(Math.sin(br)*Math.sin(d)*Math.cos(la),Math.cos(d)-Math.sin(la)*Math.sin(la2)))/R]};
 const fc=brg(f,thr);F.pos=dst(dst(thr,(fc+180)%360,11),(fc+90)%360,0.8);F.hdgT=(fc-30+360)%360;fmsAp('HDG');fmsApSet('hdg','sync');Object.assign(fmsApState(),{alt:1800,altHold:1800,ver:'ALT',vs:0});
 let locCap=null,gsCap=null,last=null,srcAt=null;for(let k=0;k<600&&F.sim.run;k++){D.tick();const c=fmsCockpit();if(locCap==null&&c.lat==='LOC'){locCap=k;srcAt=c.src2+'/'+c.srcCol}if(gsCap==null&&c.ver==='GS')gsCap=c.alt;last=c}o.locCap=locCap;o.srcAt=srcAt;o.gsCap=gsCap;o.end=last&&last.ver+'/'+last.lat+'/'+last.altTrue;
 // パネルを触らずに ILS の最終まで：LOC2 で LOC・GS
 D.reset();F.sim.run=true;F.sim.x=4;let lf=null;for(let k=0;k<4000&&F.sim.run;k++){D.tick();const c=fmsCockpit();if(c.lat==='LOC'){lf=[c.ver,c.lat,c.src2,c.srcCol,c.fmsAnn.app].join('/');break}}o.legFin=lf;
 // 周回進入（名前に RWY がない）は VGP の角度なし
 {const B=Object.keys(DB).find(k=>(DB[k].iac||[]).some(x=>/^VOR [A-Z]$/.test(x.n)));const nn=(DB[B].iac||[]).find(x=>/^VOR [A-Z]$/.test(x.n)).n;S.route.dst=B;S.proc={drw:'10',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:nn,arrMode:'full'};save();D.reset();F.sim.run=true;F.sim.x=16;
  for(let k=0;k<4000&&F.sim.run;k++){D.tick();const L=fmsLegs();const r=L.findIndex(l=>l.seg==='APP');if(r>0&&F.act>=r)break}o.vora=B+' '+nn+' '+fmsAp('APP');S.route.dst='RJSK';S.proc={drw:'10',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:n,arrMode:'full'};save()}
 // DC の NAV・LNAV
 D.reset();F.sim.run=true;F.sim.x=4;for(let k=0;k<100;k++)D.tick();o.navK=fmsDc('NAV');const c1=fmsCockpit();o.nav=c1.src2+'/'+c1.lat+'/'+c1.srcCol;o.lnav1=fmsDc('LNAV');const c2=fmsCockpit();o.l1=c2.src2+'/'+c2.srcCol;fmsDc('LNAV');const c3=fmsCockpit();o.l2=c3.src2+'/'+c3.srcCol;
 fmsAp('NAV');const c4=fmsCockpit();o.l3=c4.src2+'/'+c4.srcCol+'/'+c4.lat;
 // つまみ
 const a0=fmsCockpit().altSel;fmsKnob('ALT',-1);fmsKnob('ALT',-1);o.alt=fmsCockpit().altSel-a0;fmsKnob('DH',1);const dh1=fmsDcState().dh;fmsKnob('DH',1);o.dh=dh1+'/'+fmsDcState().dh;
 const al0=fmsCockpit().alt;fmsKnob('BARO',1);fmsKnob('BARO',1);o.baro=fmsCockpit().alt-al0;fmsDc('WX');o.wx=fmsCockpit().dc.note;fmsKnob('HDG',5);o.hdgEng=fmsCockpit().hdgEng;fmsAp('HDG');o.hdgEng2=fmsCockpit().hdgEng+'/'+fmsCockpit().lat;
 S.route.dep=sv[0];S.route.dst=sv[1];S.route.rte=sv[2];S.proc=JSON.parse(sv[3]);save();D.reset();if(F.dc){F.dc.dh=null;F.dc.baro=null;F.dc.hsi='FULL';F.dc.map=false}
 o.fms2=[...document.querySelectorAll('#fms svg text')].filter(t=>t.textContent==='FMS2').map(t=>t.getAttribute('class')).join(',')||'none';return o});
// アプリの「FMS」ボタン：飛行モードを開いて、その上に FMS（下のバーあり、FMS が点灯）。FMS の上の題名は出さない
const one=await p.evaluate(async()=>{const W=ms=>new Promise(r=>setTimeout(r,ms));if(document.getElementById('fms')&&!document.getElementById('fms').hidden)fmsClose&&fmsClose();if(FM.on)document.getElementById('fmClose').click();await W(200);
 document.getElementById('fmsBtn').click();await W(500);const r={fm:FM.on,fms:!document.getElementById('fms').hidden,on:document.getElementById('fmCkFms').classList.contains('on'),title:getComputedStyle(document.querySelector('#fms .fz-bar>b')).display};
 const b=document.getElementById('fmCkBtn').getBoundingClientRect();const el=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);r.bar=!!(el&&el.closest('#fmBot'));
 document.getElementById('fmClose').click();await W(300);r.closed=!FM.on&&document.getElementById('fms').hidden;r.tab=[...document.querySelectorAll('#fmCkS [data-k="t:GC"] text')].map(t=>t.textContent).join('');return r});
// 画面：飛行モードで見る → PFD
const ui=await p.evaluate(async()=>{const D=fmsDbg,F=D.F();D.reset();F.sim.run=true;F.sim.x=16;for(let k=0;k<300;k++)D.tick();F.sim.x=1;
 document.getElementById('fmsFly').click();await new Promise(r=>setTimeout(r,500));const run=F.sim.run;document.getElementById('fmCkBtn').click();await new Promise(r=>setTimeout(r,600));
 // 下のバーの PFD・FMS：押すとその画面、もう一度押すと地図。FMS も下のバーの上に開く（ボタンの場所が変わらない）。シミュレーターは止めない
 const W=ms=>new Promise(r=>setTimeout(r,ms));const fmsVis=()=>!document.getElementById('fms').hidden;const ck=()=>document.getElementById('fm').classList.contains('ck');const on=id=>document.getElementById(id).classList.contains('on');
 const st=[];const snap=t=>st.push(t+':'+(fmsVis()?'F':'-')+(ck()?'P':'-')+(on('fmCkFms')?'f':'')+(on('fmCkBtn')?'p':'')+(F.sim.run?'':'!'));
 document.getElementById('fmCkFms').click();await W(400);{const r=document.getElementById('fmCkBtn').getBoundingClientRect();const el=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);st.push('barVisible:'+(el&&!!el.closest('#fmBot')))};snap('fms');
 document.getElementById('fmCkBtn').click();await W(300);snap('pfd');
 document.getElementById('fmCkFms').click();await W(300);snap('fms2');
 document.getElementById('fmCkFms').click();await W(300);snap('map');
 document.getElementById('fmCkBtn').click();await W(300);snap('pfd2');
 document.getElementById('fmCkBtn').click();await W(300);snap('map2');
 document.getElementById('fmCkBtn').click();await W(300);snap('pfd3');
 const lbl=getComputedStyle(document.getElementById('fmsFly')).display;
 const sw=st.join(' ')==='barVisible:true fms:FPf pfd:-Pp fms2:FPf map:-- pfd2:-Pp map2:-- pfd3:-Pp'?true:st.join(' ');
 const svg=document.querySelector('#fmCkS svg');const txt=svg?svg.textContent:'';const map=getComputedStyle(document.getElementById('fmMap')).display;
 // GPS だけ
 D.reset();F.sim.run=false;F.act=0;FM.pos={lat:36.4,lon:137.95,alt:1600,acc:5,trk:20,gs:118,t:Date.now()};await new Promise(r=>setTimeout(r,600));const g=document.querySelector('#fmCkS svg').textContent;
 document.getElementById('fmCkBtn').click();await new Promise(r=>setTimeout(r,300));const map2=getComputedStyle(document.getElementById('fmMap')).display;
 return {sw,run,sim:/SIM/.test(txt)&&/LNAV/.test(txt)&&/IAS/.test(txt),map,gps:/ATT/.test(g)&&/GPS/.test(g)&&!/LNAV/.test(g),map2}});
const okAp=/^\d+\/ALT$/.test(ap.alt)&&ap.vsA==='ALTA'&&/^ALT\/2[45]\d\d$/.test(ap.cap)&&Math.abs(ap.hdg)<=3&&ap.lat==='HDG'&&ap.nav==='LNAV'&&ap.armed==='VGP'&&ap.vgpCap!=null&&ap.fafAlt!=null&&Math.abs(ap.fafAlt-1700)<=40&&/^VGP\/[0-3]\d\d$/.test(ap.end)&&/未対応/.test(ap.unk);
const okIl=il.leg==='GS/LOC/LNAV/FMS2/LOC2/false'&&il.dis==='APP 解除'&&il.legFin==='GS/LOC/LOC2/m/false'&&/NO VNAV ANGLE|NO FAF/.test(il.vora||'')&&il.src0==='FMS2/m'&&/VGP は使えません/.test(il.fms)&&/予告 LOC2/.test(il.prv)&&il.arm==='GS/LOC/LNAV/FMS2/LOC2'&&il.locCap!=null&&il.srcAt==='LOC2/m'&&il.gsCap!=null&&/^GS\/LOC\/\d+$/.test(il.end||'')
 &&/^LOC2\/HDG\/c$/.test(il.nav)&&il.l1==='FMS2/c'&&il.l2==='FMS1/a'&&il.l3==='FMS1/a/NAV'.replace('NAV','LNAV')&&il.alt===-100&&il.dh==='200/210'&&il.baro>12&&il.baro<25&&il.wx==='NO WX/TAWS INSTALL'&&il.hdgEng===false&&il.hdgEng2==='true/HDG'&&/^ac-mg/.test(il.fms2);
const okOne=one.fm&&one.fms&&one.on&&one.title==='none'&&one.bar&&one.closed;
const ok=okOne&&r.annApp>0&&okAp&&okIl&&r.max>=4900&&/^VALT\/VGP\/1[67]\d\d$/.test(r.preFaf||'')&&r.fin[0]&&r.fin[0][0]==='VGP'&&r.fin[0][2]<-400&&r.lastAlt!=null&&r.lastAlt<400&&tc.a!=null&&tc.a>=1850&&tc.a<=1890&&ui.sw===true&&ui.run&&ui.sim&&ui.map==='none'&&ui.gps&&ui.map2!=='none'&&!errs.length;
console.log(ok?'OK':'NG',JSON.stringify({one,r,tc,ap,il,ui,errs}));process.exitCode=ok?0:1;await b.close()})();
