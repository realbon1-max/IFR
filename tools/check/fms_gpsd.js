// 回帰テスト：GPS 1 STATUS の MODE と PROGRESS 1/3 の GPS-D をそろえる（SBAS ON＝DIFFERENTIAL＝GPS-D、OFF＝NAVIGATION＝GPS）2026-12-26
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext()).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const r=await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'HAPPO',sidT:-1,sidE:0,star:'',starE:0,app:'',arrMode:'star'};save();renderAll();window.fmsOpen();
 const D=fmsDbg,F=D.F();F.posOk=true;const txt=()=>document.querySelector('#fmsScr').innerText;const o={};
 D.go('PROG',0);o.p1=txt().split('\n').find(l=>/RNP=/.test(l));D.go('GPSST',1);o.g1=txt().split('\n').find(l=>/MODE=/.test(l));
 F.cfg=F.cfg||{};const c=(typeof CFG==='function')?null:null;D.go('FCONF',1);D.key('LSKR4');D.go('PROG',0);o.p2=txt().split('\n').find(l=>/RNP=/.test(l));D.go('GPSST',1);o.g2=txt().split('\n').find(l=>/MODE=/.test(l));D.go('FCONF',1);D.key('LSKR4');return o});
const ok=/GPS-D/.test(r.p1)&&/DIFFERENTIAL/.test(r.g1)&&!/GPS-D/.test(r.p2)&&/NAVIGATION/.test(r.g2);console.log(ok?'OK':'NG '+JSON.stringify(r),errs);process.exitCode=ok&&!errs.length?0:1;await b.close()})();
