// 回帰テスト：LPV/LP のミニマがある進入すべてに、チャートの MSAS チャンネルと FAS データ（同じ版）があるか
// node fas_check.js [http://localhost:8765/]
const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
(async()=>{const url=process.argv[2]||'http://localhost:8765/';const F=JSON.parse(fs.readFileSync(path.join(__dirname,'../aip/fas.json')));
const b=await chromium.launch();const p=await (await b.newContext()).newPage();await p.goto(url);await p.waitForTimeout(1500);
const r=await p.evaluate(F=>{const o=[];const nk=n=>n.replace(/[\s()]/g,'').toUpperCase();for(const k in DB){(DB[k].iac||[]).forEach(x=>{const ls=(x.m||[]).map(m=>m.l);if(!ls.some(l=>l==='LPV'||l==='LP'))return;const e=(x.eff||'').replace(/-/g,'');const f=F[k]&&F[k][nk(x.n)+'@'+e];o.push([k,x.n,f?(f.ch?'OK':'NOCH'):(F[k]&&F[k][nk(x.n)]?'EFF':'NG')])})}return o},F);
const ng=r.filter(x=>x[2]!=='OK');console.log('LPV/LP approaches',r.length,'NG',ng.length);ng.forEach(x=>console.log(' ',x.join(' ')));await b.close();process.exit(ng.length?1:0)})();
