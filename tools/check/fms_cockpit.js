// 回帰テスト：飛行モードのコックピット表示（PFD）。2026-12-27
// ・シミュレーターの縦の動き：上昇→巡航→STAR/進入の高度制限でステップダウン→FAF 手前は ALT・VGP ARM→FAF から VGP で降下→末端＋50ft 付近
// ・TEMP COMP を入れると FAF の高度が補正後（1870）になる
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
// 画面：飛行モードで見る → PFD
const ui=await p.evaluate(async()=>{const D=fmsDbg,F=D.F();D.reset();F.sim.run=true;F.sim.x=16;for(let k=0;k<300;k++)D.tick();F.sim.x=1;
 document.getElementById('fmsFly').click();await new Promise(r=>setTimeout(r,500));const run=F.sim.run;document.getElementById('fmCkBtn').click();await new Promise(r=>setTimeout(r,600));
 const svg=document.querySelector('#fmCkS svg');const txt=svg?svg.textContent:'';const map=getComputedStyle(document.getElementById('fmMap')).display;
 // GPS だけ
 D.reset();F.sim.run=false;F.act=0;FM.pos={lat:36.4,lon:137.95,alt:1600,acc:5,trk:20,gs:118,t:Date.now()};await new Promise(r=>setTimeout(r,600));const g=document.querySelector('#fmCkS svg').textContent;
 document.getElementById('fmCkBtn').click();await new Promise(r=>setTimeout(r,300));const map2=getComputedStyle(document.getElementById('fmMap')).display;
 return {run,sim:/SIM/.test(txt)&&/LNAV/.test(txt)&&/IAS/.test(txt),map,gps:/ATT/.test(g)&&/GPS/.test(g)&&!/LNAV/.test(g),map2}});
const ok=r.max>=4900&&/^ALT\/VGP\/1[67]\d\d$/.test(r.preFaf||'')&&r.fin[0]&&r.fin[0][0]==='VGP'&&r.fin[0][2]<-400&&r.lastAlt!=null&&r.lastAlt<400&&tc.a!=null&&tc.a>=1850&&tc.a<=1890&&ui.run&&ui.sim&&ui.map==='none'&&ui.gps&&ui.map2!=='none'&&!errs.length;
console.log(ok?'OK':'NG',JSON.stringify({r,tc,ui,errs}));process.exitCode=ok?0:1;await b.close()})();
