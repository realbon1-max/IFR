const {chromium}=require('playwright');
// 回帰テスト：地図の列の ▶・×n を押しても縮尺（RNG）が変わらないこと、−／＋は効くこと
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'HAPPO',sidT:-1,sidE:0,star:'',starE:0,app:'',arrMode:'star'};save();renderAll();window.fmsOpen();const F=fmsDbg.F();F.posOk=true;F.view='own';F.rng=20;F.pos=fmsLegs()[2].pos.slice();fmsDbg.draw()});
const rng=()=>p.evaluate(()=>fmsDbg.F().rng);const o=[await rng()];
for(let k=0;k<4;k++){await p.locator('#fmsQRate').click();o.push(await rng())}await p.locator('#fmsQRun').click();o.push(await rng());await p.locator('#fmsQRun').click();o.push(await rng());
await p.locator('.fz-rng button[data-r="+"]').click();o.push(await rng());await p.locator('.fz-rng button[data-r="-"]').click();o.push(await rng());
console.log(o.join(' '),errs);await b.close()})();
