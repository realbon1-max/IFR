// 回帰テスト：ORIGIN の行は空港だけ。アプリが風から自動で選んだ滑走路は入れず、DEPARTURE で選ぶと「RW01 RJSF」（パイロットガイド 4-9・4-28）2026-12-26
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext()).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const r=await p.evaluate(()=>{S.route.dep='RJSF';S.route.dst='';S.route.rte='';S.proc={drw:'01',sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'',arrMode:'star'};save();renderAll();window.fmsOpen();
 const D=fmsDbg;const txt=()=>document.querySelector('#fmsScr').innerText;const o={};
 D.go('FPL',0);o.a=txt().split('\n').slice(0,4).join('|');
 S.proc.drwManual=1;save();D.go('FPL',0);o.b=txt().split('\n').slice(0,4).join('|');
 S.proc.drwManual=0;S.proc.sid='';save();D.go('DEPRW',0);o.dep=txt().split('\n').slice(0,4).join('|');return o});
const ok=/RJSF/.test(r.a)&&!/RW01/.test(r.a)&&/RW01 RJSF/.test(r.b);console.log(ok?'OK':'NG',JSON.stringify(r),errs);process.exitCode=ok&&!errs.length?0:1;await b.close()})();
