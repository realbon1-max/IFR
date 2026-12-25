const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext()).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const K=k=>p.evaluate(k=>fmsDbg.key(k),k);const typ=async t=>{for(const c of t)await K(c)};const sp=()=>p.evaluate(()=>document.getElementById('fmsScr').innerText.split('\n').slice(1,3).join('|')+' SP:'+document.getElementById('fmsScr').innerText.split('\n').slice(-1)[0].trim());
await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.alt='';S.route.rte='';S.proc={drw:'36',drwManual:1,sid:'',sidT:-1,sidE:0,star:'TERAD WEST ARRIVAL',starE:0,app:'RNP Z RWY10',arrMode:'star'};save();renderAll();window.fmsOpen()});await p.waitForTimeout(800);
console.log(await p.evaluate(()=>fmsLegs().map(l=>l.id+':'+l.seg).join(' ')));
await p.evaluate(()=>{const F=fmsDbg.F();const L=fmsLegs();const i=L.findIndex(l=>l.id==='TERAD');F.act=i;F.posOk=true;const a=L[i-1].pos,b=L[i].pos;F.pos=[a[0]+(b[0]-a[0])*0.25,a[1]+(b[1]-a[1])*0.25];F.hdgT=crs(a,b);F.fs={to:Date.now()-600000,land:null,air:0,gnd:0};fmsDbg.go('PROG',2)});
await typ('R9');await K('LSKR1');console.log('entry',await sp());
console.log(await p.evaluate(async()=>{const F=fmsDbg.F();F.sim.x=64;document.getElementById('fmsRun').click();let mx=0,msgAt=null;for(let k=0;k<200;k++){await new Promise(r=>setTimeout(r,300));const L=fmsLegs();const a=L[F.act-1].pos,b=L[F.act].pos;const x=gc(a,F.pos)*Math.sin((crs(a,F.pos)-crs(a,b))*Math.PI/180);if(F.ofs)mx=Math.max(mx,x);if(!msgAt&&F.msgs.some(m=>m.t==='OFFSET CANCEL NEXT WPT'))msgAt=L[F.act].id+' '+gc(F.pos,b).toFixed(1)+'NM xtk'+x.toFixed(1);if(L[F.act].id!=='TERAD')break}document.getElementById('fmsRun').click();return 'maxXTK='+mx.toFixed(2)+' msg@'+msgAt+' ofs after='+JSON.stringify(F.ofs)+' act='+fmsLegs()[F.act].id}).catch(e=>'ERR '+e));
// inside STAR -> invalid
await p.evaluate(()=>{fmsDbg.go('PROG',2)});await typ('R9');await K('LSKR1');console.log('in STAR',await sp());
console.log(errs);await b.close()})();
