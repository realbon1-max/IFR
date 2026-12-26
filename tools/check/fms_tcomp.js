// 回帰テスト：TEMP COMP の計算を実機の写真（新潟 RNP Z RWY10、OAT -11°C）と合わせる：4000→4400、1700→1870、RW10→0090、MDA 580→640（2026-12-26）
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext()).newPage();
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);await p.evaluate(()=>window.fmPgLoad&&fmPgLoad());await p.waitForFunction(()=>!!window.PGEO,null,{timeout:30000});
const r=await p.evaluate(()=>{S.route.dep='RJAF';S.route.dst='RJSN';S.route.rte='HAPPO Y155 HAKBA Y45 TERAD';S.proc={drw:'18',drwManual:1,sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'RNP Z RWY10',arrMode:'full'};save();renderAll();window.fmsOpen();
 const D=fmsDbg,F=D.F();F.posOk=true;let o0;const LL=fmsLegs().filter(l=>/APP|MISS/.test(l.seg)).map(l=>l.id+':'+l.alt+':'+l.seg+':'+!!l.pos+':'+!!l.hidden);D.go('LAND',0);F.sp='-11';D.key('LSKL2');o0=document.querySelector('#fmsScr').innerText;const o=[o0];for(let pg=0;pg<3;pg++){D.go('TCOMP',pg);o.push(document.querySelector('#fmsScr').innerText)}
 D.go('TCOMP',F._pages-1);F.sp='580';D.key('LSKL1');o.push(document.querySelector('#fmsScr').innerText);return o.join('\n=====\n')+'\nLL '+LL.join(' ')});
const ok=/4000A +4400A/.test(r)&&/1700A +1870A/.test(r)&&/RW10 +0077 +0090/.test(r)&&/0580 +0640/.test(r);console.log(ok?'OK':'NG\n'+r);process.exitCode=ok?0:1;await b.close()})();
