// 飛行モードの背景に「色別標高」を選べること（地理院タイル relief、ズーム 15 より上は 15 を拡大）
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();p.on('pageerror',e=>errs.push(e.message));
await p.goto(process.argv[2]||'http://localhost:8765/');await p.evaluate(()=>{localStorage.setItem('ifr-fm-ck','0');localStorage.setItem('ifr-fm',JSON.stringify({z:17}))});await p.reload();await p.waitForTimeout(1500);
await p.evaluate(()=>{S.route.dep='RJTT';S.route.dst='RJAA';save();renderAll();window.fmOpen()});await p.waitForTimeout(800);
const opts=await p.evaluate(()=>[...document.querySelectorAll('#fmBase option')].map(o=>o.value+':'+o.textContent).join(','));
await p.selectOption('#fmBase','relief');await p.waitForTimeout(1200);
const r=await p.evaluate(()=>{const u=[...document.querySelectorAll('#fm img, #fm image')].map(i=>i.src||i.getAttribute('href')||'').filter(s=>s.includes('cyberjapandata'));return {n:u.filter(s=>s.includes('/relief/')).length,other:u.filter(s=>!s.includes('/relief/')).length,maxZ:Math.max(...u.filter(s=>s.includes('/relief/')).map(s=>+s.split('/relief/')[1].split('/')[0])),lbl:document.getElementById('fmBaseL').textContent,saved:JSON.parse(localStorage.getItem('ifr-fm')).base}});
const ok=opts.includes('relief:色別標高')&&r.n>0&&r.maxZ<=15&&r.lbl==='色別標高'&&r.saved==='relief'&&!errs.length;console.log(ok?'OK':'NG',opts,JSON.stringify(r),errs);await b.close()})();
