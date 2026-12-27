// 回帰テスト：飛行モードのコックピット表示（PFD）。2026-12-27
// ・シミュレーターの縦の動き：上昇→巡航→STAR/進入の高度制限でステップダウン→FAF 手前は ALT・VGP ARM→FAF から VGP で降下→末端＋50ft 付近
// ・TEMP COMP を入れると FAF の高度が補正後（1870）になる
// ・AFCS パネル：ALT で保持、VS＋ALTA で選択高度に捕捉、HDG でバグへ旋回、NAV で戻る、APP で VGP を捕捉して FAF からパスどおり降下
// ・下のバーの「PFD」「FMS」：押すとその画面、もう一度押すと地図。FMS も下のバーの上に開くのでボタンの場所が変わらない。行き来してもシミュレーターは止まらない
// ・「飛行モードで見る」でシミュレーターが止まらない／PFD ボタンで地図と切り替え／GPS だけのときは ATT の旗
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>{localStorage.removeItem('ifr-fms');localStorage.setItem('ifr-fm-ck','0')});await p.reload();await p.waitForTimeout(1500);await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
const r=await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'RNP Z RWY10',arrMode:'full'};save();renderAll();window.fmsOpen();
 const D=fmsDbg,F=D.F();F.posOk=true;F.src='SIM';D.reset();F.sim.run=true;F.sim.x=16;const o={max:0,preFaf:null,fin:[],lastAlt:null,modes:new Set()};
 for(let k=0;k<3000;k++){D.tick();if(!F.sim.run)break;const c=fmsCockpit();const L=fmsLegs();const a=L[F.act];o.max=Math.max(o.max,c.alt||0);o.modes.add(c.ver+'/'+(c.verA||'-'));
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
const ok=okAp&&r.max>=4900&&/^VALT\/VGP\/1[67]\d\d$/.test(r.preFaf||'')&&r.fin[0]&&r.fin[0][0]==='VGP'&&r.fin[0][2]<-400&&r.lastAlt!=null&&r.lastAlt<400&&tc.a!=null&&tc.a>=1850&&tc.a<=1890&&ui.sw===true&&ui.run&&ui.sim&&ui.map==='none'&&ui.gps&&ui.map2!=='none'&&!errs.length;
console.log(ok?'OK':'NG',JSON.stringify({r,tc,ap,ui,errs}));process.exitCode=ok?0:1;await b.close()})();
