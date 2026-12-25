const {chromium}=require('playwright');
// 回帰テスト：RADIO ページの周波数は小数点なしでも入る（1187→118.700 など）。範囲外は INVALID ENTRY（2026-12-25）
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const r=await p.evaluate(()=>{window.fmsOpen();const D=fmsDbg,F=D.F();const o=[];const sp=()=>document.querySelector('#fmsScr').innerText.split('\n').pop().trim();
  const T=[['1187','L1','com1','118.700'],['118.7','R1','com2','118.700'],['11872','L1','com1','118.720'],['118725','L1','com1','118.725'],['1269','R1','com2','126.900'],
    ['1117','L2','nav1','111.70'],['11170','R2','nav2','111.70'],['110.3','L2','nav1','110.30'],['1000','L1','com1',null],['1400','L1','com1',null],['117.0','L1','com1',null]];
  for(const [t,l,k,want] of T){D.go('RADIO');F.sp='';F.flash=null;const before=F.radio[k];for(const c of t)D.key(c==='.'?'.':c);D.key('LSK'+l);const got=F.radio[k];
    const ok=want?got===want:(got===before&&sp()==='INVALID ENTRY');o.push((ok?'OK ':'NG ')+t+' -> '+k+' '+got+(want?'':' ('+sp()+')'))}
  return o});
console.log(r.join('\n'));const bad=r.filter(x=>x.startsWith('NG'));console.log(bad.length?'NG':'OK',errs);await b.close();process.exit(bad.length||errs.length?1:0)})();
