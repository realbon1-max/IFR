// 全飛行場：SID・STAR・進入を模擬飛行で最後まで飛ばす（止まる・回り続ける・位置が壊れる・例外）
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await (await b.newContext()).newPage();
const errs=[];p.on('pageerror',e=>errs.push('PE '+e.message));
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
await p.evaluate(()=>{window.fmsOpen()});await p.waitForTimeout(2500);
const res=await p.evaluate(async()=>{const F=fmsDbg.F();const out=[];let n=0;const ST=[];
  const fly=(tag,setup,startIdx)=>{try{fmsDbg.simStop();Object.assign(F,{mot:null,motSus:null,cal:null,missAct:false,altAct:false,ofs:'',hs:null,os:null,susp:false,dto:null,vec:null,mod:null,pat:{},holds:{},fs:null,hdgT:null,tdI:null});
      setup();const L=fmsLegs();if(L.length<2){out.push(tag+' : 区間が作れない（'+L.length+'）');return}const si=startIdx(L);if(si==null||si<1||!L[si-1].pos){out.push(tag+' : 開始できない');return}
      F.act=si;F.pos=L[si-1].pos.slice();F.src='SIM';F.sim.x=16;F.open=false;let last=F.act,stuck=0,k=0,minD=1e9;
      for(k=0;k<1500;k++){fmsDbg.tick();const Lc=fmsLegs();if(!F.pos||!isFinite(F.pos[0])||!isFinite(F.pos[1])){out.push(tag+' : 位置が壊れた act='+(Lc[F.act]||{}).id);return}
        if(F.fs&&F.fs.land)break;if(F.act!==last){last=F.act;stuck=0;minD=1e9}else{stuck++;const t=Lc[F.act];if(t&&t.pos){const d=gc(F.pos,t.pos);if(d<minD-0.05){minD=d;stuck=Math.min(stuck,20)}}}
        if(stuck>120){const t=Lc[F.act];out.push(tag+' : '+(t?t.id+'('+t.seg+')':'?')+' に着かない（'+(t&&t.pos?gc(F.pos,t.pos).toFixed(1):'-')+'NM で回り続け）');return}}
      if(k>=1500)out.push(tag+' : 終わらない');ST.push([k,F.fs&&F.fs.land?1:0,F.act,fmsLegs().length])}catch(e){out.push(tag+' : 例外 '+e.message)}};
  for(const D of Object.keys(DB)){const A=DB[D];
    (A.iac||[]).forEach(x=>{n++;fly(D+' APP '+x.n,()=>{S.route.dep='';S.route.dst=D;S.route.alt='';S.route.rte='';S.proc={drw:'',sid:'',sidT:-1,sidE:0,star:'',starE:0,app:x.n,arrMode:'full'};},L=>{const i=L.findIndex(l=>l.seg==='APP');return Math.max(1,i)})});
    (A.star||[]).forEach(s=>{n++;fly(D+' STAR '+s[0],()=>{S.route.dep='';S.route.dst=D;S.route.alt='';S.route.rte='';S.proc={drw:'',sid:'',sidT:-1,sidE:0,star:s[0],starE:0,app:'',arrMode:'star'};},L=>{const i=L.findIndex(l=>l.seg==='STAR');return Math.max(1,i)})});
    (A.sid||[]).forEach(s=>{n++;let rwid=((A.rw||[])[0]||{}).id||'';let sT=-1;try{const E=fmsDbg.entriesFor?fmsDbg.entriesFor(A.sid,s[0]):null;const e=E&&E.rw&&E.rw[0];if(e&&e[0]&&e[0][0])rwid=e[0][0];if(E&&!E.rw.length&&E.tr.length)sT=0}catch(x){}fly(D+' SID '+s[0],()=>{S.route.dep=D;S.route.dst='';S.route.alt='';S.route.rte='';S.proc={drw:rwid,drwManual:1,sid:s[0],sidT:sT,sidE:0,star:'',starE:0,app:'',arrMode:'star'};},L=>1)});
  }
  F.open=true;const land=ST.filter(x=>x[1]).length;const ks=ST.map(x=>x[0]).sort((a,b)=>a-b);return {n,out,stat:{done:ST.length,land,kmed:ks[ks.length>>1],kmax:ks[ks.length-1],notLast:ST.filter(x=>x[2]<x[3]-1&&!x[1]).length}}});
res.errs=[...new Set(errs)];fs.writeFileSync('a2.json',JSON.stringify(res,null,1));console.log(JSON.stringify(res.stat));console.log('flights',res.n,'problems',res.out.length,'errs',res.errs.length);console.log(res.out.slice(0,60).join('\n'));console.log(res.errs.slice(0,10).join('\n'));await b.close()})();
