/* ============================================================
   FMS エミュレーター（Honeywell Primus Epic 風の MCDU）
   ・計画は MOD（変更中）として持ち、EXEC でアプリの計画（S.route／S.proc）に書き込む
   ・練習・ブリーフィング用の参考。実機の FMS の動作を保証するものではない
   ============================================================ */
(function(){
'use strict';
const W=24;                                   // 1 行の文字数
const F={open:false,page:'IDX',pg:0,sp:'',msgs:[],mod:null,log:[],t0:null,
  dep:{mode:'RWY'},arr:{mode:'APPR'},dirSel:null,
  pos:null,src:'SIM',sim:{run:false,x:1,gs:null,timer:null},act:1,dto:null,gpsW:null,
  rng:20,hideMap:false};
window.FMS=F;
const LS='ifr-fms';
try{const v=JSON.parse(localStorage.getItem(LS)||'{}');if(v.rng)F.rng=v.rng;if(v.hideMap)F.hideMap=true;if(v.src)F.src=v.src}catch(e){}
const saveF=()=>{try{localStorage.setItem(LS,JSON.stringify({rng:F.rng,hideMap:F.hideMap,src:F.src}))}catch(e){}};

/* ---------- 計画（MOD）の扱い ---------- */
const clone=o=>JSON.parse(JSON.stringify(o));
function activePlan(){const P=procSel();return {route:{dep:S.route.dep||'',dst:S.route.dst||'',rte:S.route.rte||''},proc:clone(P)}}
function plan(){return F.mod||activePlan()}
function mod(){if(!F.mod)F.mod=activePlan();return F.mod}
// 計画を一時的に S に入れて計算する（終わったら元に戻す）
function withPlan(pl,fn){const k={dep:S.route.dep,dst:S.route.dst,rte:S.route.rte,depMode:S.route.depMode,arrRule:S.route.arrRule};const P=procSel();const kp=clone(P);
  try{S.route.dep=pl.route.dep;S.route.dst=pl.route.dst;S.route.rte=pl.route.rte;S.route.depMode='ifr';S.route.arrRule='ifr';
    for(const x in P)delete P[x];Object.assign(P,clone(pl.proc));return fn()}
  catch(e){console.error(e);return null}
  finally{Object.assign(S.route,k);for(const x in P)delete P[x];Object.assign(P,kp)}}
function exec(){if(!F.mod&&!F.dtoMod)return msg('NO MOD');
  if(F.mod){const m=F.mod;const chg=m.route.dep!==S.route.dep||m.route.dst!==S.route.dst;
    S.route.dep=m.route.dep;S.route.dst=m.route.dst;S.route.rte=m.route.rte;S.route.depMode='ifr';S.route.arrRule='ifr';
    const P=procSel();for(const x in P)delete P[x];Object.assign(P,m.proc);
    if(chg){try{S.wx=S.wx||{}}catch(e){}}
    S._aw=null;try{if(typeof MAP!=='undefined'&&MAP)MAP.key=''}catch(e){}
    save();try{renderAll()}catch(e){console.error(e)}F.mod=null;F.act=Math.min(F.act,Math.max(1,legs().length-1))}
  if(F.dtoMod){F.dto=F.dtoMod;F.dtoMod=null;F.act=F.dto.i}
  draw();}
function cancelMod(){F.mod=null;F.dtoMod=null;draw()}

/* ---------- 経路（区間）の組み立て ---------- */
const mv=pl=>{const A=ap(pl.route.dst)||ap(pl.route.dep);return A&&A.mv!=null?A.mv:-8};
const magOf=(t,v)=>((t-v)%360+360)%360;
const fmtAlt=c=>{if(!c)return '';const [t,a,b]=c;const f=x=>x==null?'':(x>=18000?'FL'+Math.round(x/100):String(x));
  if(t==='+')return f(a)+'A';if(t==='-')return f(a)+'B';if(t==='B'||(a!=null&&b!=null&&t!=='@'))return f(a)+'A'+f(b)+'B';return f(a)};
// 航路部分：入力した経路を、航空路の途中の fix まで展開した一覧
function enrList(rte){const r=parseRoute(rte||'');const E=[];if(!r.pts.length)return E;E.push({fix:r.pts[0],via:'DCT'});
  r.legs.forEach(l=>E.push({fix:l.b,via:l.via}));return E}
function rteOf(E){if(!E.length)return '';const out=[E[0].fix];let k=1;
  while(k<E.length){const v=E[k].via;if(v&&v!=='DCT'&&NAV.R[v]){let j=k;while(j+1<E.length&&E[j+1].via===v)j++;out.push(v,E[j].fix);k=j+1}else{out.push(E[k].fix);k++}}
  return out.join(' ')}
const LC={};function legsOf(pl){const key=JSON.stringify([pl.route,pl.proc,S.fpl.tas,!!window.PGEO]);if(LC[key])return LC[key];const r=legsOf0(pl);const ks=Object.keys(LC);if(ks.length>3)delete LC[ks[0]];LC[key]=r;return r}
function legsOf0(pl){return withPlan(pl,()=>{const C=routeCalc();const out=[];const v=mv(pl);const P=procSel();const dep=ap(pl.route.dep),dst=ap(pl.route.dst);
  const add=(id,seg,via,extra)=>{const p=/^RW\d/.test(id)?null:fixPos(id);const last=out[out.length-1];if(last&&last.id===id)return last;const o=Object.assign({id,seg,via:via||'',pos:p,alt:''},extra||{});out.push(o);return o};
  // 出発
  if(dep){const rw=P.drw?rwyOf(pl.route.dep,P.drw):null;add(P.drw?'RW'+P.drw:pl.route.dep,'ORIG','',{pos:rw&&rw.t?rw.t:dep.p,ap:pl.route.dep})}
  if(C&&C.sid&&dep){const s=(dep.sid||[]).find(x=>x[0]===P.sid);const cd=s&&s[4]||{};[...C.sid.ent,...C.sid.trn].forEach(f=>{const o=add(f,'SID',P.sid||'DCT');if(cd[f])o.alt=fmtAlt(cd[f])})}
  // 航路
  const E=enrList(pl.route.rte);const starF=C&&C.arr&&C.arr.fixes||[];
  E.forEach((e,k)=>{if(out.some(o=>o.id===e.fix&&o.seg==='SID')){const o=out.find(o=>o.id===e.fix);o.ei=k;return}const o=add(e.fix,'ENR',e.via);o.ei=k});
  out.slot=out.length;      // 航路の最後に fix を足す位置
  if(C&&C.arr&&dst){const a=C.arr;const s=(dst.star||[]).find(x=>x[0]===P.star);const cd=s&&s[4]||{};
    if(P.star&&P.arrMode==='star')a.fixes.forEach(f=>{const o=add(f,'STAR',P.star);if(cd[f])o.alt=fmtAlt(cd[f])});
    const x=(dst.iac||[]).find(q=>q.n===P.app);
    if(x){const G=window.PGEO&&PGEO[pl.route.dst]&&PGEO[pl.route.dst]['APP|'+x.n];
      if(G&&G.F&&G.F.length){let miss=false;G.F.forEach(f=>{const lb=String(f[3]||'');const rm=lb.match(/^(IAF|IF|FAF|MAPt)\b/);
          const o=add(f[0],miss?'MISS':'APP',miss?'MISSED APPR':appShort(x.n),{pos:[f[1],f[2]]});if(rm)o.role=rm[1];o.alt=altTxt(lb.replace(/^(IAF|IF|FAF|MAPt)\s*/,''));
          if(!miss&&(/^RW\d/.test(f[0])||f[0]==='MAPt'||(rm&&rm[1]==='MAPt'))){o.role=o.role||'MAPt';miss=true}})}
      else{const af=a.appFix||[];af.filter(f=>f[1]!=='MA').forEach(f=>{const o=add(f[0],'APP',appShort(x.n));o.role=f[1]});
        add(a.rw?'RW'+a.rw:pl.route.dst,'APP',appShort(x.n),{pos:a.rw&&rwyOf(pl.route.dst,a.rw)?rwyOf(pl.route.dst,a.rw).t:dst.p,ap:pl.route.dst,role:'MAPt'});
        af.filter(f=>f[1]==='MA').forEach(f=>{const o=add(f[0],'MISS','MISSED APPR');o.role='MA'})}}
    else add(pl.route.dst,'DEST','',{pos:dst.p,ap:pl.route.dst})}
  else if(dst)add(pl.route.dst,'DEST','',{pos:dst.p,ap:pl.route.dst});
  // 区間のコース・距離
  for(let i=1;i<out.length;i++){const a=out[i-1].pos,b=out[i].pos;if(a&&b){out[i].d=gc(a,b);out[i].crs=magOf(crs(a,b),v)}}
  out.E=E;out.C=C;return out})||[]}
function legs(){return legsOf(plan())}
function altTxt(t){t=String(t||'').trim();let m=t.match(/^≥\s*(\d{3,5})/);if(m)return m[1]+'A';m=t.match(/^≤\s*(\d{3,5})/);if(m)return m[1]+'B';m=t.match(/^(\d{3,5})\b/);return m?m[1]:''}
function appShort(n){return String(n||'').replace(/ or (LOC|LDA|NDB|VOR)( [A-Z])?/,'').replace(/\s+/g,' ').trim()}

/* ---------- 入力の処理 ---------- */
function msg(t){F.msgs.unshift({t,at:Date.now()});F.msgs=F.msgs.slice(0,20);F.flash=t;draw();try{navigator.vibrate&&navigator.vibrate(30)}catch(e){}}
const isFix=n=>!!fixPos(n)||!!NAV.F[n];
function enrInsert(k,txt){const pl=mod();const E=enrList(pl.route.rte);const t=txt.toUpperCase().replace(/\s+/g,'.');
  let m=t.match(/^([A-Z]{1,2}\d{1,3}[A-Z]?)\.([A-Z0-9]{2,5})$/);
  if(m&&NAV.R[m[1]]){const aw=m[1],to=m[2];const prev=E[k-1];if(!prev)return msg('INVALID ENTRY');
    if(!NAV.R[aw].p.includes(prev.fix))return msg('NOT ON AIRWAY');if(!NAV.R[aw].p.includes(to))return msg('NOT ON AIRWAY');
    const seg=awySeg(aw,prev.fix,to);if(!seg)return msg('INVALID ENTRY');
    const ins=seg.map(s=>({fix:s.b,via:aw}));E.splice(k,0,...ins);fixNext(E,k+ins.length)}
  else{if(!/^[A-Z0-9]{2,5}$/.test(t))return msg('INVALID ENTRY');
    if(!withPlan(pl,()=>!!fixPos(t)))return msg('NOT IN DATA BASE');
    E.splice(k,0,{fix:t,via:'DCT'});fixNext(E,k+1)}
  pl.route.rte=rteOf(E);F.sp='';draw()}
function fixNext(E,j){const n=E[j],p=E[j-1];if(!n||!p)return;if(n.via&&n.via!=='DCT'){const R=NAV.R[n.via];if(!R||!R.p.includes(p.fix)||!R.p.includes(n.fix)||Math.abs(R.p.indexOf(p.fix)-R.p.indexOf(n.fix))!==1)n.via='DCT'}}
function enrDelete(k){const pl=mod();const E=enrList(pl.route.rte);if(!E[k])return msg('INVALID DELETE');E.splice(k,1);fixNext(E,k);pl.route.rte=rteOf(E);F.sp='';draw()}

/* ---------- 画面（14 行 × 24 文字） ---------- */
let SCR;
function blank(){SCR=[];for(let r=0;r<14;r++)SCR.push({c:Array(W).fill(' '),k:Array(W).fill('w'),s:r%2===1&&r<13})}
function put(r,col,txt,k){txt=String(txt);for(let i=0;i<txt.length;i++){const c=col+i;if(c<0||c>=W)continue;SCR[r].c[c]=txt[i];SCR[r].k[c]=k||'w'}}
const putR=(r,txt,k)=>put(r,W-String(txt).length,txt,k);
const putC=(r,txt,k)=>put(r,Math.floor((W-String(txt).length)/2),txt,k);
function title(t,pg,n,k){putC(0,t,k||'w');if(n>1)putR(0,(pg+1)+'/'+n,'w')}
const row=i=>i*2;      // LSK i（1–6）の行
const lab=i=>i*2-1;    // その上のラベル行
function pad(s,n){s=String(s);return s.length>n?s.slice(0,n):s}

/* ---------- 各ページ ---------- */
const PAGES={};
PAGES.IDX={draw(){title('INDEX');put(row(1),0,'<FLT PLAN');put(row(2),0,'<DEP/ARR');put(row(3),0,'<DIRECT TO');put(row(4),0,'<PROGRESS');put(row(5),0,'<PERF INIT');put(row(6),0,'<MESSAGES');
    putR(row(1),'NAV IDENT>');putR(row(2),'POS/SIM>');putR(row(6),'HELP>')},
  lsk(s,i){const L={1:'FPL',2:'DEPARR',3:'DIR',4:'PROG',5:'PERF',6:'MSG'},R={1:'IDENT',2:'NAV',6:'HELP'};go((s==='L'?L:R)[i])}};
PAGES.IDENT={draw(){title('NAV IDENT');const ai=(document.getElementById('airacHdr')||{}).textContent||'';
    put(lab(1),1,'ACTIVE DATA BASE','c');put(row(1),0,ai.replace('AIRAC ','').trim()||'---','g');
    put(lab(2),1,'NAV DATA','c');put(row(2),0,'JAPAN AIP','w');
    put(lab(3),1,'DATE/TIME (UTC)','c');const d=new Date();put(row(3),0,d.toISOString().slice(0,10)+' '+d.toISOString().slice(11,16)+'Z','w');
    put(lab(4),1,'NOTE','c');put(row(4),0,'TRAINING/BRIEFING ONLY','a');
    put(row(6),0,'<INDEX');putR(row(6),'POS/SIM>')},
  lsk(s,i){if(i===6)go(s==='L'?'IDX':'NAV')}};
PAGES.NAV={draw(){title('POS / SIMULATOR');const p=F.pos;
    put(lab(1),1,'POS SOURCE','c');put(row(1),0,'<'+(F.src==='GPS'?'GPS':'SIM'),'g');putR(lab(1),'SIM SPEED ','c');putR(row(1),'X'+F.sim.x+'>','w');
    put(lab(2),1,'PPOS','c');put(row(2),0,p?llTxt(p):'----------','w');
    put(lab(3),1,'GS KT','c');put(row(3),0,String(Math.round(simGs())),'w');putR(lab(3),'SIM ','c');
    if(F.src==='SIM')putR(row(3),(F.sim.run?'STOP':'START')+'>',F.sim.run?'a':'g');
    putR(lab(4),'SIM POS ','c');if(F.src==='SIM')putR(row(4),'TO ORIGIN>','w');
    put(lab(5),1,'ACTIVE LEG','c');const L=legs();put(row(5),0,L[F.act]?L[F.act].id:'----','m');
    put(row(6),0,'<INDEX');putR(row(6),'PROGRESS>')},
  lsk(s,i){if(s==='L'&&i===1){F.src=F.src==='GPS'?'SIM':'GPS';saveF();srcApply();draw();return}
    if(s==='R'&&i===1){F.sim.x={1:4,4:16,16:64,64:1}[F.sim.x]||1;draw();return}
    if(s==='L'&&i===3){const v=+F.sp;if(F.sp&&v>=30&&v<=400){F.sim.gs=v;F.sp='';draw()}else if(F.sp)msg('INVALID ENTRY');return}
    if(s==='R'&&i===3&&F.src==='SIM'){F.sim.run?simStop():simStart();draw();return}
    if(s==='R'&&i===4&&F.src==='SIM'){simReset();draw();return}
    if(i===6)go(s==='L'?'IDX':'PROG')}};
PAGES.FPL={draw(){const L=legs();const pl=plan();const per=5;const uniq=[];
    for(let i=1;i<L.length;i++){if(i===L.slot)uniq.push({slot:true});uniq.push({i,l:L[i]})}if(!(L.slot<L.length))uniq.push({slot:true});
    const pages=1+Math.ceil(Math.max(0,uniq.length-(per-1))/per);F.pg=Math.min(F.pg,pages-1);
    title(F.mod?'MOD FLT PLAN':'ACTIVE FLT PLAN',F.pg,pages,F.mod?'a':'w');
    const start=F.pg===0?0:(per-1)+(F.pg-1)*per;const slots=[];
    if(F.pg===0){put(lab(1),1,'ORIGIN','c');putR(lab(1),'DEST ','c');put(row(1),0,pl.route.dep||'□□□□',pl.route.dep?'w':'a');putR(row(1),pl.route.dst||'□□□□',pl.route.dst?'w':'a');slots.push({orig:true})}
    const n=F.pg===0?per-1:per;
    for(let k=0;k<n;k++){const it=uniq[start+k];const ln=(F.pg===0?2:1)+k;if(!it)break;slots[ln-1]=it;
      if(it.slot){put(lab(ln),1,'ADD WPT','c');put(row(ln),0,'-----','w');continue}
      const l=it.l;const act=!F.mod&&it.i===F.act;
      const lb=(l.crs!=null?String(Math.round(l.crs)).padStart(3,'0')+'°':'    ')+(l.d!=null?' '+(l.d<10?l.d.toFixed(1):Math.round(l.d))+'NM':'');
      put(lab(ln),1,lb,'c');const via=l.seg==='ENR'?(l.via==='DCT'?'DCT':l.via):(l.seg==='SID'||l.seg==='STAR'||l.seg==='APP'||l.seg==='MISS'?pad(l.via,12):'');putR(lab(ln),via+' ','c');
      put(row(ln),0,pad(l.id+(l.role&&['IAF','IF','FAF','MAPt'].includes(l.role)&&l.id!=='MAPt'?' '+l.role:''),13),act?'m':(l.seg==='MISS'?'c':'w'));
      if(l.alt)putR(row(ln),l.alt,'w')}
    F._slots=slots;F._pages=pages;
    put(row(6),0,F.mod?'<CNCL MOD':'<DEP/ARR',F.mod?'a':'w');putR(row(6),F.pg===pages-1?'DEL FPL>':'PERF INIT>')},
  lsk(s,i){const sl=(F._slots||[])[i-1];
    if(i===6){if(s==='L'){F.mod?cancelMod():go('DEPARR')}else{if(F.pg===F._pages-1){const m=mod();m.route={dep:'',dst:'',rte:''};m.proc={drw:'',sid:'',sidE:0,sidT:-1,star:'',starE:0,app:'',arrMode:'star',vecNm:10};draw()}else go('PERF')}return}
    if(!sl)return;
    if(sl.orig){const v=F.sp.trim().toUpperCase();if(!v)return msg('INVALID ENTRY');if(!ap(v))return msg('NOT IN DATA BASE');const m=mod();
      if(s==='L'){m.route.dep=v;Object.assign(m.proc,{drw:'',sid:'',sidE:0,sidT:-1})}else{m.route.dst=v;Object.assign(m.proc,{star:'',starE:0,app:'',arrMode:'star'})}F.sp='';draw();return}
    if(s==='R')return msg('INVALID ENTRY');
    const L=legs();const sp=F.sp.trim();
    if(sl.slot){if(!sp)return;if(sp==='DELETE')return msg('INVALID DELETE');enrInsert(L.E.length,sp);return}
    const l=sl.l;
    if(!sp){F.sp=l.id.replace(/^RW/,'RW');draw();return}
    if(sp==='DELETE'){if(l.seg==='ENR'&&l.ei!=null)return enrDelete(l.ei);return msg('INVALID DELETE')}
    if(l.seg==='ENR'&&l.ei!=null)return enrInsert(l.ei,sp);
    if(l.seg==='SID'&&L.E.length===0)return enrInsert(0,sp);
    msg('INVALID ENTRY')}};
PAGES.DEPARR={draw(){title('DEP/ARR INDEX');const pl=plan();put(lab(1),1,'DEPART','c');put(row(1),0,'<'+(pl.route.dep||'----'));putR(lab(1),'ARRIVE ','c');putR(row(1),(pl.route.dst||'----')+'>');
    put(row(6),0,'<FLT PLAN');putR(row(6),'INDEX>')},
  lsk(s,i){const pl=plan();if(i===1){if(s==='L'){if(!pl.route.dep)return msg('NO ORIGIN');F.dep.mode='RWY';go('DEP')}else{if(!pl.route.dst)return msg('NO DEST');F.arr.mode=plan().proc.star?'STAR':'APPR';go('ARR')}}if(i===6)go(s==='L'?'FPL':'IDX')}};
function listPage(ttl,opts,sel,mode,head){const per=4;const pages=Math.max(1,Math.ceil(opts.length/per));F.pg=Math.min(F.pg,pages-1);title(ttl,F.pg,pages,F.mod?'a':'w');
  head();const sl=[];for(let k=0;k<per;k++){const o=opts[F.pg*per+k];if(!o)break;const ln=k+2;sl[ln]=o;put(row(ln),0,pad(o.t,19),o.v===sel?'g':'w');if(o.v===sel)putR(row(ln),'<SEL>','g')}
  if(!opts.length)put(row(2),0,'NONE','w');F._opts=sl}
PAGES.DEP={draw(){const pl=plan(),A=ap(pl.route.dep),P=pl.proc;if(!A){title('DEPARTURE');return}
    const head=()=>{put(lab(1),1,'RWY','c');put(row(1),0,'<'+(P.drw||'---'),F.dep.mode==='RWY'?'g':'w');putR(lab(1),'SID ','c');putR(row(1),(P.sid?pad(P.sid,12):'----')+'>',F.dep.mode==='SID'?'g':'w');
      put(row(6),0,'<DEP/ARR');putR(row(6),P.sid?(F.dep.mode==='TRANS'?'SID>':'TRANS>'):'FPL>')};
    let opts=[],sel='';
    if(F.dep.mode==='RWY'){opts=(A.rw||[]).map(r=>({t:'RW'+r.id,v:r.id}));sel=P.drw}
    else if(F.dep.mode==='SID'){opts=[{t:'NONE',v:''}].concat((A.sid||[]).filter(x=>!P.drw||(x[2]||[]).some(e=>!e[5]&&(e[0]||[]).some(r=>r.slice(0,2)===P.drw.slice(0,2)))||!(x[2]||[]).some(e=>!e[5])).map(x=>({t:x[0],v:x[0]})));sel=P.sid}
    else{const E=entriesFor(A.sid,P.sid);opts=[{t:'NONE',v:-1}].concat(E.tr.map((e,k)=>({t:e[10]||e[1][e[1].length-1],v:k})));sel=P.sidT}
    listPage('DEPARTURE '+pl.route.dep,opts,sel,F.dep.mode,head)},
  lsk(s,i){const m=()=>mod().proc;const P=plan().proc;
    if(i===1){F.dep.mode=s==='L'?'RWY':'SID';F.pg=0;draw();return}
    if(i===6){if(s==='L')go('DEPARR');else{if(!P.sid)go('FPL');else{F.dep.mode=F.dep.mode==='TRANS'?'SID':'TRANS';F.pg=0;draw()}}return}
    const o=(F._opts||[])[i];if(!o)return;
    if(F.dep.mode==='RWY'){m().drw=o.v;F.dep.mode='SID';F.pg=0}
    else if(F.dep.mode==='SID'){Object.assign(m(),{sid:o.v,sidE:0,sidT:-1});if(o.v){F.dep.mode='TRANS';F.pg=0}}
    else{m().sidT=o.v}
    draw()}};
PAGES.ARR={draw(){const pl=plan(),A=ap(pl.route.dst),P=pl.proc;if(!A){title('ARRIVAL');return}
    const head=()=>{put(lab(1),1,'STAR','c');put(row(1),0,'<'+(P.star&&P.arrMode==='star'?pad(P.star,11):'----'),F.arr.mode==='STAR'||F.arr.mode==='STRANS'?'g':'w');putR(lab(1),'APPR ','c');putR(row(1),(P.app?pad(appShort(P.app),11):'----')+'>',F.arr.mode==='APPR'?'g':'w');
      put(row(6),0,'<DEP/ARR');putR(row(6),P.star&&P.arrMode==='star'?(F.arr.mode==='STRANS'?'STAR>':'TRANS>'):'FPL>')};
    let opts=[],sel='';
    if(F.arr.mode==='APPR'){opts=[{t:'NONE',v:''}].concat((A.iac||[]).map(x=>({t:appShort(x.n),v:x.n})));sel=P.app}
    else if(F.arr.mode==='STAR'){opts=[{t:'NONE',v:''}].concat((A.star||[]).map(x=>({t:x[0],v:x[0]})));sel=P.arrMode==='star'?P.star:''}
    else{const E=entriesFor(A.star,P.star);const all=[...E.rw,...E.tr];opts=all.map((e,k)=>({t:e[10]||(e[0]&&e[0].length?'RW'+e[0].join('/'):e[1][0]),v:k}));sel=P.starE}
    listPage('ARRIVAL '+pl.route.dst,opts,sel,F.arr.mode,head)},
  lsk(s,i){const m=()=>mod().proc;const P=plan().proc;
    if(i===1){F.arr.mode=s==='L'?'STAR':'APPR';F.pg=0;draw();return}
    if(i===6){if(s==='L')go('DEPARR');else{if(!(P.star&&P.arrMode==='star'))go('FPL');else{F.arr.mode=F.arr.mode==='STRANS'?'STAR':'STRANS';F.pg=0;draw()}}return}
    const o=(F._opts||[])[i];if(!o)return;
    if(F.arr.mode==='APPR'){m().app=o.v;if(!m().star)m().arrMode='full'}
    else if(F.arr.mode==='STAR'){Object.assign(m(),{star:o.v,starE:0,arrMode:o.v?'star':(m().app?'full':'star')});if(o.v){F.arr.mode='STRANS';F.pg=0}}
    else m().starE=o.v;
    draw()}};
PAGES.DIR={draw(){title('DIRECT TO');const L=legs();const p=F.pos;const per=5;const list=[];for(let i=Math.max(1,F.act);i<L.length;i++)if(L[i].pos)list.push(i);
    const pages=Math.max(1,Math.ceil(list.length/per));F.pg=Math.min(F.pg,pages-1);if(pages>1)putR(0,(F.pg+1)+'/'+pages);
    const sl=[];for(let k=0;k<per;k++){const i=list[F.pg*per+k];if(i==null)break;const l=L[i];sl[k+1]=i;
      if(p)put(lab(k+1),1,String(Math.round(magOf(crs(p,l.pos),mv(plan())))).padStart(3,'0')+'° '+gc(p,l.pos).toFixed(1)+'NM','c');
      const sel=F.dtoMod&&F.dtoMod.i===i;put(row(k+1),0,'<'+l.id,sel?'a':(i===F.act?'m':'w'))}
    F._dir=sl;put(row(6),0,F.dtoMod?'<CNCL DIR':'<FLT PLAN',F.dtoMod?'a':'w');if(!p)putR(row(6),'NO PPOS','a')},
  lsk(s,i){if(i===6){if(F.dtoMod){F.dtoMod=null;draw()}else go('FPL');return}
    const L=legs();let idx=(F._dir||[])[i];const sp=F.sp.trim().toUpperCase();
    if(sp){idx=L.findIndex((l,k)=>k>0&&l.id===sp);if(idx<1)return msg('NOT IN FLT PLAN');F.sp=''}
    if(idx==null)return;if(!F.pos)return msg('NO PPOS');F.dtoMod={i:idx,from:F.pos.slice()};draw()}};
PAGES.PROG={draw(){title('PROGRESS');const L=legs();const p=F.pos;const gs=simGs();const tf=+S.perf.ff||0;const fob=+S.perf.fob||0;
    put(lab(1),1,'TO','c');putR(lab(1),'DTG  ETE  FUEL','c');put(lab(2),1,'NEXT','c');put(lab(3),1,'DEST','c');
    const l=L[F.act];const rem=remain(L,p);
    const line=(r,id,d,k)=>{put(r,0,pad(id||'----',7),k||'w');if(d!=null){const m=d/gs*60;putR(r,(d<100?d.toFixed(1):Math.round(d))+' '+hm(m)+(tf?' '+Math.round(fob?fob-(burnSoFar()+tf*m/60):tf*m/60):''),'w')}};
    line(row(1),l&&l.id,rem.to,'m');line(row(2),L[F.act+1]&&L[F.act+1].id,rem.next);line(row(3),plan().route.dst,rem.tot);
    put(lab(4),1,'GS','c');put(row(4),0,Math.round(gs)+'KT','w');putR(lab(4),'XTK ','c');putR(row(4),rem.xtk!=null?Math.abs(rem.xtk).toFixed(1)+(rem.xtk>0?'R':'L'):'---','w');
    put(lab(5),1,'POS ('+F.src+')','c');put(row(5),0,p?llTxt(p):'NO PPOS',p?'w':'a');
    put(row(6),0,'<INDEX');putR(row(6),'POS/SIM>');if(fob)putR(lab(3),'FUEL=REM ','c')},
  lsk(s,i){if(i===6)go(s==='L'?'IDX':'NAV')}};
PAGES.PERF={draw(){title('PERF INIT');const Fm=fmsSet();
    put(lab(1),1,'CRZ TAS KT','c');put(row(1),0,String(S.fpl.tas||'---'),'w');putR(lab(1),'CRZ ALT ','c');putR(row(1),S.fpl.lvl||'-----','w');
    put(lab(2),1,'FUEL FLOW KG/H','c');put(row(2),0,S.perf.ff||'---','w');putR(lab(2),'FOB KG ','c');putR(row(2),S.perf.fob||'---','w');
    put(lab(3),1,'CLB ROC FPM','c');put(row(3),0,String(S.perf.roc||'---'),'w');putR(lab(3),'DES ROD FPM ','c');putR(row(3),String(S.perf.rod||'---'),'w');
    put(lab(4),1,'APP SPD KCAS','c');put(row(4),0,String(Fm.app||'---'),'w');putR(lab(4),'CAT ','c');putR(row(4),S.prof.cat||'-','w');
    put(row(6),0,'<FLT PLAN');putR(row(6),'INDEX>')},
  lsk(s,i){if(i===6)return go(s==='L'?'FPL':'IDX');const v=F.sp.trim().toUpperCase();if(!v)return;
    const num=(lo,hi)=>{const n=+v;if(!(n>=lo&&n<=hi))throw 0;return String(Math.round(n))};
    try{const k=s+i;
      if(k==='L1')S.fpl.tas=+num(40,500);else if(k==='R1'){if(!/^(A\d{3}|F\d{3}|FL\d{3}|\d{3,5})$/.test(v))throw 0;S.fpl.lvl=/^\d{4,5}$/.test(v)?'A'+String(Math.round(+v/100)).padStart(3,'0'):/^\d{3}$/.test(v)?'F'+v:v.replace('FL','F')}
      else if(k==='L2')S.perf.ff=num(10,5000);else if(k==='R2')S.perf.fob=num(0,20000);else if(k==='L3')S.perf.roc=+num(100,6000);else if(k==='R3')S.perf.rod=num(100,6000);
      else if(k==='L4'){const Fm=fmsSet();Fm.app=num(40,250)}else throw 0;
      F.sp='';save();try{renderAll()}catch(e){}draw()}catch(e){msg('INVALID ENTRY')}}};
PAGES.MSG={draw(){title('MESSAGES');F.msgs.slice(0,5).forEach((m,k)=>{put(row(k+1),0,pad(m.t,16),'a');putR(lab(k+1),new Date(m.at).toISOString().slice(11,16)+'Z ','c')});if(!F.msgs.length)put(row(1),0,'NO MESSAGES','w');
    put(row(6),0,'<INDEX');putR(row(6),'CLEAR>')},
  lsk(s,i){if(i===6){if(s==='L')go('IDX');else{F.msgs=[];draw()}}}};
PAGES.HELP={draw(){title('HELP');const t=['WPT: TYPE+LSK=INSERT','AWY: Y10.ADDUM+LSK','DEL KEY+LSK=DELETE','LSK W/O ENTRY=COPY','EXEC=ACTIVATE MOD','CLR=CLEAR SCRATCHPAD'];
    t.forEach((x,k)=>put(row(k+1)-(k===5?0:0),0,x,'w'));put(row(6),0,'<INDEX')},lsk(s,i){if(i===6)go('IDX')}};

/* ---------- 位置・シミュレーション ---------- */
const llTxt=p=>{const f=(v,P,N,d)=>{const a=Math.abs(v),D=Math.floor(a),M=(a-D)*60;return (v>=0?P:N)+String(D).padStart(d,'0')+'°'+M.toFixed(1).padStart(4,'0')};return f(p[0],'N','S',2)+f(p[1],'E','W',3)};
const hm=m=>{m=Math.max(0,m);const h=Math.floor(m/60),mm=Math.round(m%60);return h+':'+String(mm).padStart(2,'0')};
function simGs(){return F.src==='GPS'&&F.gpsGs!=null?F.gpsGs:(F.sim.gs||S.fpl.tas||120)}
function remain(L,p){const o={to:null,next:null,tot:null,xtk:null};const l=L[F.act];if(!l||!l.pos)return o;
  const from=F.dto&&F.dto.i===F.act?F.dto.from:(L[F.act-1]&&L[F.act-1].pos);
  o.to=p?gc(p,l.pos):l.d;let tot=o.to||0;for(let i=F.act+1;i<L.length;i++){if(L[i].seg==='MISS')break;if(i===F.act+1)o.next=(o.to||0)+(L[i].d||0);tot+=L[i].d||0}o.tot=tot;
  if(p&&from){const d13=gc(from,p),b13=crs(from,p),b12=crs(from,l.pos);o.xtk=d13*Math.sin((b13-b12)*Math.PI/180)}return o}
let burned=0;const burnSoFar=()=>burned;
function simStart(){if(F.src!=='SIM')return;const L=legs();if(!F.pos){simReset()}F.sim.run=true;F.sim.timer=setInterval(simTick,500)}
function simStop(){F.sim.run=false;clearInterval(F.sim.timer);F.sim.timer=null}
function simReset(){simStop();const L=legs();F.pos=L[0]&&L[0].pos?L[0].pos.slice():null;F.act=Math.min(1,L.length-1);F.dto=null;burned=0;draw()}
function simTick(){const L=legs();const l=L[F.act];if(!F.pos||!l||!l.pos){simStop();draw();return}
  let step=simGs()/3600*0.5*F.sim.x;burned+=(+S.perf.ff||0)/3600*0.5*F.sim.x;
  while(step>0&&L[F.act]&&L[F.act].pos){const t=L[F.act].pos;const d=gc(F.pos,t);if(d<=step){F.pos=t.slice();step-=d;if(F.dto&&F.dto.i===F.act)F.dto=null;if(F.act<L.length-1&&L[F.act+1].seg!=='MISS')F.act++;else{simStop();msg('END OF FLT PLAN');break}}else{F.pos=dest(F.pos,crs(F.pos,t),step);step=0}}
  draw()}
function srcApply(){if(F.src==='GPS'){simStop();if(!F.gpsW&&navigator.geolocation){F.gpsW=navigator.geolocation.watchPosition(g=>{F.pos=[g.coords.latitude,g.coords.longitude];F.gpsGs=g.coords.speed!=null?g.coords.speed*1.94384:null;gpsSeq();draw()},()=>msg('NO GPS'),{enableHighAccuracy:true,maximumAge:2000})}}
  else if(F.gpsW!=null){navigator.geolocation.clearWatch(F.gpsW);F.gpsW=null}}
function gpsSeq(){const L=legs();const l=L[F.act];if(!l||!l.pos||!F.pos)return;const n=L[F.act+1];if(gc(F.pos,l.pos)<0.5||(n&&n.pos&&gc(F.pos,n.pos)<gc(l.pos,n.pos)&&gc(F.pos,l.pos)<3)){if(F.dto&&F.dto.i===F.act)F.dto=null;if(n)F.act++}}

/* ---------- キー入力 ---------- */
function go(p){F.page=p;F.pg=0;draw()}
function key(k){logKey(k);if(F.flash&&(k==='CLR'||k==='CLRL')){F.flash=null;return draw()}F.flash=null;
  if(k.startsWith('LSK')){const s=k[3],i=+k[4];const P=PAGES[F.page];if(P&&P.lsk)P.lsk(s,i);return}
  switch(k){
    case 'FPL':return go('FPL');case 'DEPARR':return go('DEPARR');case 'DIR':return go('DIR');case 'PROG':return go('PROG');case 'PERF':return go('PERF');case 'NAV':return go('NAV');case 'IDX':return go('IDX');case 'MSG':return go('MSG');
    case 'EXEC':return exec();
    case 'NEXT':F.pg++;F.pg=Math.min(F.pg,(F._pages||99)-1);return draw();
    case 'PREV':F.pg=Math.max(0,F.pg-1);return draw();
    case 'CLR':if(F.sp==='DELETE')F.sp='';else F.sp=F.sp.slice(0,-1);return draw();
    case 'CLRL':F.sp='';return draw();
    case 'DEL':F.sp=F.sp?'':'DELETE';return draw();
    case 'SP':F.sp=(F.sp+' ').slice(0,W);return draw();
    case '+/-':F.sp=F.sp.endsWith('-')?F.sp.slice(0,-1)+'+':(F.sp.endsWith('+')?F.sp.slice(0,-1)+'-':F.sp+'-');return draw();
    default:if(F.sp==='DELETE')F.sp='';F.sp=(F.sp+k).slice(0,W);draw()}}
function logKey(k){const now=Date.now();if(!F.t0)F.t0=now;F.log.push({t:now,k,p:F.page,sp:F.sp});if(F.log.length>2000)F.log.shift();logDraw()}
const KN={LSKL1:'LSK L1',LSKL2:'LSK L2',LSKL3:'LSK L3',LSKL4:'LSK L4',LSKL5:'LSK L5',LSKL6:'LSK L6',LSKR1:'LSK R1',LSKR2:'LSK R2',LSKR3:'LSK R3',LSKR4:'LSK R4',LSKR5:'LSK R5',LSKR6:'LSK R6',DEPARR:'DEP ARR',CLRL:'CLR(長押し)'};
function logDraw(){const el=document.getElementById('fmsLog');if(!el||el.hidden)return;const t0=F.t0||Date.now();
  el.querySelector('.fz-lg').innerHTML=F.log.slice(-400).map(x=>{const s=Math.round((x.t-t0)/1000);return `<div><span>${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}</span><b>${esc(KN[x.k]||x.k)}</b><i>${esc(x.p)}${x.sp?' ／ '+esc(x.sp):''}</i></div>`}).join('')||'<p>まだ操作がありません。</p>';
  el.querySelector('.fz-lg').scrollTop=1e9;el.querySelector('.fz-cnt').textContent=F.log.length+' 操作'}

/* ---------- 描画 ---------- */
function draw(){if(!F.open)return;blank();const P=PAGES[F.page]||PAGES.IDX;try{P.draw()}catch(e){console.error(e);put(2,0,'PAGE ERROR','a')}
  // スクラッチパッド
  const sp=F.flash||F.sp;put(13,0,pad(sp,W),F.flash?'a':(F.sp==='DELETE'?'a':'w'));
  const html=SCR.map((r,ri)=>{let h='',cur=null,buf='';const flush=()=>{if(buf)h+=`<span class="k${cur}">${esc(buf)}</span>`;buf=''};
    for(let i=0;i<W;i++){if(r.k[i]!==cur){flush();cur=r.k[i]}buf+=r.c[i]}flush();return `<div class="ln${r.s?' sm':''}${ri===13?' spd':''}">${h}</div>`}).join('');
  $('fmsScr').innerHTML=html;lskAlign();
  $('fmsExec').classList.toggle('on',!!(F.mod||F.dtoMod));
  $('fmsMsgK').classList.toggle('on',!!F.flash);
  mapDraw();}

// LSK を表示のデータ行（2・4・…・12 行目）の高さにそろえる
function lskAlign(){const sc=$('fmsScr');if(!sc)return;const ln=sc.children;document.querySelectorAll('#fms .fz-lsks').forEach(col=>{const cb=col.getBoundingClientRect();
  col.querySelectorAll('.lsk').forEach((b,i)=>{const el=ln[(i+1)*2];if(!el)return;const r=el.getBoundingClientRect();const h=Math.max(30,Math.min(46,r.height*1.9));b.style.top=(r.top+r.height/2-cb.top-h/2)+'px';b.style.height=h+'px'})})}
/* ---------- MFD 風の地図 ---------- */
function mapDraw(){const sv=$('fmsMap');if(!sv)return;const box=sv.getBoundingClientRect();const w=box.width||400,h=box.height||400;sv.setAttribute('viewBox',`0 0 ${w} ${h}`);
  if(F.hideMap){sv.innerHTML=`<text x="${w/2}" y="${h/2}" text-anchor="middle" class="mt">地図を隠しています（審査・訓練）</text>`;return}
  const La=legs();const Lm=F.mod?legsOf(F.mod):null;const La2=F.mod?legsOf(activePlan()):La;
  let c=F.pos||(La.find(l=>l.pos)||{}).pos||(ap(S.route.dep)||{}).p;
  if(F.view==='plan'){const pts=(Lm||La).filter(l=>l.pos&&l.seg!=='MISS').map(l=>l.pos);if(pts.length>1){const la=pts.map(q=>q[0]),lo=pts.map(q=>q[1]);c=[(Math.min(...la)+Math.max(...la))/2,(Math.min(...lo)+Math.max(...lo))/2];
    const ext=Math.max(...pts.map(q=>gc(c,q)));F.rng=[5,10,20,40,80,160,320].find(r=>r*0.95>=ext)||320}}if(!c){sv.innerHTML=`<text x="${w/2}" y="${h/2}" text-anchor="middle" class="mt">FLT PLAN なし</text>`;return}
  const cx=w/2,cy=F.pos&&F.view!=='plan'?h*0.62:h/2;const sc=(Math.min(w,h)*0.42)/F.rng;const k=Math.cos(c[0]*Math.PI/180);
  const P=p=>[cx+(p[1]-c[1])*60*k*sc,cy-(p[0]-c[0])*60*sc];
  let s='';
  // 距離の輪
  [1,0.5].forEach(f=>{s+=`<circle cx="${cx}" cy="${cy}" r="${F.rng*f*sc}" class="rr"/>`;s+=`<text x="${cx+F.rng*f*sc*0.71+3}" y="${cy-F.rng*f*sc*0.71-3}" class="rl">${F.rng*f}</text>`});
  const path=(L,cls)=>{let d='';L.forEach((l,i)=>{if(!l.pos||l.seg==='MISS'&&cls!=='miss')return;const q=P(l.pos);d+=(d?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)});return d?`<path d="${d}" class="${cls}"/>`:''};
  const act=F.mod?null:F.act;
  // 実行中の計画
  const A=La2;let d='',dm='';A.forEach((l,i)=>{if(!l.pos)return;const q=P(l.pos);if(l.seg==='MISS'){dm+=(dm?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1);return}d+=(d?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)});
  const missStart=A.findIndex(l=>l.seg==='MISS');if(missStart>0&&A[missStart-1].pos&&dm){const q=P(A[missStart-1].pos);dm='M'+q[0].toFixed(1)+','+q[1].toFixed(1)+dm.replace(/^M/,'L')}
  s+=`<path d="${d}" class="fp"/>`+(dm?`<path d="${dm}" class="ms"/>`:'');
  if(Lm)s+=path(Lm,'md');
  // 実行中の区間（マゼンタ）
  if(act!=null&&A[act]&&A[act].pos){const from=F.dto&&F.dto.i===act?F.dto.from:(A[act-1]&&A[act-1].pos);if(from){const a=P(from),b=P(A[act].pos);s+=`<path d="M${a[0]},${a[1]}L${b[0]},${b[1]}" class="ac"/>`}}
  if(F.dtoMod&&A[F.dtoMod.i]&&A[F.dtoMod.i].pos){const a=P(F.dtoMod.from),b=P(A[F.dtoMod.i].pos);s+=`<path d="M${a[0]},${a[1]}L${b[0]},${b[1]}" class="md"/>`}
  // fix
  (Lm||A).forEach((l,i)=>{if(!l.pos)return;const q=P(l.pos);if(q[0]<-40||q[0]>w+40||q[1]<-40||q[1]>h+40)return;const on=!Lm&&i===act;
    if(/^RW/.test(l.id)||l.ap){s+=`<circle cx="${q[0]}" cy="${q[1]}" r="5" class="apt${on?' on':''}"/>`}
    else s+=`<path d="M${q[0]},${q[1]-6}L${q[0]+5.5},${q[1]+4}L${q[0]-5.5},${q[1]+4}Z" class="fx${on?' on':''}${l.seg==='MISS'?' mi':''}"/>`;
    s+=`<text x="${q[0]+8}" y="${q[1]+4}" class="fl${on?' on':''}${l.seg==='MISS'?' mi':''}">${esc(l.id)}${l.alt?`<tspan class="fa" x="${q[0]+8}" dy="12">${esc(l.alt)}</tspan>`:''}</text>`});
  // 自機
  if(F.pos){const q=P(F.pos);let tr=0;const l=A[F.act];if(l&&l.pos)tr=crs(F.pos,l.pos);s+=`<g transform="translate(${q[0]},${q[1]}) rotate(${tr})"><path d="M0,-11L7,8L0,4L-7,8Z" class="own"/></g>`}
  s+=`<text x="10" y="18" class="mt">${F.mod?'MOD（EXEC 前）':'ACTIVE'}・北が上・${F.rng}NM${F.view==='plan'?'・計画全体':''}</text>`;
  sv.innerHTML=s}

/* ---------- 画面の組み立て ---------- */
function build(){if(document.getElementById('fms'))return;
  const K=(k,t,c)=>`<button type="button" class="k ${c||''}" data-k="${k}">${t}</button>`;
  const lsk=s=>[1,2,3,4,5,6].map(i=>`<button type="button" class="lsk" data-k="LSK${s}${i}" aria-label="LSK ${s}${i}"></button>`).join('');
  const alpha='ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('').map(c=>K(c,c,'al')).join('')+K('SP','SP','al')+K('DEL','DEL','al fn2')+K('/','/','al')+K('CLR','CLR','al fn2');
  const num=['1','2','3','4','5','6','7','8','9','.','0','+/-'].map(c=>K(c,c,'nu')).join('');
  const el=document.createElement('div');el.id='fms';el.hidden=true;el.setAttribute('role','dialog');el.setAttribute('aria-label','FMS エミュレーター');
  el.innerHTML=`<div class="fz-bar"><b>FMS エミュレーター</b><small>Primus Epic 風・練習とブリーフィング用の参考</small><span class="sp"></span>
    <button type="button" id="fmsLogB">操作ログ</button><button type="button" id="fmsHide">地図を隠す</button><button type="button" id="fmsFly">飛行モードで見る</button><button type="button" id="fmsClose">閉じる</button></div>
  <div class="fz-body"><div class="fz-mcdu"><div class="fz-bez"><div class="fz-lsks l">${lsk('L')}</div><div class="fz-scr" id="fmsScr" aria-live="polite"></div><div class="fz-lsks r">${lsk('R')}</div></div>
    <div class="fz-fk">${K('NAV','NAV')}${K('FPL','FPL')}${K('PERF','PERF')}${K('PROG','PROG')}${K('DEPARR','DEP<br>ARR')}${K('DIR','DIR')}${K('IDX','IDX')}<button type="button" class="k" id="fmsMsgK" data-k="MSG">MSG</button>${K('PREV','PREV')}${K('NEXT','NEXT')}<button type="button" class="k ex" id="fmsExec" data-k="EXEC">EXEC</button></div>
    <div class="fz-kp"><div class="fz-alg">${alpha}</div><div class="fz-nug">${num}</div></div></div>
    <div class="fz-mfd"><svg id="fmsMap" aria-label="FMS の経路の地図"></svg><div class="fz-rng"><button type="button" data-r="-" aria-label="縮小">−</button><button type="button" data-r="+" aria-label="拡大">＋</button><button type="button" data-r="v" id="fmsView" aria-label="計画全体／自機中心">全体</button></div></div>
    <div class="fz-log" id="fmsLog" hidden><div class="fz-lh"><b>操作ログ</b><span class="fz-cnt"></span><button type="button" id="fmsLogCp">コピー</button><button type="button" id="fmsLogClr">消す</button><button type="button" id="fmsLogX">閉じる</button></div><div class="fz-lg"></div></div></div>`;
  document.body.appendChild(el);
  // キー（長押しの CLR は全消去）
  let lp=null;
  el.addEventListener('pointerdown',e=>{const b=e.target.closest('[data-k]');if(!b)return;b.classList.add('dn');if(b.dataset.k==='CLR'){lp=setTimeout(()=>{lp='done';key('CLRL')},600)}});
  el.addEventListener('pointerup',e=>{const b=e.target.closest('[data-k]');document.querySelectorAll('#fms .dn').forEach(x=>x.classList.remove('dn'));if(!b)return;if(b.dataset.k==='CLR'){if(lp==='done'){lp=null;return}clearTimeout(lp);lp=null}key(b.dataset.k)});
  el.addEventListener('pointercancel',()=>{clearTimeout(lp);lp=null});
  el.addEventListener('contextmenu',e=>{if(e.target.closest('.mcdu'))e.preventDefault()});
  el.querySelector('.fz-rng').onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.r==='v'){F.view=F.view==='plan'?'own':'plan';b.textContent=F.view==='plan'?'自機':'全体';mapDraw();return}F.view='own';$('fmsView').textContent='全体';const R=[2.5,5,10,20,40,80,160];let i=R.indexOf(F.rng);if(i<0)i=3;i=Math.max(0,Math.min(R.length-1,i+(b.dataset.r==='+'?-1:1)));F.rng=R[i];saveF();mapDraw()};
  $('fmsClose').onclick=close;
  $('fmsHide').onclick=()=>{F.hideMap=!F.hideMap;saveF();$('fmsHide').classList.toggle('on',F.hideMap);mapDraw()};
  $('fmsFly').onclick=()=>{if(F.mod){toast('MOD のままです。EXEC を押すと計画に反映されます','bad');return}close();if(window.fmOpen)window.fmOpen()};
  $('fmsLogB').onclick=()=>{const L=$('fmsLog');L.hidden=!L.hidden;logDraw()};
  $('fmsLogX').onclick=()=>{$('fmsLog').hidden=true};
  $('fmsLogClr').onclick=()=>{F.log=[];F.t0=null;logDraw()};
  $('fmsLogCp').onclick=()=>{const t0=F.t0||0;const t=F.log.map(x=>{const s=Math.round((x.t-t0)/1000);return `${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}\t${KN[x.k]||x.k}\t${x.p}\t${x.sp||''}`}).join('\n');
    try{navigator.clipboard.writeText(t).then(()=>toast('操作ログをコピーしました'))}catch(e){}};
  // 物理キーボード
  document.addEventListener('keydown',e=>{if(!F.open||e.metaKey||e.ctrlKey)return;const k=e.key;
    if(/^[a-zA-Z0-9]$/.test(k)){key(k.toUpperCase());e.preventDefault()}else if(k==='.'||k==='/'){key(k);e.preventDefault()}else if(k===' '){key('SP');e.preventDefault()}
    else if(k==='Backspace'){key('CLR');e.preventDefault()}else if(k==='Delete'){key('DEL');e.preventDefault()}else if(k==='Enter'){key('EXEC');e.preventDefault()}else if(k==='Escape'){close()}});
  addEventListener('resize',()=>{if(F.open){lskAlign();mapDraw()}});}
function pgReady(){if(window.PGEO)return;if(window.fmPgLoad)window.fmPgLoad();let n=0;const t=setInterval(()=>{if(window.PGEO||++n>40){clearInterval(t);if(window.PGEO)draw()}},250)}
function open(){build();pgReady();F.open=true;$('fms').hidden=false;document.documentElement.classList.add('fms-on');$('fmsHide').classList.toggle('on',F.hideMap);srcApply();
  if(!F.pos&&F.src==='SIM'){const L=legs();if(L[0]&&L[0].pos)F.pos=L[0].pos.slice();F.act=Math.min(1,Math.max(0,L.length-1))}draw()}
function close(){F.open=false;simStop();if(F.gpsW!=null){navigator.geolocation.clearWatch(F.gpsW);F.gpsW=null}const e=$('fms');if(e)e.hidden=true;document.documentElement.classList.remove('fms-on')}
window.fmsOpen=open;
// ヘッダーに「FMS」ボタン
function addBtn(){const fb=document.getElementById('fmBtn');if(!fb||document.getElementById('fmsBtn'))return;const b=document.createElement('button');b.className='sub';b.id='fmsBtn';b.type='button';b.innerHTML='<svg class="hic" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h8M8 15h3M14 15h2"/></svg><span class="bl">FMS</span>';b.title='FMS エミュレーター（練習・ブリーフィング用）';b.onclick=open;fb.parentNode.insertBefore(b,fb.nextSibling)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',addBtn);else addBtn();setTimeout(addBtn,800);
})();
