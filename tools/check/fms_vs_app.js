// 回帰テスト：FMS の進入の fix の並びが、アプリの経路図の線（C.arr.appTrack）と同じか。全飛行場・全進入・全 STAR で確かめる。
//  使い方：アプリをローカルで開ける状態にして  node fms_vs_app.js http://localhost:8765/
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const url=process.argv[2]||'http://localhost:8765/';const b=await chromium.launch();const p=await (await b.newContext()).newPage();
await p.goto(url);await p.waitForFunction(()=>typeof DB!=='undefined');await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
const r=await p.evaluate(()=>{const bad=[],mis=[];let n=0;const k0=t=>Math.cos(t[0][0]*Math.PI/180);
  const near=(pt,tr)=>{const k=k0(tr);let best=1e9,s=0,acc=0,bs=0;for(let i=1;i<tr.length;i++){const A=[tr[i-1][1]*60*k,tr[i-1][0]*60],B=[tr[i][1]*60*k,tr[i][0]*60],P=[pt[1]*60*k,pt[0]*60];const vx=B[0]-A[0],vy=B[1]-A[1],L2=vx*vx+vy*vy||1e-9;let t=((P[0]-A[0])*vx+(P[1]-A[1])*vy)/L2;t=Math.max(0,Math.min(1,t));const d=Math.hypot(P[0]-(A[0]+vx*t),P[1]-(A[1]+vy*t));if(d<best){best=d;bs=acc+Math.sqrt(L2)*t}acc+=Math.sqrt(L2)}return {d:best,s:bs}};
  for(const ic in DB){const A=DB[ic];if(!(A.iac||[]).length)continue;const stars=[null,...(A.star||[]).map(r=>r[0])];
    for(const x of A.iac)for(const st of stars){S.route.dep='RJTT';S.route.dst=ic;S.route.rte='';S.proc={drw:'34R',sid:'',star:st||'',starE:0,arrMode:st?'star':'full',app:x.n};
      let C;try{C=routeCalc()}catch(e){bad.push(ic+' '+x.n+' calc '+e.message);continue}const tr=C.arr&&C.arr.appTrack;if(!tr||tr.length<2)continue;n++;
      let L;try{L=window.fmsLegs()}catch(e){bad.push(ic+' '+x.n+' fms '+e.message);continue}
      const ap=[];for(const l of L){if(l.seg==='MISS'||l.role==='MAPt')break;if(l.seg==='APP'&&l.pos)ap.push(l)}
      let last=-1;for(const l of ap){const q=near(l.pos,tr);if(q.d>0.6){bad.push(ic+' '+x.n+(st?' / '+st:'')+'：'+l.id+' が経路図の線から '+q.d.toFixed(1)+'NM');mis.push({a:ic,c:x.n,st:st||'',fx:l.id,d:+q.d.toFixed(1)});break}if(q.s<last-0.3){bad.push(ic+' '+x.n+(st?' / '+st:'')+'：'+l.id+' の順番が逆');break}last=q.s}
      const ids=ap.map(l=>l.id);if(new Set(ids).size!==ids.length)bad.push(ic+' '+x.n+(st?' / '+st:'')+'：同じ fix が2回 '+ids.join(' '))}}
  return {n,bad,mis}});
// 違いが残る進入は、照合ページの「不確定」に入れる（build.js が読む）
const M={};for(const m of r.mis){const k=m.a+'|'+m.c;(M[k]=M[k]||{a:m.a,k:'APP',c:m.c,n:m.c,ex:[]}).ex.push((m.st||'STAR なし')+'：'+m.fx+' '+m.d+'NM')}
fs.writeFileSync(path.join(__dirname,'fms_mismatch.json'),JSON.stringify(Object.values(M).map(x=>({a:x.a,k:'APP',c:x.c,n:x.n,why:'アプリの経路図の線と FMS の進入の fix が合っていない（アプリ側が進入の fix を一部しか持っていない）。例：'+x.ex.slice(0,3).join('、')})),null,1));
await b.close();console.log('checked',r.n,'NG',r.bad.length);r.bad.slice(0,60).forEach(x=>console.log(' ',x));process.exit(r.bad.length?1:0)})();
