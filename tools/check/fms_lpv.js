// LP/LPV の PFD 表示：ARMED → ACTIVE（FAF の 2NM 手前から）→ 使えない（PREDICT LPV UNAVAIL）と、FMA の NGS/NLOC・針の L・高度の桁上がり
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const p=await (await b.newContext({viewport:{width:820,height:1180}})).newPage();p.on('pageerror',e=>errs.push(e.message));
await p.goto(process.argv[2]||'http://localhost:8765/');await p.evaluate(()=>{localStorage.removeItem('ifr-fms');localStorage.setItem('ifr-fm-ck','1');localStorage.setItem('ifr-fm-ckt','GC')});await p.reload();await p.waitForTimeout(1500);
await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
await p.evaluate(()=>{S.route.dep='RJCC';S.route.dst='RJCH';S.route.rte='';S.proc={drw:'01L',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'RNP Z RWY12',arrMode:'full'};save();renderAll();window.fmsOpen();
 const D=fmsDbg,F=D.F();F.posOk=true;F.src='SIM';D.reset();F.sim.run=true;F.sim.x=16});
await p.evaluate(()=>{fmsClose();fmOpen()});await p.waitForTimeout(500);
const seq=await p.evaluate(()=>{const D=fmsDbg,o=[];let roll=null;for(let k=0;k<4000;k++){D.tick();const c=fmsCockpit();const s=c.lpv?c.lpv.st:'none';if(o[o.length-1]!==s)o.push(s);
  if(s==='act'&&c.alt%100>=85&&c.alt%100<=95&&!roll){roll=c.alt}if(s==='act'&&roll)break}return {o,roll}});
await p.waitForTimeout(400);const svg=await p.evaluate(()=>document.querySelector('#fmCkS svg,#fmCk svg').innerHTML);
const r={seq:seq.o.join('>'),ngs:svg.includes('>NGS<')||svg.includes('>NLOC<'),L:/>L<\/text>/.test(svg),box:svg.includes('>LPV<')};
await p.evaluate(()=>{fmsDbg.F()._lpvMsg=true});await p.waitForTimeout(400);r.fail=await p.evaluate(()=>fmsCockpit().lpv.st);
const ok=r.seq==='none>arm>act'&&r.ngs&&r.L&&r.box&&r.fail==='fail'&&!errs.length;console.log(ok?'OK':'NG',JSON.stringify(r),errs);await b.close()})();
