const {chromium}=require('playwright');
// 回帰テスト：POSITION INIT で位置を LOAD するまでは、DIR・模擬飛行の開始が NO PRESENT POSITION、PROGRESS は距離を出さない。LOAD したあとは使える（2026-12-25）
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const r=await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'HAPPO',sidT:-1,sidE:0,star:'',starE:0,app:'',arrMode:'star'};save();renderAll();window.fmsOpen();
  const D=fmsDbg,F=D.F(),o={};const sp=()=>document.querySelector('#fmsScr').innerText.split('\n').pop().trim();const scr=()=>document.querySelector('#fmsScr').innerText;
  o.page0=F.page;o.ok0=!!F.posOk;
  D.key('DIR');D.key('LSKL2');o.dir0=sp();F.flash=null;F.dirMode=false;
  document.getElementById('fmsRun').click();o.run0=F.sim.run;o.runMsg=sp();F.flash=null;
  D.go('PROG',0);o.prog0=scr().split('\n')[2];
  D.go('POSI');for(const c of 'N3757.3E13906.7')D.key(c==='.'?'.':c);D.key('LSKL2');o.ref=scr().split('\n').slice(3,5).join('|');o.refP=F.refWpt&&F.refWpt.p;D.key('LSKR2');o.ok1=!!F.posOk;o.ld=F.posLd;o.pos=F.pos;
  D.go('PROG',0);o.prog1=scr().split('\n')[2];
  D.key('DIR');D.key('LSKL3');o.dir1=sp();o.dto=!!F.dto;F.flash=null;
  document.getElementById('fmsRun').click();o.run1=F.sim.run;D.simStop();
  return o});
const bad=[];if(r.ok0)bad.push('最初から初期化済み');if(r.dir0!=='NO PRESENT POSITION')bad.push('DIR(未初期化) '+r.dir0);if(r.run0)bad.push('未初期化で模擬飛行が始まった');
if(/\d+(\.\d)?\s+\d+\+\d\d/.test(r.prog0||''))bad.push('未初期化で PROGRESS に距離');if(!r.ok1)bad.push('LOAD しても初期化されない');if(!r.refP||Math.abs(r.refP[0]-37.955)>1e-6||Math.abs(r.refP[1]-139.111667)>1e-5)bad.push('緯度経度の入力 '+JSON.stringify(r.refP));if(r.dir1==='NO PRESENT POSITION')bad.push('LOAD 後も DIR できない');if(!r.run1)bad.push('LOAD 後に模擬飛行が始まらない');
console.log(JSON.stringify(r));console.log(bad.length?'NG '+bad.join(' / '):'OK',errs);await b.close();process.exit(bad.length||errs.length?1:0)})();
