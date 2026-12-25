// 全ページの描画と LSK 総当たり（状態ごと）
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const ST=process.argv[2];const b=await chromium.launch();const p=await (await b.newContext({viewport:{width:1100,height:900}})).newPage();
const errs=[];p.on('pageerror',e=>errs.push('PE '+e.message));p.on('console',m=>{if(m.type()==='error'&&!/net::|Failed to load|ERR_|favicon|open-meteo|jsdelivr|fonts/.test(m.text()))errs.push('CE '+m.text().slice(0,200))});
await p.goto('http://localhost:8765/');await p.evaluate(()=>localStorage.removeItem('ifr-fms'));await p.reload();await p.waitForTimeout(1500);
const ALL={pageErr:[],ex:[],silent:[]};{await p.reload();await p.waitForTimeout(1200);await p.evaluate(()=>{window.fmsOpen()});await p.waitForTimeout(800);
const res=await p.evaluate((ST)=>{
  const F=()=>fmsDbg.F();const out={pageErr:[],ex:[],silent:[]};let lastErr='';const ce=console.error;console.error=(...a)=>{lastErr=String(a[0]&&a[0].message||a[0]).slice(0,120)+' @'+String(a[0]&&a[0].stack||'').split('\n')[1];ce(...a)};
  const setPlan=(full)=>{const f=F();f.link=false;f.own={route:{dep:full?'RJAF':'',dst:full?'RJSN':'',alt:full?'RJSC':'',rte:full?'HAPPO Y155 HAKBA Y45 TERAD':''},proc:full?{drw:'18',drwManual:1,sid:'HAPPO',sidT:-1,sidE:0,star:'TERAD WEST ARRIVAL',starE:0,app:'RNP Z RWY10',arrMode:'star'}:{drw:'',sid:'',sidT:-1,sidE:0,star:'',starE:0,app:'',arrMode:'star',vecNm:10}}};
  const base=()=>{const f=F();fmsDbg.simStop();f.mot=null;f.motSus=null;f.cal=null;f.missAct=false;f.altAct=false;f.ofs='';f.hs=null;f.os=null;f.susp=false;f.dto=null;f.vec=null;f.dirMode=false;f.mod=null;f.sp='';f.flash=null;f.fs=null;f.pos=null;f.act=1;f.pat={};f.holds={};f.vc={};f.spdLatch=null;f.posOk=false;f.posLd=null};
  const states={
    empty:()=>{base();setPlan(false)},
    ground:()=>{base();setPlan(true)},
    enr:()=>{base();setPlan(true);const f=F();const L=fmsLegs();const i=L.findIndex(l=>l.id==='TERAD');f.act=i;const a=L[i-1].pos,b=L[i].pos;f.pos=[a[0]+(b[0]-a[0])*0.3,a[1]+(b[1]-a[1])*0.3];f.hdgT=crs(a,b);f.posOk=true;f.fs={to:Date.now()-600000,land:null,air:10,gnd:10}},
    app:()=>{states.enr();const f=F();const L=fmsLegs();const i=L.findIndex(l=>l.role==='FAF');f.act=i;f.pos=L[i-1].pos.slice();f.missAct=true},
    mot:()=>{states.enr();document.getElementById('fmsMot').click()},
  };
  const pages=Object.keys(fmsDbg.PAGES);
  const scr=()=>document.getElementById('fmsScr').innerText;
  const core=()=>{const f=F();return JSON.stringify([f.own,f.act,f.vc,f.pat,f.holds,f.ofs,f.missAct,f.altAct,f.cfg,f.mapOpt,f.minSel,f.raim,f.rnpM,f.etd,f.trueHdg,f.mdaPub,f.altR,f.arcInt])};
  const sig=()=>{const f=F();return JSON.stringify([f.own,f.page,f.pg,f.sp,f.flash,f.act,f.vc,f.pat,f.holds,f.ofs,f.missAct,f.altAct,f.dto&&1,f.mot&&1,f.cfg,f.mapOpt,f.minSel,f.raim,f.pw&&Object.keys(f.pw).length,f.fpls&&Object.keys(f.fpls).length,f.rnpM,f.etd,f.trueHdg,f.mdaPub,f.altR,f.arcInt,f.cal&&1,JSON.stringify(fmsDbg.X)])};
  const vals=['*DELETE*','R5','120','TERAD','1234','N3530.0E13945.0','A','/5000'];
  for(const st of [ST]){
    for(const pg of pages){
      try{states[st]();fmsDbg.go(pg,0);const n=F()._pages||1;for(let k=0;k<Math.min(n,8);k++){fmsDbg.go(pg,k);if(/PAGE ERROR/.test(scr()))out.pageErr.push(st+' '+pg+' '+(k+1)+' : '+lastErr)}}catch(e){out.ex.push(st+' '+pg+' draw '+e.message)}
      for(const sd of ['L','R'])for(let i=1;i<=6;i++){
        for(const v of vals){
          try{states[st]();fmsDbg.go(pg,0);if(F().page!==pg)continue;F().sp=v;F().flash=null;const s0=sig(),c0=core();fmsDbg.key('LSK'+sd+i);const s1=sig(),c1=core();if(F().flash==='INVALID ENTRY'&&c0!==c1)out.ex.push(st+' '+pg+' LSK'+sd+i+' '+v+' : CHANGED+INVALID');if(/PAGE ERROR/.test(scr()))out.pageErr.push(st+' '+pg+' LSK'+sd+i+' '+v+' : '+lastErr);
            if(s0===s1)out.silent.push(st+'|'+pg+'|'+sd+i+'|'+v)}
          catch(e){out.ex.push(st+' '+pg+' LSK'+sd+i+' '+v+' : '+e.message)}}}}}
  return out},ST);ALL.pageErr.push(...res.pageErr);ALL.ex.push(...res.ex);ALL.silent.push(...res.silent);console.log(ST,'done',res.ex.length,res.silent.length)}
const res=ALL;res.errs=[...new Set(errs)];fs.writeFileSync('a1_'+ST+'.json',JSON.stringify(res,null,1));
console.log('pageErr',res.pageErr.length,'ex',res.ex.length,'silent',res.silent.length,'console',res.errs.length);
console.log(res.pageErr.slice(0,30).join('\n'));console.log(res.ex.slice(0,30).join('\n'));console.log(res.errs.slice(0,20).join('\n'));
await b.close()})();
