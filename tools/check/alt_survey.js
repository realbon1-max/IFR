// 進入の fix に高度が入っているかの調べ（IAF・IF・FAF と全 fix）。node alt_survey.js http://localhost:8765/
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const url=process.argv[2]||'http://localhost:8765/';const b=await chromium.launch();const p=await (await b.newContext()).newPage();
await p.goto(url);await p.waitForFunction(()=>typeof DB!=='undefined');await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
const r=await p.evaluate(()=>{const rows=[];
  for(const ic in DB){const A=DB[ic];for(const x of (A.iac||[])){S.route.dep='RJTT';S.route.dst=ic;S.route.rte='';S.proc={drw:'34R',sid:'',star:'',starE:0,arrMode:'full',app:x.n};
    try{routeCalc()}catch(e){continue}let L;try{L=window.fmsLegs()}catch(e){continue}
    const ap=[];for(const l of L){if(l.seg==='MISS'||l.role==='MAPt')break;if(l.seg==='APP')ap.push(l)}if(!ap.length)continue;
    const miss=ap.filter(l=>!l.alt).map(l=>l.id),key=ap.filter(l=>!l.alt&&/^(IAF|IF|FAF)$/.test(l.role||'')).map(l=>l.role+':'+l.id);
    rows.push({a:ic,n:x.n,nfix:ap.length,miss,key})}}return rows});
const keyMiss=r.filter(x=>x.key.length),anyMiss=r.filter(x=>x.miss.length);
fs.writeFileSync(path.join(__dirname,'alt_survey.json'),JSON.stringify(r,null,0));
console.log('approaches',r.length,'complete',r.length-anyMiss.length,'keyMiss',keyMiss.length,'(fixes',keyMiss.reduce((s,x)=>s+x.key.length,0)+')','anyMissFixes',anyMiss.reduce((s,x)=>s+x.miss.length,0));
keyMiss.forEach(x=>console.log(' ',x.a,x.n,x.key.join(' ')));await b.close()})();
