// 回帰テスト：入力欄の例（placeholder）と入力した文字が欄の幅に収まるか（スマホ幅 360・390・412px）。2026-12-28
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();let bad=[];for(const w of [360,390,412]){const p=await (await b.newContext({viewport:{width:w,height:900}})).newPage();
await p.goto('http://localhost:8765/');await p.waitForTimeout(1500);
const r=await p.evaluate(()=>{const c=document.createElement('canvas').getContext('2d');const out=[];
 document.querySelectorAll('input[placeholder],input.code').forEach(el=>{const cs=getComputedStyle(el);c.font=cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
  const t=el.placeholder||'RJTT';const need=Math.max(c.measureText(t).width,el.classList.contains('code')?c.measureText('RJTT').width:0);const avail=el.clientWidth-parseFloat(cs.paddingLeft)-parseFloat(cs.paddingRight);
  if(el.clientWidth>0&&need>avail+0.5)out.push(el.id+':'+t)});return out});bad=bad.concat(r.map(x=>w+' '+x))}
console.log(bad.length?'NG':'OK',JSON.stringify(bad));process.exitCode=bad.length?1:0;await b.close()})();
