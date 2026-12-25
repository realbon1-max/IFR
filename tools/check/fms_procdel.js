const {chromium}=require('playwright');
// 回帰テスト：手順（STAR・進入）の waypoint を DEL＋LSK で消せる。滑走路・MAPt は INVALID DELETE。手順を選び直すと元に戻る（2026-12-25）
(async()=>{const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:390,height:844}})).newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const r=await p.evaluate(()=>{const A=DB.RJSN;const star=(A.star||[])[0];const app=(A.iac||[]).find(x=>/RNP/.test(x.n))||(A.iac||[])[0];
  S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'HAPPO',sidT:-1,sidE:0,star:star?star[0]:'',starE:0,app:app.n,arrMode:'full'};save();renderAll();window.fmsOpen();
  const D=fmsDbg,F=D.F(),o={star:star&&star[0],app:app.n};const sp=()=>document.querySelector('#fmsScr').innerText.split('\n').pop().trim();
  const ids=()=>window.fmsLegs().map(l=>l.seg+'|'+l.id+'|'+(l.role||''));
  const del=(id)=>{for(let pg=0;pg<12;pg++){D.go('FPL',pg);const t=document.querySelector('#fmsScr').innerText.split('\n');for(let n=1;n<=5;n++){if((t[2*n]||'').trim().split(/\s+/)[0]===id){F.sp='';D.key('DEL');D.key('LSKL'+n);const m=sp();F.flash=null;return m}}}return 'NOT FOUND'};
  o.before=ids();const L=window.fmsLegs();
  const st=L.find(l=>l.seg==='STAR'&&!/^RW/.test(l.id))||L.find(l=>l.seg==='APP'&&l.role!=='MAPt'&&!/^RW/.test(l.id));o.tgt=st&&st.seg+'|'+st.id;
  o.m1=del(st.id);o.after=ids();o.gone=!o.after.some(x=>x.startsWith(o.tgt+'|'));
  const mp=L.find(l=>l.role==='MAPt');o.mapt=mp&&mp.id;o.m2=mp?del(mp.id):'';o.mpStill=mp?ids().some(x=>x.split('|')[1]===mp.id):true;
  // 進入を選び直すと元に戻る
  S.proc.app='';save();renderAll();D.go('FPL',0);S.proc.app=app.n;save();renderAll();o.back=ids().some(x=>x.startsWith(o.tgt+'|'));
  return o});
const bad=[];if(!r.gone)bad.push('手順の waypoint が消えない '+r.tgt+' '+r.m1);if(r.m2!=='INVALID DELETE'&&r.mapt)bad.push('MAPt '+r.m2);if(!r.mpStill)bad.push('MAPt が消えた');if(!r.back)bad.push('選び直しても戻らない');
console.log(JSON.stringify({star:r.star,app:r.app,tgt:r.tgt,m1:r.m1,mapt:r.mapt,m2:r.m2,back:r.back}));console.log(bad.length?'NG '+bad.join(' / '):'OK',errs);await b.close();process.exit(bad.length||errs.length?1:0)})();
