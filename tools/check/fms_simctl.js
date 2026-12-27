// 回帰テスト：エミュレーター操作（2026-12-27）
// ・倍速は ×1・×4・×16・×64・×128・×256（地図の倍速ボタンも同じ順）
// ・「次の地点 ▶」：次の地点に置いて、その次へ向かう／「◀ 前の地点」：今の区間の出発の地点へ、そこにいればさらに前へ
// ・地図の MAP：押すと地図（無線施設・飛行場・識別符号）の入／切、入のとき点灯
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:820,height:1180}})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'RNP Z RWY10',arrMode:'full'};save();renderAll()});
await p.click('#fmsBtn');await p.waitForTimeout(800);
const r=await p.evaluate(async()=>{const W=ms=>new Promise(r=>setTimeout(r,ms));const D=fmsDbg,F=D.F();F.posOk=true;F.src='SIM';D.reset();const o={};
 o.rates=[...document.querySelectorAll('#fmsRate button')].map(b=>b.textContent).join(',');const id=()=>fmsLegs()[F.act].id;
 o.a0=id();document.getElementById('fmsWpF').click();o.f1=id()+'@'+fmsLegs()[F.act-1].id+(F.pos[0]===fmsLegs()[F.act-1].pos[0]?'':'!');document.getElementById('fmsWpF').click();o.f2=id();
 document.getElementById('fmsWpB').click();o.b1=id();document.getElementById('fmsWpB').click();o.b2=id();
 const mb=document.getElementById('fmsMapM');const on0=mb.classList.contains('on');mb.click();await W(100);o.map=on0+'>'+mb.classList.contains('on')+'/'+(F.mapOpt.nav||F.mapOpt.apt||F.mapOpt.ids);mb.click();await W(100);o.map2=mb.classList.contains('on')&&F.mapOpt.ids;
 o.qr=[];for(let i=0;i<6;i++){document.getElementById('fmsQRate').click();o.qr.push(F.sim.x)}o.qr=o.qr.join(',');F.sim.x=1;
 o.r1=[];for(let i=0;i<6;i++){D.go('POSS',0);}return o});
const ok=r.rates==='×1,×4,×16,×64,×128,×256'&&r.a0==='HAPPO'&&r.f1==='HAKBA@HAPPO'&&r.f2==='TERAD'&&r.b1==='HAKBA'&&r.b2==='HAPPO'&&r.map==='true>false/false'&&r.map2===true&&r.qr==='4,16,64,128,256,1'&&!errs.length;
console.log(ok?'OK':'NG',JSON.stringify(r),errs);process.exitCode=ok?0:1;await b.close()})();
