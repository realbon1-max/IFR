/* ============================================================
   FMS エミュレーター（Honeywell FMS・AW139 のパイロットガイド NOV 2012 の画面と手順に合わせた MCDU）
   ・実機と同じく、FPL の変更はその場で ACTIVE FLT PLAN に入る（EXEC キーはない）
   ・DEPARTURE／ARRIVAL の選択は ACTIVATE を押すまで保留（地図に水色の破線で出す）
   ・「計画：アプリと連動」を切ると、アプリの計画を変えずに練習用の計画だけで動かせる
   ・練習・ブリーフィング用の参考。実機の FMS の動作を保証するものではない
   ============================================================ */
(function(){
'use strict';
const W=24;
const F={open:false,page:'FPL',pg:0,sp:'',msgs:[],mod:null,log:[],t0:null,dirMode:false,back:null,
  pos:null,src:'SIM',sim:{run:false,x:1,gs:null,timer:null},act:1,dto:null,gpsW:null,
  rng:20,hideMap:false,link:true,own:null,op:{},vc:{},holds:{},pat:{},hs:null,os:null,holdExit:false,perfOk:false,etd:'',missAct:false,hp:null,ofs:'',arrSurf:''};
window.FMS=F;
const LS='ifr-fms';
try{const v=JSON.parse(localStorage.getItem(LS)||'{}');['rng','hideMap','src','link','own','op','vc','holds','pat','perfOk','etd','lastPos','pw','fpls','wt','radio','rnpP','pd','fs','pins','pinsKey','minSel','mdaPub','raim','cfg','trueHdg','plx','arcInt','altR','motF','motL','motTo','mapOpt','brt','tbox'].forEach(k=>{if(v[k]!==undefined)F[k]=v[k]})}catch(e){}
const saveF=()=>{try{localStorage.setItem(LS,JSON.stringify({rng:F.rng,hideMap:F.hideMap,src:F.src,link:F.link,own:F.own,op:F.op,vc:F.vc,holds:F.holds,pat:F.pat,lastPos:F.lastPos,pw:F.pw,fpls:F.fpls,wt:F.wt,radio:F.radio,pins:F.pins,pinsKey:F.pinsKey,rnpP:F.rnpP,pd:F.pd,fs:F.fs,perfOk:F.perfOk,etd:F.etd,minSel:F.minSel,mdaPub:F.mdaPub,raim:F.raim,cfg:F.cfg,trueHdg:F.trueHdg,plx:F.plx,arcInt:F.arcInt,altR:F.altR,motF:F.motF,motL:F.motL,motTo:F.motTo,mapOpt:F.mapOpt,brt:F.brt,tbox:F.tbox}))}catch(e){}};

/* ---------- 計画の扱い ---------- */
const clone=o=>JSON.parse(JSON.stringify(o));
const EMPTYP={drw:'',sid:'',sidE:0,sidT:-1,star:'',starE:0,app:'',arrMode:'star',vecNm:10};
// 実機の ORIGIN は空港だけ（KDAL）。滑走路（RW13L KDAL）は DEPARTURE で滑走路を選んで ACTIVATE したときだけ入る（パイロットガイド 4-9・4-28）。
// アプリが風から自動で選んだだけの離陸滑走路（drwManual なし・SID なし）は FMS には入れない
function appPlan(){const P=procSel();const q=clone(P);if(!q.drwManual&&!q.sid)q.drw='';return {route:{dep:S.route.dep||'',dst:S.route.dst||'',rte:S.route.rte||'',alt:S.route.alt||''},proc:q}}
function activePlan(){if(!F.link){if(!F.own)F.own=appPlan();const o=clone(F.own);if(o.proc&&!o.proc.drwManual&&!o.proc.sid)o.proc.drw='';return o}return appPlan()}
function plan(){return F.mod||activePlan()}
function pend(){if(!F.mod)F.mod=activePlan();return F.mod}
function withPlan(pl,fn){const k={dep:S.route.dep,dst:S.route.dst,rte:S.route.rte,alt:S.route.alt,depMode:S.route.depMode,arrRule:S.route.arrRule};const P=procSel();const kp=clone(P);
  try{S.route.dep=pl.route.dep;S.route.dst=pl.route.dst;S.route.rte=pl.route.rte;S.route.alt=pl.route.alt||'';S.route.depMode='ifr';S.route.arrRule='ifr';
    for(const x in P)delete P[x];Object.assign(P,clone(pl.proc));return fn()}
  catch(e){console.error(e);return null}
  finally{Object.assign(S.route,k);for(const x in P)delete P[x];Object.assign(P,kp)}}
// 計画を確定する（連動中はアプリの計画に書き込む）
function commit(pl){
  if(!F.link){F.own=clone(pl);saveF()}
  else{S.route.dep=pl.route.dep;S.route.dst=pl.route.dst;S.route.rte=pl.route.rte;S.route.alt=pl.route.alt||'';S.route.depMode='ifr';S.route.arrRule='ifr';
    const P=procSel();for(const x in P)delete P[x];Object.assign(P,pl.proc);
    S._aw=null;try{if(typeof MAP!=='undefined'&&MAP)MAP.key=''}catch(e){}
    save();try{renderAll()}catch(e){console.error(e)}}
  F.mod=null;const L=legs();F.act=Math.max(1,Math.min(F.act,L.length-1));if(!flying()&&F.src==='SIM'&&L[0]&&L[0].pos)F.pos=L[0].pos.slice()}
function edit(fn){const pl=activePlan();if(fn(pl)===false)return false;commit(pl);F.sp='';draw();return true}
// 性能の値（連動を切っているときは練習用の値だけを変える）
const PV={get(k){if(!F.link&&F.op[k]!==undefined)return F.op[k];const Fm=fmsSet();
    return {tas:S.fpl.tas,lvl:S.fpl.lvl,ff:S.perf.ff,fob:S.perf.fob}.hasOwnProperty(k)?{tas:S.fpl.tas,lvl:S.fpl.lvl,ff:S.perf.ff,fob:S.perf.fob}[k]:Fm[k]},
  set(k,v){if(!F.link){F.op[k]=v;saveF();return}const Fm=fmsSet();
    if(k==='tas')S.fpl.tas=v;else if(k==='lvl')S.fpl.lvl=v;else if(k==='ff')S.perf.ff=v;else if(k==='fob')S.perf.fob=v;else Fm[k]=v;save();try{renderAll()}catch(e){}}};
const U=()=>(fmsSet().u||'KG');
const toU=kg=>kg===''||kg==null||isNaN(+kg)?null:Math.round(U()==='KG'?+kg:+kg/0.4536);
const fromU=v=>U()==='KG'?+v:+v*0.4536;

/* ---------- 経路（区間）の組み立て ---------- */
const mv=pl=>{const A=ap(pl.route.dst)||ap(pl.route.dep);return A&&A.mv!=null?A.mv:-8};
const magOf=(t,v)=>((t-v)%360+360)%360;
const fmtAlt=c=>{if(!c)return '';const [t,a,b]=c;const f=x=>x==null?'':(x>=18000?'FL'+Math.round(x/100):String(x));
  if(t==='+')return f(a)+'A';if(t==='-')return f(a)+'B';if(t==='B'||(a!=null&&b!=null&&t!=='@'))return f(a)+'A'+f(b)+'B';return f(a)};
function enrList(rte){const r=parseRoute(rte||'');const E=[];if(!r.pts.length)return E;E.push({fix:r.pts[0],via:'DCT'});
  r.legs.forEach(l=>E.push({fix:l.b,via:l.via}));return E}
function rteOf(E){if(!E.length)return '';const out=[E[0].fix];let k=1;
  while(k<E.length){const v=E[k].via;if(v&&v!=='DCT'&&NAV.R[v]){let j=k;while(j+1<E.length&&E[j+1].via===v)j++;out.push(v,E[j].fix);k=j+1}else{out.push(E[k].fix);k++}}
  return out.join(' ')}
const LC={};// 進入の fix の並びは、アプリの経路図と同じ線（C.arr.appTrack：選んだ IAF から滑走路端まで）に乗っているものだけを、線に沿った順に使う。
//  手順の線データ（PGEO の F）に IF・FAF が抜けているときは、アプリの経路（appProf.named）から足す。別の IAF の枝は入れない。
function appOnTrack(FF,a,out){const tr=a&&a.appTrack;if(!tr||tr.length<2)return appBranch(FF,out);
  const lab=f=>String(f[3]||'');const mi=FF.findIndex(f=>/^RW\d/.test(f[0])||f[0]==='MAPt'||/^MAPt\b/.test(lab(f)));const head=mi>=0?FF.slice(0,mi):FF.slice(),tail=mi>=0?FF.slice(mi):[];
  const cand=head.slice();((a.appProf&&a.appProf.named)||[]).forEach(q=>{if(cand.some(f=>f[0]===q.f))return;const p=fixPos(q.f);if(p)cand.push([q.f,p[0],p[1],(q.r||'')+' ',0])});
  const k=Math.cos(tr[0][0]*Math.PI/180);const xy=p=>[p[1]*60*k,p[0]*60];const T=tr.map(xy);let acc=0;const S=[0];for(let i=1;i<T.length;i++){acc+=Math.hypot(T[i][0]-T[i-1][0],T[i][1]-T[i-1][1]);S.push(acc)}
  const proj=p=>{const P=xy(p);let best={d:1e9,s:0};for(let i=1;i<T.length;i++){const A=T[i-1],B=T[i];const vx=B[0]-A[0],vy=B[1]-A[1],L2=vx*vx+vy*vy||1e-9;let t=((P[0]-A[0])*vx+(P[1]-A[1])*vy)/L2;t=Math.max(0,Math.min(1,t));const x=A[0]+vx*t,y=A[1]+vy*t;const d=Math.hypot(P[0]-x,P[1]-y);if(d<best.d)best={d,s:S[i-1]+Math.sqrt(L2)*t}}return best};
  const on=cand.map(f=>({f,q:proj([f[1],f[2]])})).filter(o=>o.q.d<0.5).sort((x,y)=>x.q.s-y.q.s).map(o=>o.f);
  if(!on.length)return appBranch(FF,out);return [...on,...tail]}
// 進入方式に IAF が複数あるとき、前の fix（STAR の終わりなど）につながる枝だけを使う
function appBranch(FF,out){const lab=f=>String(f[3]||'');const iIF=FF.findIndex(f=>/^IF\b/.test(lab(f)));const iFA=FF.findIndex(f=>/^FAF\b/.test(lab(f)));const c0=iIF>=0?iIF:iFA;if(c0<=0)return FF;
  const head=FF.slice(0,c0);const starts=head.map((f,i)=>/^IAF\b/.test(lab(f))?i:-1).filter(i=>i>=0);if(starts.length<2&&!(starts.length===1&&starts[0]>0))return FF;
  const br=[];const st=starts[0]===0?starts:[0,...starts];st.forEach((b,k)=>br.push(head.slice(b,st[k+1]!=null?st[k+1]:head.length)));
  const prev=[...out].reverse().find(o=>o.pos);const ids=out.map(o=>o.id);
  let pick=br.find(b=>b.some(f=>prev&&f[0]===prev.id));if(!pick)pick=br.find(b=>b.some(f=>ids.includes(f[0])));
  if(!pick&&prev&&prev.pos){let bd=1e9;br.forEach(b=>{const d=gc(prev.pos,[b[0][1],b[0][2]]);if(d<bd){bd=d;pick=b}})}
  if(!pick)return FF;if(prev){const j=pick.findIndex(f=>f[0]===prev.id);if(j>0)pick=pick.slice(j)}return [...pick,...FF.slice(c0)]}
function legsOf(pl){const key=JSON.stringify([pl.route,pl.proc,PV.get('tas'),!!window.PGEO,F.pat,F.pins,F.pinsKey,F.altAct,F.arcInt,F.altR]);if(LC[key])return LC[key];const r=legsOf0(pl);const ks=Object.keys(LC);if(ks.length>4)delete LC[ks[0]];LC[key]=r;return r}
function legsOf0(pl){return withPlan(pl,()=>{const C=routeCalc();const out=[];const v=mv(pl);const P=procSel();const dep=ap(pl.route.dep),dst=ap(pl.route.dst);
  const add=(id,seg,via,extra)=>{const p=/^RW\d/.test(id)?null:fixPos(id);const last=out[out.length-1];if(last&&last.id===id)return last;const o=Object.assign({id,seg,via:via||'',pos:p,alt:''},extra||{});out.push(o);return o};
  if(dep){const rw=P.drw?rwyOf(pl.route.dep,P.drw):null;add(P.drw?'RW'+P.drw:pl.route.dep,'ORIG','',{pos:rw&&rw.t?rw.t:dep.p,ap:pl.route.dep})}
  if(C&&C.sid&&dep){const s=(dep.sid||[]).find(x=>x[0]===P.sid);const cd=s&&s[4]||{};
    // SID の滑走路ごとの入口：上昇高度まで滑走路方位で上昇する区間「(500)」と、各 fix への旋回方向
    let ent=null,trE=null;if(P.sid){const E=entriesFor(dep.sid||[],P.sid);ent=E.rw.find(e=>(e[0]||[]).includes(P.drw))||E.rw[P.sidE]||null;trE=E.tr[P.sidT]||null}
    const turns={};[ent,trE].forEach(e=>{if(e&&e[1])e[1].forEach((f,k)=>{const t=e[8]&&e[8][k];if(t&&turns[f]==null)turns[f]=t})});
    if(ent&&+ent[2]>0&&P.drw){const rw=rwyOf(pl.route.dep,P.drw);if(rw&&rw.t){const vv=dep.mv!=null?dep.mv:-8;const b=ent[3]!=null?(+ent[3]+vv+360)%360:rw.b;const climb=Math.max(0,+ent[2]-(dep.e||0))/(+S.perf.roc||1000)*(+PV.get('tas')||120)/60;
      add('('+ent[2]+')','SID',P.sid,{pos:dest(rw.t,b,(rw.l||2500)/1852+Math.max(0.3,climb)),cond:true,fo:true,alt:ent[2]+'A'})}}
    [...C.sid.ent,...C.sid.trn].forEach(f=>{const o=add(f,'SID',P.sid||'DCT');if(cd[f])o.alt=fmtAlt(cd[f]);if(turns[f])o.turn=turns[f]})}
  const E=enrList(pl.route.rte);
  E.forEach((e,k)=>{if(out.some(o=>o.id===e.fix&&o.seg==='SID')){const o=out.find(o=>o.id===e.fix);o.ei=k;return}const o=add(e.fix,'ENR',e.via);o.ei=k});
  out.slot=out.length;
  if(C&&C.arr&&dst){const a=C.arr;const s=(dst.star||[]).find(x=>x[0]===P.star);const cd=s&&s[4]||{};
    if(P.star&&P.arrMode==='star')a.fixes.forEach(f=>{const o=add(f,'STAR',P.star);if(cd[f])o.alt=fmtAlt(cd[f])});
    const x=(dst.iac||[]).find(q=>q.n===P.app);
    if(x){const G=window.PGEO&&PGEO[pl.route.dst]&&PGEO[pl.route.dst]['APP|'+x.n];
      if(G&&G.F&&G.F.length){let miss=false;let FF=appFill(G.F,x,pl.route.dst);if(P.arrMode==='vec'){const k=FF.findIndex(f=>/^IF\b/.test(String(f[3]||'')));const k2=FF.findIndex(f=>/^FAF\b/.test(String(f[3]||'')));const s0=k>=0?k:k2;if(s0>0)FF=FF.slice(s0)}else FF=appOnTrack(FF,a,out);FF.forEach(f=>{const lb=String(f[3]||'');const rm=lb.match(/^(IAF|IF|FAF|MAPt)\b/);
          const o=add(f[0],miss?'MISS':'APP',miss?'MISSED APPR':appShort(x.n),{pos:[f[1],f[2]]});if(rm)o.role=rm[1];{const na=altTxt(lb.replace(/^(?:(?:IAF|IF|FAF|MAPt|MAHF|MATF|SDF)\/?)+\s*/,''));if(na&&!(o.alt&&o.alt.replace(/[AB]/g,'')===na))o.alt=na}
          if(!miss&&(/^RW\d/.test(f[0])||f[0]==='MAPt'||(rm&&rm[1]==='MAPt'))){o.role=o.role||'MAPt';miss=true}});
        if(!out.some(o=>o.seg==='MISS'))(x.ma||[]).forEach(f=>{if(fixPos(f)){const o=add(f,'MISS','MISSED APPR');o.role='MA'}})}
      else{const af=a.appFix||[];af.filter(f=>f[1]!=='MA'&&!/別ルート/.test(f[1])).forEach(f=>{const o=add(f[0],'APP',appShort(x.n));o.role=f[1]});
        add(a.rw?'RW'+a.rw:pl.route.dst,'APP',appShort(x.n),{pos:a.rw&&rwyOf(pl.route.dst,a.rw)?rwyOf(pl.route.dst,a.rw).t:dst.p,ap:pl.route.dst,role:'MAPt'});
        af.filter(f=>f[1]==='MA').forEach(f=>{const o=add(f[0],'MISS','MISSED APPR');o.role='MA'})}}
    else add(pl.route.dst,'DEST','',{pos:dst.p,ap:pl.route.dst})}
  else if(dst)add(pl.route.dst,'DEST','',{pos:dst.p,ap:pl.route.dst});
  {const x=dst&&P.app&&(dst.iac||[]).find(q=>q.n===P.app);if(x&&P.arrMode!=='vec')arcInsert(out,x,pl)}
  // ALTERNATE（マニュアル 4-51）：選ぶと、目的地（復行）のあとに代替飛行場へ向かう区間を足す（代替までの経路 VIA.TO も）
  if(F.altAct&&pl.route.alt){const B=ap(pl.route.alt);if(B&&B.p&&!out.some(o=>o.seg==='ALTN')){enrList(altRte(pl)).forEach(e=>{const q=fixPos(e.fix);if(q)out.push({id:e.fix,seg:'ALTN',via:e.via,pos:q,alt:''})});out.push({id:pl.route.alt,seg:'ALTN',via:'DCT',pos:B.p,ap:pl.route.alt,alt:''})}}
  // 手順（SID・STAR・進入）の fix の前に入れた一時 waypoint（INTERCEPT の *RRxx など）
  {const pk=[pl.route.dep,pl.route.dst,P.sid,P.star,P.app].join('|');const PN=F.pinsKey===pk?(F.pins||{}):{};for(let i=out.length-1;i>=1;i--){const o=out[i];const ids=PN[o.id];if(!ids||!ids.length||!/SID|STAR|APP|MISS/.test(o.seg))continue;
      const add2=ids.map(id=>{const q=F.pw[id];const pp=q?[q.p[0],q.p[1]]:fixPos(id);return pp?{id,seg:o.seg,via:o.via,pos:pp,alt:'',tmp:'pin',pinOf:o.id}:null}).filter(Boolean);out.splice(i,0,...add2)}}
  {const pk=[pl.route.dep,pl.route.dst,P.sid,P.star,P.app].join('|');const DL=F.pinsKey===pk&&F.pins&&F.pins['#DEL'];if(DL&&DL.length){for(let i=out.length-1;i>=1;i--){const o=out[i];if(!o.tmp&&DL.includes(o.seg+'|'+o.id))out.splice(i,1)}}}
  injectPat(out,v);out.slot=(()=>{const k=out.findIndex(o=>/STAR|APP|DEST/.test(o.seg));return k<0?out.length:k})();
  for(let i=1;i<out.length;i++){const a=out[i-1].pos,b=out[i].pos;if(a&&b){if(out[i].arc){out[i].d=arcLen(out[i],a);out[i].crs=null}else{out[i].d=gc(a,b);out[i].crs=magOf(crs(a,b),v)}}}
  out.E=E;out.C=C;return out})||[]}
function legs(){const ap0=activePlan();{const P0=ap0.proc||{};const pk=[ap0.route.dep,ap0.route.dst,P0.sid,P0.star,P0.app].join('|');if(F.pinsKey&&F.pinsKey!==pk){F.pins={};F.pinsKey=null;saveF()}}const B=legsOf(ap0);return F.mot?motMerge(B):B}
// 進入の fix の並びに足りない IF・FAF を入れ、高度のない fix に高度を補う（地図の線の元データに IF・FAF・高度が抜けている進入があるため）
// 高度は、チャートから読んだ進入の fix（CVD）→ 進入のデータの高度（alts）の順に使う
function appFill(FF,x,apt){const r=x.r||{};const C=(typeof CVD!=='undefined'&&CVD[apt]&&CVD[apt][x.n])||null;const cv={};
  if(C&&C[0])C[0].forEach(f=>{if(f&&typeof f[0]==='string')cv[f[0]]={p:[f[2],f[3]],alt:f[5]}});
  const out=FF.slice();const ids=out.map(f=>f[0]);const lab=f=>String(f[3]||'');
  const mi=()=>out.findIndex(f=>/^MAPt\b/.test(lab(f))||/^RW\d/.test(f[0]));
  [['FAF',r.FAF||[]],['IF',r.IF||[]]].forEach(([role,list])=>list.forEach(id=>{
    if(ids.includes(id)||!/^[A-Z][A-Z0-9]{2,4}$/.test(id)||/^(MAPT|SDF|CAT|ARP|DME|VOR|ILS|LOC)$/.test(id))return;const p=cv[id]?cv[id].p:fixPos(id);if(!p)return;
    {const A=ap(apt);if(A&&A.p&&gc(A.p,p)>30)return}   // 読み違いの名前（同じ名前の遠くの fix）を入れない
    let k=mi();if(k<0)return;if(role==='IF'){const kf=out.findIndex(f=>/^FAF\b/.test(lab(f)));if(kf>=0&&kf<k)k=kf}
    out.splice(k,0,[id,p[0],p[1],role+' ',0]);ids.push(id)}));
  return out.map(f=>{const lb=lab(f);const fa=x.falt&&x.falt[f[0]];if(fa){const rl=(lb.match(/^(IAF\/MAHF|IF\/IAF|IAF|IF|FAF|MAPt|SDF|MAHF)\b/)||[''])[0];return [f[0],f[1],f[2],fa==='-'?(rl||''):(rl?rl+' ':'')+fa,f[4]]}if(/\d{3,5}/.test(lb))return f;const al=(cv[f[0]]&&cv[f[0]].alt)||(x.alts&&x.alts[f[0]]);
    return al?[f[0],f[1],f[2],(lb.trim()?lb.trim()+' ':'')+al,f[4]]:f})}
function altTxt(t){t=String(t||'').trim();let m=t.match(/^≥\s*(\d{3,5})/);if(m)return m[1]+'A';m=t.match(/^≤\s*(\d{3,5})/);if(m)return m[1]+'B';m=t.match(/^(\d{3,5})\b/);return m?m[1]:''}
function appShort(n){return String(n||'').replace(/ or (LOC|LDA|NDB|VOR)( [A-Z])?/,'').replace(/\s*\(.*\)/,'').replace(/\s+/g,' ').trim()}
// ヘリコプター用（試行運用、AIP SUP）の方式は名前の先頭が COPTER。FMS では H- を付け、灰色で出す（実機の航法データベースにあるかは未確認）
const isCop=n=>/^COPTER /.test(String(n||''));
function appType(n){const c=isCop(n);const t=appShort(String(n||'').replace(/^COPTER /,'')).replace(/\s*RWY\s*\d+[LRC]?$/,'').trim();return c?'H-'+t:t}
const pad=(s,n)=>{s=String(s);return s.length>n?s.slice(0,n):s};
const d3=x=>String(Math.round(x)%360||360).padStart(3,'0');
const nm=d=>d==null?'':(d<100?d.toFixed(1):String(Math.round(d)));
const etef=m=>{if(m==null||!isFinite(m))return '';m=Math.max(0,Math.round(m));return String(Math.floor(m/60)).padStart(2,'0')+'+'+String(m%60).padStart(2,'0')};

/* ---------- 入力の処理 ---------- */
function msg(t){F.msgs.unshift({t,at:Date.now()});F.msgs=F.msgs.slice(0,20);F.mq=F.mq||[];if(F.flash&&F.flash!==t){F.mq.unshift(F.flash);F.mq=F.mq.slice(0,10)}F.flash=t;draw();try{navigator.vibrate&&navigator.vibrate(30)}catch(e){}return false}
const NA=()=>msg('NOT AVAILABLE');
// 航路に fix・航空路を入れる（k の位置の前に入れる）。マニュアル 9-15・9-18 の規則
function enrInsert(pl,k,txt,prevId){const E=enrList(pl.route.rte);const t=txt.toUpperCase().replace(/\s+/g,'.');
  const fixOk=f=>withPlan(pl,()=>!!fixPos(f));
  let m=t.match(/^([A-Z0-9]{2,5})\.([A-Z]{1,2}\d{1,3}[A-Z]?)\.([A-Z0-9]{2,5})$/);
  if(m&&NAV.R[m[2]]){if(!fixOk(m[1]))return msg('NOT IN DATA BASE');const j=E.findIndex((e,q)=>q>=k&&e.fix===m[1]);if(j>=0)E.splice(k,j-k);else E.splice(k,0,{fix:m[1],via:'DCT'});k=k+(j>=0?0:1);
    const r=awyIns(E,k,m[2],m[3],m[1]);if(r!==true)return msg(r);pl.route.rte=rteOf(E);return true}
  m=t.match(/^([A-Z]{1,2}\d{1,3}[A-Z]?)\.([A-Z0-9]{2,5})$/);
  if(m&&NAV.R[m[1]]){let prev=E[k-1]?E[k-1].fix:prevId;if(!prev)return msg('INVALID ENTRY');
    if(!E[k-1]&&prevId){E.splice(0,0,{fix:prevId,via:'DCT'});k=1}
    const r=awyIns(E,k,m[1],m[2],prev);if(r!==true)return msg(r);pl.route.rte=rteOf(E);return true}
  if(/\//.test(txt)||llIn(txt)){const pi=placeIn(txt.toUpperCase());if(!pi||!pi.def)return msg('INVALID ENTRY');const id=tmpWpt(llIn(txt)?'LL':'PBD',pi.p,pi.def);return enrInsert(pl,k,id,prevId)}
  if(!/^[A-Z0-9]{2,5}$/.test(t))return msg('INVALID ENTRY');
  if(!fixOk(t))return msg('NOT IN DATA BASE');
  const j=E.findIndex((e,q)=>q>=k&&e.fix===t);
  if(j>=0)E.splice(k,j-k);               // 先にある同じ fix までの間を消す
  else{E.splice(k,0,{fix:t,via:'DCT'});fixNext(E,k+1)}
  pl.route.rte=rteOf(E);return true}
function awyIns(E,k,aw,to,prev){const R=NAV.R[aw];if(!R.p.includes(prev)||!R.p.includes(to))return 'NOT ON AIRWAY';const seg=awySeg(aw,prev,to);if(!seg)return 'INVALID ENTRY';
  const j=E.findIndex((e,q)=>q>=k&&e.fix===to);if(j>=0)E.splice(k,j-k+1);
  const ins=seg.map(s=>({fix:s.b,via:aw}));E.splice(k,0,...ins);fixNext(E,k+ins.length);return true}
function fixNext(E,j){const n=E[j],p=E[j-1];if(!n||!p)return;if(n.via&&n.via!=='DCT'){const R=NAV.R[n.via];if(!R||!R.p.includes(p.fix)||!R.p.includes(n.fix)||Math.abs(R.p.indexOf(p.fix)-R.p.indexOf(n.fix))!==1)n.via='DCT'}}
function enrDelete(pl,k){const E=enrList(pl.route.rte);if(!E[k])return msg('INVALID DELETE');E.splice(k,1);fixNext(E,k);pl.route.rte=rteOf(E);return true}
// 高度・速度の入力（120/FL120・/9000・9000A・FL120・120/）
function parseVC(t){t=t.toUpperCase().replace(/\s/g,'');const o={};
  const alt=a=>{const m=a.match(/^(FL)?(\d{2,5})([AB])?$/);if(!m)return null;let ft=m[1]?+m[2]*100:+m[2];if(!m[1]&&m[2].length<=3)return null;if(!(ft>=0&&ft<=25000))return null;return (ft>=14000?'FL'+String(Math.round(ft/100)).padStart(3,'0'):String(ft))+(m[3]||'')};
  const spd=a=>{if(!/^\d{2,3}$/.test(a))return null;const v=+a;return v>=40&&v<=250?String(v):null};
  if(t.includes('/')){const [a,b]=t.split('/');if(a){o.spd=spd(a);if(!o.spd)return null}if(b){o.alt=alt(b);if(!o.alt)return null}if(!a&&!b)return null;return o}
  if(/^\d{2,3}$/.test(t)){o.spd=spd(t);return o.spd?o:null}
  o.alt=alt(t);return o.alt?o:null}

/* ---------- 画面（14 行 × 24 文字） ---------- */
let SCR;
function blank(){SCR=[];for(let r=0;r<14;r++)SCR.push({c:Array(W).fill(' '),k:Array(W).fill('w'),z:Array(W).fill(0),s:r%2===1&&r<13})}
// 文字の大小：sz='s' 小・'l' 大。文字列の中の ~ で小さい文字の始め／終わり（単位など）。
// メニューのプロンプト（<DEPARTURE・PERF INIT> など）は大きい文字。行の両端の < > は塗りつぶしの三角で表示（AW139 実機の画面の写真）
const vlen=t=>String(t).replace(/~/g,'').length;
function put(r,col,txt,k,sz){txt=String(txt);if(!SCR[r])return;let small=false,auto=0;const tt=txt.trim();
  if(sz==='s')auto=1;else if(sz==='l')auto=2;
  let c=col;for(let i=0;i<txt.length;i++){const ch=txt[i];if(ch==='~'){small=!small;continue}if(c>=0&&c<W){SCR[r].c[c]=ch;SCR[r].k[c]=k||'w';SCR[r].z[c]=small?1:auto}c++}}
const putR=(r,txt,k,sz)=>put(r,W-vlen(txt),txt,k,sz);
// その行を大きい文字にする（実機の画面で小さい見出し行を使わないページ）
const big=(...rs)=>rs.forEach(r=>{if(SCR[r])SCR[r].s=false});
const putC=(r,txt,k,sz)=>put(r,Math.floor((W-vlen(txt))/2),txt,k,sz);
function title(t,pg,n){n=n||1;pg=pg||0;const pn='~'+(pg+1)+'/'+n+'~';const tl=vlen(t);if(tl+vlen(pn)+1>W){putC(0,t,'w');if(n>1)putR(0,pn,'w');return}put(0,Math.max(0,Math.floor((W-6-tl)/2)+1),t,'w');putR(0,pn,'w')}
const row=i=>i*2;const lab=i=>i*2-1;
function pages(n){F._pages=n;F.pg=((F.pg%n)+n)%n}

/* ---------- ACTIVE FLT PLAN ---------- */
const flying=()=>F.act>1||F.sim.run||!!F.hs||!!F.dto;
function gsNow(){return F.src==='GPS'&&F.gpsGs!=null&&F.gpsGs>30?F.gpsGs:(F.ap&&F.ap.tas&&F.src==='SIM'?F.ap.tas:(F.sim.gs||+PV.get('tas')||120))}
// 各区間までの残り距離（現在位置から）
function cumDist(L){const o=[];const p=F.pos;let c=0;for(let i=0;i<L.length;i++){if(i<F.act){o[i]=null;continue}
  if(i===F.act){c=p&&L[i].pos?gc(p,L[i].pos):(L[i].d||0)}else c+=L[i].d||0;o[i]=c}return o}
function fplItems(L){const miss=F.missAct;const it=[];const hasProc=L.some(l=>/SID|STAR|APP/.test(l.seg));const hasEnr=L.some(l=>l.seg==='ENR');
  const s0=flying()?Math.max(0,F.act-1):0;
  for(let i=s0;i<L.length;i++){const l=L[i];if(l.hidden)continue;if(l.seg==='MISS'&&!miss)break;if(!hasProc&&!hasEnr&&l.seg==='DEST')continue;it.push({i,l})}
  if((F.hs||F.os||F.susp||F.motSus||(L[F.act]&&L[F.act].hidden))&&it.length)it[0]={hold:true};
  if(!it.length||!L.length)it.unshift({orig:true});
  it.push({dest:true,via:!hasProc&&!hasEnr});
  return it}
const zt=ms=>{const d=new Date(ms);return String(d.getUTCHours()).padStart(2,'0')+String(d.getUTCMinutes()).padStart(2,'0')+'Z'};
// 時刻の欄：飛行中（または ETD 入力済み）は到着予定時刻 ETA（Z）、地上では ETE
function tcol(min){if(min==null||!isFinite(min))return '';if(flying())return zt(Date.now()+min*60000);
  if(F.etd){const n=new Date();const b=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate(),+F.etd.slice(0,2),+F.etd.slice(2));return zt(b+min*60000)}return etef(min)}
function spdCmd(){const si=spdInfo();if(si)return si.v!=null?String(si.v):'---';const L=legs();const rem=remain(L,F.pos);const crzFt=lvlFt(PV.get('lvl'))||5000;const ph=phase(L,rem);
  return String(ph==='CLB'?(PV.get('clb')||'---'):ph==='DES'?(PV.get('dsc')||'---'):(PV.get('crz')||casFromTas(+PV.get('tas')||120,crzFt)))}
function fromLine(ln,txt,t){put(row(ln),0,pad(txt,7),'a');if(t)put(row(ln),8,zt(t),'g');{const si=spdInfo();putR(lab(ln),(si.m==='LATCHED'||si.m==='MAN SPD'?si.m:'SPD CMD')+' ','w')}putR(row(ln),spdCmd(),'c')}
function legLine(ln,l,i,cum,opts){const L=opts.L||legs();const isFrom=i===F.act-1&&flying(),isTo=i===F.act;const dt=F.dto&&F.dto.i===i&&isTo&&l.pos&&F.pos;
  if(isFrom&&F.dto&&F.dto.i===F.act)return fromLine(ln,F.vec&&F.vec.i===F.act?'VECTORS':'DIRECT',F.dto.t);
  if(isFrom&&ln===1)return fromLine(ln,l.id,F.seqT&&F.seqT[l.id]);
  const lb=dt?[magOf(crs(F.dto.from,l.pos),mv(activePlan())),gc(F.pos,l.pos)]:(!opts.noLab&&l.crs!=null&&!(i===0&&!flying())?[l.crs,l.d]:null);
  if(l.arc&&!dt&&!opts.noLab){put(lab(ln),1,l.arc.r.toFixed(1)+' ARC '+l.arc.dir,'g');put(lab(ln),13,nm(l.d)+'NM','g')}
  else if(lb){put(lab(ln),1,cT(lb[0]),'g');const fin=foMark(l);if(fin)put(lab(ln),5,'F','h');put(lab(ln),fin?7:6,nm(lb[1])+'NM','g')}
  const idTxt=i===0&&/^RW/.test(l.id)&&l.ap?l.id+' '+l.ap:l.id;
  put(row(ln),0,pad(idTxt,i===0?10:9),isTo?'m':(isFrom?'a':(l.seg==='MISS'&&!F.missAct?'c':'g')));
  {const mk=patMark(l);if(mk)put(row(ln),Math.min(l.id.length,9),mk,'h')}
  if(l.tmp==='rad')put(row(ln),0,pad(l.id,6),'h');
  if(cum&&cum[i]!=null&&!(i===0))put(row(ln),Math.max(8,Math.min(idTxt.length,9)+1),tcol(cum[i]/gsNow()*60),'g','s');
  if(i>0){const v=F.vc[l.id]||{};const alt=v.alt||l.alt;
    if(l.seg==='APP'&&l.role==='MAPt'&&!v.alt){const B=ap(activePlan().route.dst);putR(row(ln),(+(PV.get('ang')||3)).toFixed(1)+'°/'+String(Math.round((((B&&B.e)||0)+50)/10)*10).padStart(4,'0'),'c');return}
    if(alt)putR(lab(ln),(l.seg==='SID'||l.seg==='MISS'?'CLB':(['STAR','APP','MOT'].includes(l.seg)?'DES':(i<L.length/2?'CLB':'DES')))+' ','w');
    {const at=alt?String(alt).replace(/([AB])$/,'~$1~'):'~-----~';putR(row(ln),(v.spd?String(v.spd):'~---~')+'/'+at,alt||v.spd?'c':'w')}}}
const PAGES={};
PAGES.FPL={draw(){if(F.cal)return calDraw();if(F.mot)return motFplDraw(legs());const pl=activePlan();const L=legs();const it=fplItems(L);const cum=cumDist(L);
    const missL=F.missAct?[]:L.map((l,i)=>({l,i})).filter(o=>o.l.seg==='MISS');const mapI=missL.length?missL[0].i-1:-1;
    const nA=Math.max(1,Math.ceil(it.length/5));const nM=missL.length?Math.ceil((missL.length+1)/5):0;const n=nA+nM+1;pages(n);const pg=F.pg;F._sl=[];
    const isAlt=pg===n-1,isMiss=!isAlt&&pg>=nA;
    title(isAlt?'ALTERNATE FPL':isMiss?'MISSED APRCH':'ACTIVE FLT PLAN',pg,n);
    if(isAlt){const dst=pl.route.dst,alt=pl.route.alt;put(row(1),0,dst||'-----','w');F._sl[1]={altFrom:true};
      if(alt){const E=enrList(altRte(pl));let ln=2;let prev=ap(dst)&&ap(dst).p;const lg=(q,txt)=>{if(prev&&q)put(lab(ln),1,cT(magOf(crs(prev,q),mv(pl)))+' '+nm(gc(prev,q))+'NM','g')};
        E.slice(0,3).forEach((e,k)=>{const q=fixPos(e.fix);lg(q);if(e.via&&e.via!=='DCT')put(lab(ln),15,e.via,'g');put(row(ln),0,e.fix,'w');F._sl[ln]={altW:k};prev=q||prev;ln++});
        if(F.altR&&F.altR.closed&&F.altR.k===dst+'|'+alt){const b=ap(alt);lg(b&&b.p);put(row(ln),0,alt,'w');F._sl[ln]={altn:true,altC:true};putR(lab(ln),'ALTN ','w');putR(row(ln),alt,'w')}
        else{put(lab(ln),1,'VIA.TO','w');put(row(ln),0,'-----','w');putR(lab(ln),'ALTN ','w');putR(row(ln),alt,'w');F._sl[ln]={altVia:true,altn:true}}}
      else{putR(lab(2),'ALTERNATE ','w');putR(row(2),'-----','w');F._sl[2]={altn:true}}}
    else if(isMiss){const k0=(pg-nA)*5;const arr=[{l:L[mapI],i:mapI},...missL];for(let k=0;k<5;k++){const o=arr[k0+k];if(!o)break;legLine(k+1,o.l,o.i,null,{noLab:k0+k===0,L});F._sl[k+1]={leg:o}}}
    else{const k0=pg*5;for(let k=0;k<5;k++){const o=it[k0+k];if(!o)break;const ln=k+1;F._sl[ln]=o;
        if(o.orig){put(lab(ln),1,'ORIGIN/ETD','w');put(row(ln),0,pl.route.dep||'-----','w');if(F.etd)put(row(ln),8,'/'+F.etd,'c');continue}
        if(o.hold){put(row(ln),0,(F.susp||F.motSus)?'SUSPEND':F.os?'ORBIT':F.hs?(F.holdExit?'EXITING HOLD':'HOLDING'):'PROCEDURE TURN','g');putR(lab(ln),'SPD CMD ','w');putR(row(ln),String((F.holds[L[F.act].id]||{}).spd||90),'c');continue}
        if(o.dest){if(o.via){put(lab(ln),1,'VIA.TO','w');put(row(ln),0,'-----','w')}putR(lab(ln),'DEST ','w');putR(row(ln),pl.route.dst||'-----','w');continue}
        if(o.i===0&&!flying())put(lab(ln),1,'ORIGIN/ETD','w');
        legLine(ln,o.l,o.i,cum,{L});if(o.i===0&&F.etd)put(row(ln),11,'/'+F.etd,'c')}
      if(pg===nA-1&&it.length-(nA-1)*5<=3&&!flying()){putC(lab(5),'SAVE ACTIVE FLT','w');putC(row(5),'PLAN TO ----------','w');F._sl[5]=F._sl[5]||{save:true}}}
    if(F.dirMode){put(lab(1),0,'----- ','w');put(lab(1),6,'DIRECT','b');put(row(6),0,'<PATTERN','w');putR(row(6),'INTERCEPT>','w');return}
    const p6=fpl6(L);if(p6.l)put(row(6),0,'<'+p6.l,p6.lk||'w');if(p6.r)putR(row(6),p6.r+'>','w');F._p6=p6},
  lsk(s,i){if(F.cal)return calLsk(s,i);if(F.mot)return motFplLsk(s,i,legs());const L=legs();const sp=F.sp.trim().toUpperCase();
    if(s==='R'&&i===1&&F.pg===0&&sp==='*DELETE*'&&F.spdLatch){F.spdLatch=null;F.sp='';return draw()}
    if(i===6){if(F.dirMode){if(s==='L')go('PATT');else{F.dirMode=false;F.sp='*INTERCEPT*';draw()}return}const p=F._p6||{};const t=s==='L'?p.l:p.r;
      if(t==='DEPARTURE')return openDep();if(t==='PERF INIT')return go('PINIT',0);if(t==='ARRIVAL')return openArr();
      if(t==='MISSED APPR'){F.missAct=true;draw();return}
      if(t==='ALTERNATE'){F.altAct=true;saveF();draw();return}
      if(t==='CLEAR FPL'){F.altAct=false;F.missAct=false;F.fs=null;return edit(pl=>{pl.route={dep:'',dst:'',rte:'',alt:''};pl.proc=clone(EMPTYP)})}
      if(t==='RESUME'){if(F.motSus)return motResume();const l=L[F.act];if(l&&F.pat[l.id])delete F.pat[l.id].sus;F.susp=false;saveF();if(F.susp===false&&L[F.act+1]){F.act++;F.dto=F.pos?{i:F.act,from:F.pos.slice(),t:Date.now()}:null}draw();return}
      if(t==='ACT VECTORS'){const fi=L.findIndex(l=>l.role==='FAF');const f=L[fi];if(needPos())return;if(!f||!f.pos||!F.pos)return msg('INVALID ENTRY');const ic=f.crs!=null?f.crs:magOf(crs(F.pos,f.pos),mv(activePlan()));
        const back=dest(f.pos,(ic+mv(activePlan())+180)%360,8);F.act=fi;F.dto={i:fi,from:back,t:Date.now()};F.vec={i:fi};F.pg=0;draw();return}
      if(t==='EXIT'){if(!F.os&&!F.hs){const t2=L[F.act];if(t2&&F.pat[t2.id]&&F.pat[t2.id].orbit){keepAct(()=>{delete F.pat[t2.id].orbit});draw();return}}if(F.os){const L2=legs();const id=L2[F.os.i]&&L2[F.os.i].id;F.os=null;keepAct(()=>{if(F.pat[id])delete F.pat[id].orbit});F.sp='';advance(legs());draw();return}if(F.hs){F.holdExit=true}else{const id=L[F.act]&&L[F.act].id;delete F.holds[id];saveF()}draw();return}
      if(t==='RESUME HOLD'){F.holdExit=false;draw();return}return}
    const sl=(F._sl||[])[i];if(!sl){if(sp)return msg('INVALID ENTRY');return}
    if(sl.save){if(s!=='R'||!sp)return;return saveActive(sp)}
    if((sl.altW!=null||sl.altVia||sl.altC)&&s==='L'){const pl0=activePlan();const k0=pl0.route.dst+'|'+pl0.route.alt;const t=clone(pl0);t.route.rte=altRte(pl0);if(!sp)return;
      if(sl.altC){if(sp!=='*DELETE*')return msg('INVALID ENTRY');F.altR=Object.assign({},F.altR,{closed:false})}
      else if(sl.altW!=null){if(sp!=='*DELETE*')return msg('INVALID ENTRY');enrDelete(t,sl.altW);F.altR={k:k0,rte:t.route.rte}}
      else{if(sp===pl0.route.alt){F.altR={k:k0,rte:t.route.rte,closed:true}}else{if(sp.startsWith('*'))return msg('INVALID ENTRY');if(!enrInsert(t,enrList(t.route.rte).length,sp,pl0.route.dst))return;F.altR={k:k0,rte:t.route.rte}}}
      saveF();F.sp='';return draw()}
    if(sl.altn||sl.altFrom){if(s==='L'&&sl.altFrom){if(!sp){F.sp=activePlan().route.dst;return draw()}return msg('INVALID ENTRY')}
      if(sp==='*DELETE*')return edit(pl=>{pl.route.alt=''});if(!sp)return;if(!ap(sp))return msg('NOT IN DATA BASE');return edit(pl=>{pl.route.alt=sp})}
    // 直行（DIR を押したあと）
    if(F.dirMode&&s==='L'){if(sp&&sp.startsWith('*'))return msg('INVALID ENTRY');return dirTo(sl,sp,L)}
    if(['*FLYOVER*','*ORBIT*','*RADIAL*','*PCDR TURN*','*SEARCH*','*SUSPEND*','*INTERCEPT*'].includes(sp)){const o=sl.leg||sl;const l=o.l;if(!l||!l.pos||l.tmp||o.i===0||s!=='L')return msg('INVALID ENTRY');return patSel(sp,l,o.i)}
    if(sp==='*HOLD*'){const l=sl.leg?sl.leg.l:(sl.l);if(!l||sl.i===0&&!l.pos)return msg('INVALID ENTRY');return holdOpen(l.id,sl.i!=null?sl.i:sl.leg.i,s==='L'&&sl.i===F.act-1&&flying())}
    if(sl.orig||(sl.i===0&&s==='L')){if(!sp){F.sp=activePlan().route.dep||'';return draw()}
      if(/^\/\d{4}$/.test(sp)){F.etd=sp.slice(1);saveF();F.sp='';return draw()}
      if(sp==='*DELETE*')return edit(pl=>{pl.route={dep:'',dst:'',rte:'',alt:''};pl.proc=clone(EMPTYP)});
      if(!ap(sp))return msg('NOT IN DATA BASE');return edit(pl=>{pl.route.dep=sp;Object.assign(pl.proc,{drw:'',sid:'',sidE:0,sidT:-1})})}
    if(sl.dest){if(s==='R'){if(!sp){F.sp=activePlan().route.dst||'';return draw()}if(sp==='*DELETE*')return msg('INVALID DELETE');if(!ap(sp))return msg('NOT IN DATA BASE');
        return edit(pl=>{pl.route.dst=sp;Object.assign(pl.proc,{star:'',starE:0,app:'',arrMode:'star'})})}
      if(sl.via){if(!sp)return;const pl=activePlan();if(sp===pl.route.dst)return msg('FLT PLAN CLOSED');return edit(pl=>enrInsert(pl,enrList(pl.route.rte).length,sp,L.find(l=>l.seg==='SID')?L.filter(l=>l.seg==='SID').pop().id:null))}
      return sp?msg('INVALID ENTRY'):undefined}
    if(sl.hold)return;
    const o=sl.leg||sl;const l=o.l,li=o.i;if(!l)return;
    if(s==='R'&&li===0)return sp?msg('INVALID ENTRY'):undefined;
    if(s==='R'){if(!sp)return;if(sp==='*DELETE*'){if(!F.vc[l.id])return msg('INVALID DELETE');delete F.vc[l.id];saveF();F.sp='';return draw()}
      const v=parseVC(sp);if(!v)return msg('INVALID ENTRY');F.vc[l.id]=Object.assign(F.vc[l.id]||{},v);saveF();F.sp='';return draw()}
    if(!sp){F.sp=l.id;return draw()}
    if(sp==='*DELETE*'){if(patDelete(l))return;if(F.holds[l.id]){delete F.holds[l.id];saveF();F.sp='';return draw()}
      if(l.tmp==='pin'&&F.pins&&F.pins[l.pinOf]){F.pins[l.pinOf]=F.pins[l.pinOf].filter(x=>x!==l.id);if(!F.pins[l.pinOf].length)delete F.pins[l.pinOf];saveF();F.sp='';return draw()}
      if(l.seg==='ENR'&&l.ei!=null){if(flying()&&li===F.act){F.cal={id:l.id,ei:l.ei,li};F.sp='';return draw()}return edit(pl=>enrDelete(pl,l.ei))}if(procDelOk(l)){if(flying()&&li===F.act){F.cal={id:l.id,proc:1,li,l};F.sp='';return draw()}procDel(l);if(li<F.act)F.act=Math.max(1,F.act-1);F.sp='';return draw()}return msg('INVALID DELETE')}
    // RADIAL の waypoint の間には入れられない（マニュアル 6-136）
    if(s==='L'&&sp&&!sp.startsWith('*')){const pr=L[li-1];if((pr&&pr.tmp==='rad'&&pr.part==='in'&&pr.of===l.id)||(l.tmp==='rad'&&l.part==='out'))return msg('INVALID ENTRY')}
    // fix の挿入（選んだ行の前に入る）
    // 地点//距離（P//D、マニュアル 9-3・旧版 7-20 の VNAV OFFSET）：計画の線に沿って地点から距離の所に *PDxx を置く。/高度 で高度制限も付けられる。
    //  手前か先か（推定・実機未確認）：地点の行に入れると「地点の手前」、地点より後ろの行に入れると「地点の先」
    {const m=sp.match(/^([A-Z0-9]{2,5})\/\/(\d{1,4}(?:\.\d)?)(?:\/(.+))?$/);if(m)return pdInsert(L,li,m[1],+m[2],m[3]||'')}
    // 一時 waypoint の定義をそのまま入れる（マニュアル 9-3：緯度経度 *LL・地点/方位/距離 *PBD・地点/方位/地点/方位 *RR）
    if(/\//.test(sp)||llIn(sp)){const pi=placeIn(sp);if(!pi||!pi.def)return msg('INVALID ENTRY');const pre=llIn(sp)?'LL':/^[A-Z0-9]{2,5}\/\d{1,3}(?:\.\d)?T?\/[A-Z0-9]{2,5}\//.test(sp)?'RR':'PBD';const id=tmpWpt(pre,pi.p,pi.def);F.sp='';
      if(l.seg==='ENR'&&l.ei!=null)return edit(pl=>enrInsert(pl,l.ei,id));
      if(l.seg==='SID'){const lastSid=L.filter(x=>x.seg==='SID').pop();return edit(pl=>enrInsert(pl,0,id,lastSid&&lastSid.id))}
      if(li===L.slot&&slotIsEntry(L,li)){const lastSid=L.filter(x=>x.seg==='SID').pop();return edit(pl=>enrInsert(pl,enrList(pl.route.rte).length,id,lastSid&&lastSid.id))}
      if(procPin(l,id))return draw();return msg('INVALID ENTRY')}
    if(l.seg==='ENR'&&l.ei!=null)return edit(pl=>enrInsert(pl,l.ei,sp));
    if(l.seg==='SID'){const lastSid=L.filter(x=>x.seg==='SID').pop();return edit(pl=>enrInsert(pl,0,sp,lastSid&&lastSid.id))}
    if(li===L.slot&&slotIsEntry(L,li)){const lastSid=L.filter(x=>x.seg==='SID').pop();return edit(pl=>enrInsert(pl,enrList(pl.route.rte).length,sp,lastSid&&lastSid.id))}
    if(/STAR|APP|MISS/.test(l.seg)){if(!fixPos(sp)&&!F.pw[sp])return msg('NOT IN DATA BASE');if(procPin(l,sp)){F.sp='';return draw()}}
    msg('INVALID ENTRY')}};
function fpl6(L){const o={};const rem=remain(L,F.pos);
  if(F.motSus)o.l='RESUME';else if(F.susp||(L[F.act]&&F.pat[L[F.act].id]&&F.pat[L[F.act].id].sus&&!L[F.act].tmp))o.l='RESUME';else if(F.hs)o.l=F.holdExit?'RESUME HOLD':'EXIT';
  else if(F.os)o.l='EXIT';else{const t=L[F.act];if(t&&(F.holds[t.id]||(F.pat[t.id]&&F.pat[t.id].orbit))&&rem.to!=null&&rem.to/gsNow()*60<=1.2)o.l='EXIT'}
  if(!o.l&&!F.missAct){const fi=L.findIndex(l=>l.role==='FAF');const mi=L.findIndex(l=>l.role==='MAPt');
    if(fi>0&&((F.act===fi&&rem.to!=null&&rem.to<=2)||F.act>fi&&F.act<=mi)&&L.some(l=>l.seg==='MISS'))o.l='MISSED APPR'}
  if(!o.l&&!F.hs&&!F.vec){const fi=L.findIndex(l=>l.role==='FAF');const a=L[F.act];if(fi>0&&a&&F.act<fi&&(a.seg==='STAR'||a.seg==='APP')&&flying())o.l='ACT VECTORS'}
  // ALTERNATE：代替が入っていて、目的地まで 25NM 以内（進入があるときは復行を始めたあと）
  if(!o.l&&!F.altAct){const pl=activePlan();if(pl.route.alt){const hasApp=L.some(l=>l.seg==='APP');const B=ap(pl.route.dst);if(hasApp?F.missAct:(F.pos&&B&&B.p&&gc(F.pos,B.p)<=25))o.l='ALTERNATE'}}
  if(!o.l&&!flying()&&activePlan().route.dep)o.l='DEPARTURE';
  // 着陸のあと（マニュアル 4-52）：CLEAR FPL
  if(F.fs&&F.fs.land&&!F.sim.run&&activePlan().route.dep){o.r='CLEAR FPL';return o}
  if(!F.perfOk)o.r='PERF INIT';else if(rem.tot!=null&&rem.tot<=200&&activePlan().route.dst)o.r='ARRIVAL';
  return o}
// 直行（DIRECT-TO）。マニュアル 11-2：選んだ waypoint より前は消え、選んだ waypoint が TO になる
// 今の位置が要る操作：POSITION INIT で位置を LOAD していないと NO PRESENT POSITION（マニュアル 13-10）
function needPos(){if(F.posOk&&F.pos)return false;msg('NO PRESENT POSITION');return true}
function dirTo(sl,sp,L){if(needPos())return;let idx=sl.leg?sl.leg.i:sl.i;
  if(sp){idx=L.findIndex((l,k)=>k>=Math.max(1,F.act-1)&&l.id===sp);
    if(idx<0){const a=L[F.act];let k;if(!a||a.seg==='SID'||a.seg==='ORIG')k=0;else if(a.seg==='ENR')k=a.ei;else{if(!fixPos(sp)&&!F.pw[sp])return msg('NOT IN DATA BASE');if(!procPin(a,sp))return msg('NOT IN FLT PLAN');k=null}
      const lastSid=L.filter(x=>x.seg==='SID').pop();if(k!=null&&!edit(pl=>enrInsert(pl,k,sp,lastSid&&lastSid.id)))return;const L2=legs();idx=L2.findIndex((l,q)=>q>=1&&l.id===sp);if(idx<0)return;}}
  if(idx==null||idx<1)return msg('INVALID ENTRY');
  // 直行で飛ばした fix を計画（アプリの地図・飛行計画）からも消す
  {const Lc=legs();const tg=Lc[idx];const keep=F.pos.slice();
    if(tg&&(tg.seg==='ENR'||['STAR','APP','DEST'].includes(tg.seg))){const id=tg.id,seg=tg.seg;
      edit(pl=>{const E=enrList(pl.route.rte);const nr=seg==='ENR'?rteOf(E.slice(tg.ei)):'';if(nr===pl.route.rte&&!pl.proc.sid)return false;pl.route.rte=nr;pl.proc.sid='';pl.proc.sidT=-1;pl.proc.sidE=0});
      F.pos=keep;const L3=legs();const k=L3.findIndex((l,q)=>q>=1&&l.id===id);if(k>0)idx=k}}
  F.act=idx;F.dto={i:idx,from:F.pos.slice(),t:Date.now()};F.vec=null;F.hs=null;F.holdExit=false;F.dirMode=false;F.sp='';F.pg=0;draw()}

/* ---------- パターン（FLYOVER・ORBIT・RADIAL・PROCEDURE TURN）と経路の形 ---------- */
// 飛行計画にパターンの一時 waypoint を入れる（RADIAL：*PBDxx、PROCEDURE TURN：*INTxx と折り返し）
function injectPat(out,v){if(!Object.keys(F.pat||{}).length)return;let n=0,m=0;const res=[];
  for(let i=0;i<out.length;i++){const o=out[i];const pt=(o.pos&&!o.tmp&&F.pat[o.id])||{};
    if(pt.rad&&pt.rad.inC!=null&&pt.rad.inD&&i>0)res.push({id:pt.rad.inId||'*PBD'+String(++n).padStart(2,'0'),seg:'TMP',tmp:'rad',of:o.id,part:'in',pos:dest(o.pos,(pt.rad.inC+v+180+360)%360,pt.rad.inD),alt:''});
    res.push(o);
    if(pt.rad&&pt.rad.outC!=null&&pt.rad.outD)res.push({id:pt.rad.outId||'*PBD'+String(++n).padStart(2,'0'),seg:'TMP',tmp:'rad',of:o.id,part:'out',pos:dest(o.pos,(pt.rad.outC+v+360)%360,pt.rad.outD),alt:''});
    if(pt.srch){let k=0;srchPts(o.pos,pt.srch,v).forEach(p=>res.push({id:'SP'+String(++k).padStart(3,'0'),seg:'TMP',tmp:'srch',of:o.id,pos:p,alt:''}))}
    if(pt.pt){const nx=out.slice(i+1).find(q=>q.pos);if(nx){const inb=crs(o.pos,nx.pos),ot=(inb+180)%360;const P1=dest(o.pos,ot,ptDist(pt.pt));const bc=(ot+(pt.pt.dir==='L'?-pt.pt.ang:pt.pt.ang)+360)%360;
      res.push({id:'*INT'+String(++m).padStart(2,'0'),seg:'TMP',tmp:'pt',of:o.id,pos:P1,alt:''},{id:'(PT)',seg:'TMP',tmp:'pt',hidden:true,fo:true,of:o.id,pos:dest(P1,bc,ptSpd()/60),alt:''},Object.assign({},o,{rep:true,ei:undefined,tmp:'ptin'}))}}}
  out.length=0;res.forEach(x=>out.push(x))}
const ptSpd=()=>+(PV.get('app')||0)||120;
const ptDist=p=>p.dist!=null?p.dist:p.time!=null?p.time*ptSpd()/60:3.5;
const foMark=l=>!!l&&!l.hidden&&(l.role==='MAPt'||!!(F.pat[l.id]&&F.pat[l.id].fo&&!l.tmp));
const isFO=(L,i)=>{const l=L[i];return !!l&&(foMark(l)||!!l.fo||!!F.holds[l.id]||!!(F.pat[l.id]&&F.pat[l.id].orbit))};
function patMark(l){if(l.tmp||l.seg==='ORIG')return '';const p=F.pat[l.id]||{};return F.holds[l.id]?'H':p.orbit?'O':p.pt?'P':p.rad?'R':p.sus?'S':''}
function keepAct(fn){const L0=legs();const a=L0[F.act];const id=a&&a.id;fn();saveF();const L=legs();
  if(id){let b=-1,bd=1e9;L.forEach((l,i)=>{if(l.id===id&&!l.hidden){const d=Math.abs(i-F.act);if(d<bd){bd=d;b=i}}});if(b>0)F.act=b}if(F.dto)F.dto.i=F.act}
function patDelete(l){if(l.tmp==='rad'){keepAct(()=>{const r=F.pat[l.of]&&F.pat[l.of].rad;if(!r)return;if(l.part==='in'){r.inC=null;r.inD=null}else{r.outC=null;r.outD=null}if(r.inC==null&&r.outC==null)delete F.pat[l.of].rad});F.sp='';draw();return true}
  if(l.tmp==='srch'){keepAct(()=>{if(F.pat[l.of])delete F.pat[l.of].srch});F.sp='';draw();return true}
  if(l.tmp==='pin')return false;
  if(l.tmp==='arcint'){const k=Object.keys(F.arcInt||{}).find(k=>F.arcInt[k].id===l.id);if(k){keepAct(()=>{const o=Object.assign({},F.arcInt);delete o[k];F.arcInt=o});saveF();F.sp='';draw();return true}}
  if(l.tmp){msg('INVALID DELETE');return true}const p=F.pat[l.id];if(!p)return false;
  for(const k of ['fo','__hold','orbit','rad','pt','srch','sus']){if(k==='__hold'){if(F.holds[l.id])return false;continue}if(p[k]){keepAct(()=>{delete p[k];if(!Object.keys(p).length)delete F.pat[l.id]});F.sp='';draw();return true}}return false}
function patSel(sp,l,i){F.sp='';if(!CFG().spm&&(sp==='*ORBIT*'||sp==='*RADIAL*'))return msg('INVALID ENTRY');const L=legs();const isFrom=i===F.act-1&&flying();
  if(sp==='*INTERCEPT*'&&l.arc){let f=i-1;while(f>=0&&(!L[f].pos||L[f].hidden||L[f].arcStart||L[f].tmp==='arcint'))f--;if(f<0)return msg('INVALID ENTRY');X.ic={from:L[f].id,fi:f,to:l.id,ti:i,r1:null,r2:null,arc:true};return go('INTC')}
  if(sp==='*INTERCEPT*'){let f=i-1;while(f>=0&&(!L[f].pos||L[f].hidden))f--;if(f<0||!L[i].pos)return msg('INVALID ENTRY');X.ic={from:L[f].id,fi:f,to:l.id,ti:i,r1:null,r2:null};return go('INTC')}
  if(sp==='*SEARCH*'){const st=isFrom&&F.pos?F.pos:l.pos;const trk=isFrom?Math.round(trackNow(L)||0):(l.crs!=null?Math.round(l.crs):0);X.sr={id:l.id,trk};return go('SRCH')}
  if(sp==='*SUSPEND*'){if(isFrom&&needPos())return;if(isFrom&&F.pos){const a=L[F.act];if(!a)return msg('INVALID ENTRY');const id=tmpWpt('SUS',F.pos.slice(),'');F.pat[id]={sus:true};if(a.seg==='ENR'&&a.ei!=null)edit(pl=>enrInsert(pl,a.ei,id));else if(!procPin(a,id))return msg('INVALID ENTRY');else draw();const L2=legs();const k=L2.findIndex(q=>q.id===id);if(k>0){F.act=k;F.dto={i:k,from:F.pos.slice(),t:Date.now()}}return draw()}
    keepAct(()=>{F.pat[l.id]=Object.assign(F.pat[l.id]||{},{sus:true})});return draw()}
  if(sp==='*FLYOVER*'){keepAct(()=>{F.pat[l.id]=Object.assign(F.pat[l.id]||{},{fo:true})});return draw()}
  const p=F.pat[l.id]||{};
  if(sp==='*ORBIT*'){F.pp=Object.assign({k:'orbit',id:l.id,i,r:null,spd:null,dir:'CCW',ex:!!p.orbit},p.orbit||{});return go('ORBIT')}
  if(sp==='*RADIAL*'){F.pp=Object.assign({k:'rad',id:l.id,i,inC:null,inD:null,outC:null,outD:null,ex:!!p.rad},p.rad||{});return go('RADIAL')}
  if(sp==='*PCDR TURN*'){F.pp=Object.assign({k:'pt',id:l.id,i,ang:45,dir:'L',time:null,dist:null,ex:!!p.pt},p.pt||{});return go('PCDR')}}
function patSave(k,obj){const id=F.pp.id;keepAct(()=>{F.pat[id]=F.pat[id]||{};F.pat[id][k]=obj;if(k==='orbit')delete F.pat[id].fo})}
function patList(){const o=[];Object.keys(F.holds).forEach(id=>o.push({t:'HOLD',id}));Object.entries(F.pat).forEach(([id,p])=>{if(p.fo)o.push({t:'FLYOVER',id});if(p.orbit)o.push({t:'ORBIT',id});if(p.rad)o.push({t:'RADIAL',id});if(p.pt)o.push({t:'PCDR TURN',id});if(p.srch)o.push({t:'SEARCH',id});if(p.sus)o.push({t:'SUSPEND',id})});return o}
PAGES.ORBIT={draw(){const p=F.pp;title('ORBIT');put(lab(1),1,'ORBIT FIX','w');putR(lab(1),'RADIUS ','w');put(row(1),0,p.id,'w');putR(row(1),p.r?p.r.toFixed(1)+'NM':'---','c');
    put(lab(2),1,'SPEED','w');put(row(2),0,'MAX END','c');putR(row(2),'OR '+(p.spd||'---'),'c');put(lab(3),1,'DIRECTION','w');put(row(3),0,p.dir,'c');putR(row(3),'OR '+(p.dir==='CW'?'CCW':'CW')+'>','w');
    if(p.ex)putR(row(6),'DELETE>','w');else{put(row(6),0,'<CLEAR','w');if(p.r)putR(row(6),'ACTIVATE>','w')}},
  lsk(s,i){const p=F.pp;const sp=F.sp.trim();const k=s+i;const sv=()=>({r:p.r,spd:p.spd,dir:p.dir});const upd=()=>{if(p.ex)patSave('orbit',sv());F.sp='';draw()};
    if(k==='L6'&&!p.ex){F.pp=null;return go('FPL',0)}if(k==='R6'){if(p.ex){keepAct(()=>{delete F.pat[p.id].orbit});if(F.os)F.os=null}else{if(!p.r)return;patSave('orbit',sv())}F.pp=null;return go('FPL',0)}
    if(k==='R3'){p.dir=p.dir==='CW'?'CCW':'CW';return upd()}if(!sp)return;const v=+sp;
    if(k==='R1'){if(!(v>=1&&v<=99.9))return msg('INVALID ENTRY');p.r=v;return upd()}if(k==='R2'){if(sp==='*DELETE*')p.spd=null;else{if(!(v>=40&&v<=200))return msg('INVALID ENTRY');p.spd=v}return upd()}msg('INVALID ENTRY')}};
PAGES.RADIAL={draw(){const p=F.pp;title('RADIAL');put(lab(1),1,'RADIAL FIX','w');put(row(1),0,p.id,'w');put(lab(2),1,'INBOUND','w');putR(lab(2),'OUTBOUND ','w');
    const c=x=>x==null?'---.-°':x.toFixed(1).padStart(5,'0')+'°',d=x=>x==null?'---.-':x.toFixed(1);put(row(2),0,c(p.inC),'c');putR(row(2),c(p.outC),'c');put(lab(3),1,'DIST','w');putR(lab(3),'DIST ','w');put(row(3),0,d(p.inD),'c');putR(row(3),d(p.outD),'c');
    const ok=(p.inC!=null&&p.inD)||(p.outC!=null&&p.outD);if(p.ex)putR(row(6),'DELETE>','w');else{put(row(6),0,'<CLEAR','w');if(ok)putR(row(6),'ACTIVATE>','w')}},
  lsk(s,i){const p=F.pp;const sp=F.sp.trim();const k=s+i;const sv=()=>{const used=[];Object.values(F.pat||{}).forEach(q=>{if(q.rad){if(q.rad.inId)used.push(q.rad.inId);if(q.rad.outId)used.push(q.rad.outId)}});const nx=()=>{let n=1;while(used.includes('*PBD'+String(n).padStart(2,'0'))||NAV.F['*PBD'+String(n).padStart(2,'0')])n++;const id='*PBD'+String(n).padStart(2,'0');used.push(id);return id};
      if(p.inC!=null&&p.inD&&!p.inId)p.inId=nx();if(p.outC!=null&&p.outD&&!p.outId)p.outId=nx();return {inC:p.inC,inD:p.inD,outC:p.outC,outD:p.outD,inId:p.inC!=null?p.inId:null,outId:p.outC!=null?p.outId:null}};
    if(k==='L6'&&!p.ex){F.pp=null;return go('FPL',0)}if(k==='R6'){if(p.ex)keepAct(()=>{delete F.pat[p.id].rad});else{if(!((p.inC!=null&&p.inD)||(p.outC!=null&&p.outD)))return;patSave('rad',sv())}F.pp=null;return go('FPL',0)}
    if(!sp)return;const del=sp==='*DELETE*';const v=+sp;const key={L2:'inC',R2:'outC',L3:'inD',R3:'outD'}[k];if(!key)return msg('INVALID ENTRY');
    if(del)p[key]=null;else if(/C$/.test(key)){if(!(v>=0&&v<=360))return msg('INVALID ENTRY');p[key]=v%360}else{if(!(v>0&&v<=99.9))return msg('INVALID ENTRY');p[key]=v}
    if(p.ex)patSave('rad',sv());F.sp='';draw()}};
PAGES.PCDR={draw(){const p=F.pp;const L=legs();const l=L[p.i]||{};const nx=L.slice(p.i+1).find(q=>q.pos&&!q.tmp);const vv=mv(activePlan());const inb=l.pos&&nx?magOf(crs(l.pos,nx.pos),vv):null;
    title('PROCEDURE TURN');put(lab(1),1,'PT FIX BOUNDARY DIST','w');put(row(1),0,p.id,'w');putR(row(1),'10.0NM','c');
    put(lab(2),1,'PT ANG(CRS)  OUTBD TIME','w');const oc=inb==null?null:(inb+180+(p.dir==='L'?-p.ang:p.ang)+360)%360;put(row(2),0,p.dir+p.ang+'°('+(oc==null?'---':d3(oc))+'°)','c');putR(row(2),(ptDist(p)/ptSpd()*60).toFixed(1)+'MIN',p.time!=null?'c':'w');
    put(lab(3),1,'INBD CRS     OUTBD DIST','w');put(row(3),0,inb==null?'---°':cT(inb),'c');putR(row(3),ptDist(p).toFixed(1)+'NM',p.time==null?'c':'w');
    if(p.ex)putR(row(6),'DELETE>','w');else{put(row(6),0,'<CLEAR','w');putR(row(6),'ACTIVATE>','w')}},
  lsk(s,i){const p=F.pp;const sp=F.sp.trim().toUpperCase();const k=s+i;const sv=()=>({ang:p.ang,dir:p.dir,time:p.time,dist:p.dist});
    if(k==='L6'&&!p.ex){F.pp=null;return go('FPL',0)}if(k==='R6'){if(p.ex)keepAct(()=>{delete F.pat[p.id].pt});else patSave('pt',sv());F.pp=null;return go('FPL',0)}
    if(!sp)return;let m;
    if(k==='L2'&&(m=sp.match(/^([LR])?(\d{2})$/))){const a=+m[2];if(a<20||a>90)return msg('INVALID ENTRY');p.ang=a;if(m[1])p.dir=m[1]}
    else if(k==='R2'&&+sp>0&&+sp<=5){p.time=+sp;p.dist=null}else if(k==='R3'&&+sp>0&&+sp<=20){p.dist=+sp;p.time=null}else return msg('INVALID ENTRY');
    if(p.ex)patSave('pt',sv());F.sp='';draw()}};
PAGES.PREVW={draw(){const o=patList();pages(Math.max(1,Math.ceil(o.length/5)));title('PATTERN REVIEW',F.pg,F._pages);F._o={};
    for(let k=0;k<5;k++){const q=o[F.pg*5+k];if(!q)break;put(row(k+1),0,'<'+q.t,'w');putR(row(k+1),q.id,'g');F._o[k+1]=q}put(row(6),0,'<PATTERNS','w')},
  lsk(s,i){if(i===6&&s==='L')return go('PATT');const q=F._o[i];if(!q)return;const L=legs();const k=L.findIndex(l=>l.id===q.id&&!l.tmp);if(k<0)return msg('NOT IN FLT PLAN');
    if(q.t==='HOLD')return holdOpen(q.id,k);if(q.t==='FLYOVER'||q.t==='SUSPEND')return msg(q.t+' '+q.id);if(q.t==='SEARCH'){const o=F.pat[q.id].srch;X.sr=Object.assign({id:q.id},o);return go('SRCHD')}patSel({ORBIT:'*ORBIT*',RADIAL:'*RADIAL*','PCDR TURN':'*PCDR TURN*'}[q.t],L[k],k)}};
// 自機の誘導（標準旋回で曲がり、fly-by は手前から旋回を始め、flyover は真上を通ってから曲がる）
// LATERAL OFFSET（マニュアル 10-6・10-7）：航空路の区間だけを左右に平行移動して飛ぶ。
//  SID・STAR・進入・パターン中、出発地 10NM・目的地 25NM 以内では入れられない。90° を超える変針・手順の手前で OFFSET CANCEL NEXT WPT を出して自動で消える。
// 航路の区間か（オフセット・MOT を入れられる区間）。TO が STAR・進入の最初の fix でも、そこへ向かう区間は手順の外（マニュアル 10-7「手順を飛んでいる間は不可」）
function legOfs(L,i){const l=L[i],p=L[i-1];if(!l||!l.pos||!p)return false;if(l.tmp&&l.tmp!=='pin')return false;if(l.seg==='ENR'||l.seg==='DEST'||l.seg==='ALTN')return true;
  if(l.seg==='STAR')return p.seg!=='STAR';if(l.seg==='APP')return !/^(STAR|APP)$/.test(p.seg);return false}
function ofsNM(){if(!F.ofs)return 0;const v=parseFloat(F.ofs.slice(1));return F.ofs[0]==='L'?-v:v}
function ofsAllowed(){const L=legs();const a=L[F.act];if(!a||!legOfs(L,F.act)||F.hs||F.os||F.susp||F.mot||F.polar)return false;const pl=activePlan();const A=ap(pl.route.dep),B=ap(pl.route.dst);
  if(F.pos&&A&&A.p&&gc(F.pos,A.p)<10)return false;if(F.pos&&B&&B.p&&gc(F.pos,B.p)<25)return false;return true}
function ofsLegs(L){const d=ofsNM();if(!d)return L;return L.map((l,i)=>{const ai=legOfs(L,i),an=legOfs(L,i+1);if(!l.pos||!(ai||an))return l;const p=ai&&L[i-1]&&L[i-1].pos,n=an&&L[i+1]&&L[i+1].pos;
    const cin=p?crs(p,l.pos):(n?crs(l.pos,n):0),cout=n?crs(l.pos,n):cin;let h=((cout-cin+540)%360)-180;const bis=(cin+h/2+360)%360;const k=Math.max(0.5,Math.cos(h/2*Math.PI/180));
    return Object.assign({},l,{pos:dest(l.pos,(bis+(d>0?90:-90)+360)%360,Math.abs(d)/k)})})}
// 次の waypoint で offset が消えるか（手順へ入る・90° を超える変針・パターン）
function ofsEnds(L,i){const l=L[i],n=L[i+1],p=L[i-1];if(!l||!n||!legOfs(L,i+1))return true;if(F.pat[l.id]||F.holds[l.id])return true;if(p&&p.pos&&l.pos&&n.pos){const h=Math.abs(((crs(l.pos,n.pos)-crs(p.pos,l.pos))+540)%360-180);if(h>90)return true}return false}
function guide(st,L,gs,dt){const to=L[st.act];if(!to||!to.pos)return 'end';if(to.arc&&!(st.from&&F.dto&&F.dto.i===st.act))return arcGuide(st,to,L[st.act+1],gs,dt);const from=st.from||(L[st.act-1]&&L[st.act-1].pos)||st.pos;
  const lc=crs(from,to.pos);const df=gc(from,st.pos),bf=crs(from,st.pos);const RAD=Math.PI/180;const xtk=df*Math.sin((bf-lc)*RAD),along=df*Math.cos((bf-lc)*RAD);const len=gc(from,to.pos);
  const des=(lc-Math.max(-45,Math.min(45,xtk*35))+360)%360;let diff=((des-st.hdg+540)%360)-180;if(to.turn&&!st.td){if(Math.abs(diff)<15)st.td=true;else if(to.turn==='L'&&diff>0)diff-=360;else if(to.turn==='R'&&diff<0)diff+=360}const mx=turnRate(to,gs)*dt;st.hdg=(st.hdg+Math.max(-mx,Math.min(mx,diff))+360)%360;
  st.pos=dest(st.pos,st.hdg,gs*dt/3600);const d=gc(st.pos,to.pos);const nx=L[st.act+1];
  if(isFO(L,st.act)||!nx||!nx.pos){if(d<0.08||along>=len)return 'seq';return ''}
  const c2=crs(to.pos,nx.pos);const dl=Math.abs(((c2-lc+540)%360)-180);const r=gs*57.2958/(3600*turnRate(nx,gs));const lead=Math.max(0.08,Math.min(r*Math.tan(Math.min(dl,150)*RAD/2),len*0.5,gc(to.pos,nx.pos)*0.5));
  if(d<=lead||along>=len)return 'seq';return ''}
function genPath(L,pos,hdg,act,from){const gs=Math.max(60,gsNow()||120);const st={pos:pos.slice(),hdg,act,from};const pts=[pos.slice()];const seq=[];const ds=0.1;const dt=ds/gs*3600;let n=0,ln=0;
  while(st.act<L.length&&n++<12000){const l=L[st.act];if(!l||!l.pos){seq[st.act]=pts.length-1;st.act++;st.from=null;ln=0;continue}
    const r=guide(st,L,gs,dt);pts.push(st.pos.slice());ln++;const lim=((l.d||gc(pos,l.pos))*2+8)/ds;
    if(r==='seq'||r==='end'||ln>lim){seq[st.act]=pts.length-1;st.act++;st.from=null;st.td=false;ln=0}}
  return {pts,seq}}
const SPC=new WeakMap();
function staticPath(L){if(!L.length||!L[0].pos)return null;const k=Math.round(gsNow())+'|'+JSON.stringify(F.pat)+JSON.stringify(F.holds);const c=SPC.get(L);if(c&&c.k===k)return c.p;
  const n=L.findIndex((l,i)=>i>0&&l.pos);if(n<0)return null;const o0=L[0];const rw0=o0.ap&&/^RW/.test(o0.id)?rwyOf(o0.ap,o0.id.slice(2)):null;const p=genPath(L,L[0].pos,rw0?rw0.b:crs(L[0].pos,L[n].pos),1,null);SPC.set(L,{k,p});return p}
function predPath(L){if(!flying()||!F.pos){return staticPath(L)}const to=L[F.act];if(!to||!to.pos)return null;
  if(F.hs){const f=L[F.hs.i];return genPath(L,f.pos,F.hdgT||0,F.hs.i+1,null)}if(F.os){const f=L[F.os.i];return genPath(L,f.pos,F.hdgT||0,F.os.i+1,null)}
  return genPath(L,F.pos,F.hdgT!=null?F.hdgT:crs(F.pos,to.pos),F.act,F.dto&&F.dto.i===F.act?F.dto.from:null)}
function missIdx(L,pp){if(F.missAct)return pp.pts.length-1;const mi=L.findIndex(l=>l.seg==='MISS');if(mi<1)return pp.pts.length-1;const k=pp.seq[mi-1];return k!=null?k:pp.pts.length-1}
function pathD(pts,P,a,b){let d='';for(let i=a;i<=b&&i<pts.length;i++){const q=P(pts[i]);d+=(d?'L':'M')+q[0].toFixed(1)+','+q[1].toFixed(1)}return d}
// 待機・周回の形
function patShapes(A,P,cls,clsOn){let s='';const pt=q=>q[0].toFixed(1)+','+q[1].toFixed(1);
  A.forEach((l,i)=>{if(!l.pos||l.tmp)return;const G=holdOf(A,i);if(G){let e='';for(let q=0;q<=60;q++)e+=(q?'L':'M')+pt(P(G.P(G.per*q/60)));s+=`<path d="${e}Z" class="${F.hs&&F.hs.i===i?clsOn:cls}"/>`}
    const ob=F.pat[l.id]&&F.pat[l.id].orbit;if(ob){let e='';for(let q=0;q<=72;q++)e+=(q?'L':'M')+pt(P(dest(l.pos,q*5,ob.r)));const on=F.os&&F.os.i===i;s+=`<path d="${e}Z" class="${on?clsOn:cls}"/>`;
      const sg=ob.dir==='CW'?1:-1;[45,165,285].forEach(a=>{const p0=P(dest(l.pos,a,ob.r)),p1=P(dest(l.pos,a+sg*6,ob.r));const ang=Math.atan2(p1[1]-p0[1],p1[0]-p0[0]);const h=8;
        s+=`<path d="M${(p1[0]-h*Math.cos(ang-0.5)).toFixed(1)},${(p1[1]-h*Math.sin(ang-0.5)).toFixed(1)}L${p1[0].toFixed(1)},${p1[1].toFixed(1)}L${(p1[0]-h*Math.cos(ang+0.5)).toFixed(1)},${(p1[1]-h*Math.sin(ang+0.5)).toFixed(1)}" class="${on?clsOn:cls}"/>`})}});
  return s}

/* ---------- PATTERNS／HOLDING PATTERN（マニュアル 6-112〜6-124） ---------- */
PAGES.PATT={draw(){title('PATTERNS');put(row(1),0,'<HOLD');putR(row(1),'PCDR TURN>');put(row(2),0,'<FLYOVER');if(CFG().spm){putR(row(2),'ORBIT>');put(row(3),0,'<RADIAL')}putR(row(3),'SEARCH>');put(row(4),0,'<SUSPEND');put(row(6),0,'<REVIEW')},
  lsk(s,i){if(s==='L'&&i===1){F.sp='*HOLD*';F.dirMode=false;go('FPL',0);return}
    if(s==='L'&&i===6){if(!patList().length)return msg('NO PATTERNS');return go('PREVW',0)}
    if(s==='L'&&i===2){F.sp='*FLYOVER*';go('FPL',0);return}if(CFG().spm&&s==='R'&&i===2){F.sp='*ORBIT*';go('FPL',0);return}if(CFG().spm&&s==='L'&&i===3){F.sp='*RADIAL*';go('FPL',0);return}if(s==='R'&&i===1){F.sp='*PCDR TURN*';go('FPL',0);return}
    if(s==='R'&&i===3){F.sp='*SEARCH*';go('FPL',0);return}if(s==='L'&&i===4){F.sp='*SUSPEND*';go('FPL',0);return}}};
const QUAD=['N','NE','E','SE','S','SW','W','NW'];
function holdOpen(id,i,ppos){const L=legs();const ex=F.holds[id];
  const inb=ex?ex.crs:(L[i]&&L[i].crs!=null?Math.round(L[i].crs):(L[i+1]&&L[i+1].crs!=null?Math.round(L[i+1].crs):360));
  F.hp=Object.assign({id:ppos?'*PPOS':id,fix:id,i,crs:inb,dir:'R',time:1.0,dist:null,spd:null,exists:!!ex},ex?clone(ex):{});F.sp='';go('HOLD')}
function holdDist(h){return h.dist!=null?h.dist:(h.time||1)*90/60}
function holdEntry(h){const L=legs();const v=mv(activePlan());const l=L[h.i];let tr=null;
  if(F.pos&&l&&l.pos&&gc(F.pos,l.pos)>0.3)tr=magOf(crs(F.pos,l.pos),v);else if(l&&l.crs!=null)tr=l.crs;if(tr==null)return 'DIRECT';
  const from=(tr+180)%360;let rel=h.dir==='R'?(from-h.crs+360)%360:(h.crs-from+360)%360;
  return rel<70?'TEARDROP':rel<=250?'DIRECT':'PARALLEL'}
PAGES.HOLD={draw(){const h=F.hp;if(!h){go('FPL');return}title('HOLDING PATTERN');
    put(lab(1),1,'HOLD FIX','w');put(row(1),0,h.id,'w');putR(lab(1),'SPEED ','w');putR(row(1),String(h.spd||90),h.spd?'c':'w');
    put(lab(2),1,'QUAD  ENTRY','w');put(row(2),0,pad(QUAD[Math.round(((h.crs+180)%360)/45)%8],3),'c');put(row(2),5,holdEntry(h),'g');putR(lab(2),'LEG TIME ','w');putR(row(2),(h.dist!=null?(h.dist/90*60):h.time).toFixed(1)+'MIN','c');
    put(lab(3),1,'INBD CRS/DIR','w');put(row(3),0,d3(h.crs)+'°/'+h.dir+' TURN','c');putR(lab(3),'LEG DIST ','w');putR(row(3),holdDist(h).toFixed(1)+'NM','c');
    if(h.exists)putR(row(6),'DELETE>','w');else{put(row(6),0,'<CLEAR','w');putR(row(6),'ACTIVATE>','w')}},
  lsk(s,i){const h=F.hp;const sp=F.sp.trim().toUpperCase();const k=s+i;const upd=()=>{if(h.exists){F.holds[h.fix]=hRec(h);saveF()}F.sp='';draw()};
    if(k==='L6'&&!h.exists){F.hp=null;F.sp='';go('FPL');return}
    if(k==='R6'){if(h.exists){delete F.holds[h.fix];if(F.hs&&legs()[F.hs.i]&&legs()[F.hs.i].id===h.fix)F.hs=null}else F.holds[h.fix]=hRec(h);saveF();F.hp=null;go('FPL');return}
    if(!sp)return;
    try{if(k==='R1'){if(sp==='*DELETE*')h.spd=null;else{const v=+sp;if(!(v>=40&&v<=200))throw 0;h.spd=v}}
      else if(k==='R2'){const v=+sp;if(!(v>0&&v<=10))throw 0;h.time=v;h.dist=null}
      else if(k==='R3'){const v=+sp;if(!(v>0&&v<=30))throw 0;h.dist=v}
      else if(k==='L2'){const q=QUAD.indexOf(sp);if(q<0)throw 0;h.crs=(q*45+180)%360}
      else if(k==='L3'){const m=sp.match(/^(\d{1,3})?(?:\/([LR]))?$/);if(!m||(!m[1]&&!m[2]))throw 0;if(m[1]){const c=+m[1];if(c>360)throw 0;h.crs=c%360}if(m[2])h.dir=m[2]}
      else throw 0;upd()}catch(e){msg('INVALID ENTRY')}}};
const hRec=h=>({crs:h.crs,dir:h.dir,time:h.time,dist:h.dist,spd:h.spd});
// 待機経路の形（自機の模擬飛行と地図で使う）
function holdGeo(fixP,inbMag,dir,legNm,spd,v){const th=(inbMag+v)*Math.PI/180;const r=(spd||90)/(60*Math.PI);const L=legNm;
  const u=[Math.sin(th),Math.cos(th)];const sd=dir==='L'?-1:1;const n=[sd*Math.cos(th),-sd*Math.sin(th)];
  const P=s=>{const per=2*Math.PI*r+2*L;s=((s%per)+per)%per;let x,y;
    if(s<Math.PI*r){const a=s/r;x=n[0]*r-n[0]*r*Math.cos(a)+u[0]*r*Math.sin(a);y=n[1]*r-n[1]*r*Math.cos(a)+u[1]*r*Math.sin(a)}
    else if(s<Math.PI*r+L){const t=s-Math.PI*r;x=2*r*n[0]-u[0]*t;y=2*r*n[1]-u[1]*t}
    else if(s<2*Math.PI*r+L){const a=(s-Math.PI*r-L)/r;const c=[r*n[0]-L*u[0],r*n[1]-L*u[1]];x=c[0]+r*(n[0]*Math.cos(a)-u[0]*Math.sin(a));y=c[1]+r*(n[1]*Math.cos(a)-u[1]*Math.sin(a))}
    else{const t=s-2*Math.PI*r-L;x=-L*u[0]+u[0]*t;y=-L*u[1]+u[1]*t}
    return [fixP[0]+y/60,fixP[1]+x/(60*Math.cos(fixP[0]*Math.PI/180))]};
  return {P,per:2*Math.PI*r+2*L}}
function holdOf(L,i){const l=L[i];const h=l&&F.holds[l.id];if(!h||!l.pos)return null;return holdGeo(l.pos,h.crs,h.dir,holdDist(h),h.spd,mv(activePlan()))}

/* ---------- DEPARTURE（マニュアル 4-24〜4-28） ---------- */
function openDep(){const pl=activePlan();if(!pl.route.dep)return msg('NO ORIGIN');F.mod=activePlan();go('DSURF')}
function twoCol(opts,sel,startRow,per,sl){const half=per/2;for(let k=0;k<per;k++){const o=opts[F.pg*per+k];if(!o)break;const side=k<half?'L':'R';const ln=startRow+(k%half);
  const t=pad(o.t,10).trimEnd();const on=o.v===sel;const cl=o.cop?'d':on?'g':'w';if(side==='L')put(row(ln),0,'<'+t,cl);else putR(row(ln),t+'>',cl);sl[side+ln]=o;if(o.sub!=null){if(side==='L')put(lab(ln+1),1,o.sub,on?'g':'w');else putR(lab(ln+1),o.sub+' ',on?'g':'w')}}}
PAGES.DSURF={draw(){const pl=plan(),A=ap(pl.route.dep);const rw=(A&&A.rw||[]).map(r=>({t:r.id,v:r.id}));const per=4;pages(Math.max(1,Math.ceil(rw.length/per)));
    title('DEPARTURE SURFACES',F.pg,F._pages);put(row(1),0,pl.route.dep,'w');put(lab(2),1,'RUNWAY','w');putR(lab(2),'HELIPAD ','w');F._o={};
    for(let k=0;k<per;k++){const o=rw[F.pg*per+k];if(!o)break;put(row(k+2),0,'<'+o.t,o.v===pl.proc.drw?'g':'w');F._o['L'+(k+2)]=o}},
  lsk(s,i){const o=F._o[s+i];if(!o)return;Object.assign(pend().proc,{drw:o.v,drwManual:1,sid:'',sidE:0,sidT:-1});go('SIDS')}};
function sidOpts(pl){const A=ap(pl.route.dep);const P=pl.proc;return (A&&A.sid||[]).filter(x=>!P.drw||(x[2]||[]).some(e=>!e[5]&&(e[0]||[]).some(r=>r.slice(0,2)===P.drw.slice(0,2)))||!(x[2]||[]).some(e=>!e[5])).map(x=>({t:x[0].replace(/-RNAV$/,'').replace(/^COPTER /,'H-'),v:x[0],cop:isCop(x[0])}))}
PAGES.SIDS={draw(){const pl=plan();const o=sidOpts(pl);pages(Math.max(1,Math.ceil(o.length/8)));title('SIDs',F.pg,F._pages);
    put(row(1),1,pl.route.dep+' RW'+(pl.proc.drw||'--'),'w');F._o={};twoCol(o,pl.proc.sid,2,8,F._o);if(!o.length)put(row(2),1,'NONE','w');putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){if(s==='R'&&i===6)return activate();const o=F._o[s+i];if(!o)return;Object.assign(pend().proc,{sid:o.v,sidE:0,sidT:-1});
    const E=entriesFor(ap(plan().route.dep).sid,o.v);go(E.tr.length?'DTRANS':'DPROC')}};
PAGES.DTRANS={draw(){const pl=plan();const E=entriesFor(ap(pl.route.dep).sid,pl.proc.sid);const o=E.tr.map((e,k)=>({t:e[10]||e[1][e[1].length-1],v:k}));
    pages(Math.max(1,Math.ceil(o.length/8)));title('DEPARTURE TRANS',F.pg,F._pages);put(row(1),1,pad(pl.route.dep+' RW'+pl.proc.drw+' '+pl.proc.sid.replace(/-RNAV$/,''),22),'w');F._o={};twoCol(o,pl.proc.sidT,2,8,F._o);
    put(row(6),0,'<REVIEW','w');putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){if(i===6)return s==='L'?review('DTRANS'):activate();const o=F._o[s+i];if(!o)return;pend().proc.sidT=o.v;go('DPROC')}};
function procName(pl,which){const P=pl.proc;if(which==='dep'){const A=ap(pl.route.dep);let t='';if(P.sid){t=P.sid.replace(/-RNAV$/,'').replace(/^COPTER /,'H-');const E=entriesFor(A.sid,P.sid);const tr=E.tr[P.sidT];if(tr)t+='.'+(tr[10]||tr[1][tr[1].length-1])}return pl.route.dep+' RW'+(P.drw||'--')+' '+t}
  return ''}
PAGES.DPROC={draw(){title('PROCEDURE');put(row(1),1,pad(procName(plan(),'dep'),23),'w');put(row(6),0,'<REVIEW','w');putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){if(i===6)return s==='L'?review('DPROC'):activate()}};
function activate(){if(!F.mod)return go('FPL',0);commit(F.mod);F.sp='';go('FPL',0)}
function review(from){F.back=from;go('REVIEW',0)}
PAGES.REVIEW={draw(){const pl=plan();const L=legsOf(pl);const it=L.map((l,i)=>({l,i})).filter(o=>o.l.seg!=='MISS');pages(Math.max(1,Math.ceil(it.length/5)));title('REVIEW',F.pg,F._pages);
    for(let k=0;k<5;k++){const o=it[F.pg*5+k];if(!o)break;const l=o.l;if(l.crs!=null&&o.i>0)put(lab(k+1),1,d3(l.crs)+'° '+nm(l.d)+'NM','g');put(row(k+1),0,pad(l.id,10),/SID|STAR|APP/.test(l.seg)?'c':'w');if(l.alt)putR(row(k+1),'---/'+l.alt,'c')}
    put(row(6),0,'<RETURN','w');putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){if(i===6){if(s==='L')go(F.back||'FPL');else activate()}}};

/* ---------- ARRIVAL（マニュアル 4-41〜4-47） ---------- */
function openArr(){const pl=activePlan();if(!pl.route.dst)return msg('NO DEST');F.mod=activePlan();F.arrSurf='';go('ARR')}
const arrRw=pl=>{const A=ap(pl.route.dst);const x=(A&&A.iac||[]).find(q=>q.n===pl.proc.app);return x?x.rw:F.arrSurf};

// LPV の MSAS チャンネルと FAS DATA BLOCK（AIP の進入チャートから。tools/aip/fas_extract.py → fas_embed.py）
/*FASD-BEGIN*/const FASD={"RJCC":{"RNPRWY01L@20260611":{"chart":"RNP RWY01L","eff":"20260611","ch":"90828","rpi":"M01A","rwy":"01L","gpa":"03.00","tch":"00016.7","cw":"105.00","ltpLat":"424541.8580N","ltpLon":"1414134.1515E","fpapLat":"424718.2815N","fpapLon":"1414117.1740E","hal":"40.0","val":"50.0","crc":"279AA5E9","ellh":"+00486","orth":"18.8"},"RNPRWY01L":{"chart":"RNP RWY01L","eff":"20260611","ch":"90828","rpi":"M01A","rwy":"01L","gpa":"03.00","tch":"00016.7","cw":"105.00","ltpLat":"424541.8580N","ltpLon":"1414134.1515E","fpapLat":"424718.2815N","fpapLon":"1414117.1740E","hal":"40.0","val":"50.0","crc":"279AA5E9","ellh":"+00486","orth":"18.8"},"RNPRWY01R@20260611":{"chart":"RNP RWY01R","eff":"20260611","ch":"94607","rpi":"M01B","rwy":"01R","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"424543.1150N","ltpLon":"1414147.2335E","fpapLat":"424719.5300N","fpapLon":"1414130.2660E","hal":"40.0","val":"50.0","crc":"EE87F86B","ellh":"+00468","orth":"17.0"},"RNPRWY01R":{"chart":"RNP RWY01R","eff":"20260611","ch":"94607","rpi":"M01B","rwy":"01R","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"424543.1150N","ltpLon":"1414147.2335E","fpapLat":"424719.5300N","fpapLon":"1414130.2660E","hal":"40.0","val":"50.0","crc":"EE87F86B","ellh":"+00468","orth":"17.0"},"RNPRWY19L@20260611":{"chart":"RNP RWY19L","eff":"20260611","ch":"55391","rpi":"M19A","rwy":"19L","gpa":"03.00","tch":"00016.4","cw":"105.00","ltpLat":"424719.5300N","ltpLon":"1414130.2660E","fpapLat":"424543.1150N","fpapLon":"1414147.2335E","hal":"40.0","val":"50.0","crc":"196B9F7A","ellh":"+00532","orth":"23.2"},"RNPRWY19L":{"chart":"RNP RWY19L","eff":"20260611","ch":"55391","rpi":"M19A","rwy":"19L","gpa":"03.00","tch":"00016.4","cw":"105.00","ltpLat":"424719.5300N","ltpLon":"1414130.2660E","fpapLat":"424543.1150N","fpapLon":"1414147.2335E","hal":"40.0","val":"50.0","crc":"196B9F7A","ellh":"+00532","orth":"23.2"},"RNPRWY19R@20260611":{"chart":"RNP RWY19R","eff":"20260611","ch":"70050","rpi":"M19B","rwy":"19R","gpa":"03.00","tch":"00016.4","cw":"105.00","ltpLat":"424718.2815N","ltpLon":"1414117.1740E","fpapLat":"424541.8580N","fpapLon":"1414134.1515E","hal":"40.0","val":"50.0","crc":"6C2D4197","ellh":"+00547","orth":"24.7"},"RNPRWY19R":{"chart":"RNP RWY19R","eff":"20260611","ch":"70050","rpi":"M19B","rwy":"19R","gpa":"03.00","tch":"00016.4","cw":"105.00","ltpLat":"424718.2815N","ltpLon":"1414117.1740E","fpapLat":"424541.8580N","fpapLon":"1414134.1515E","hal":"40.0","val":"50.0","crc":"6C2D4197","ellh":"+00547","orth":"24.7"}},"RJCH":{"RNPZRWY12@20250220":{"chart":"RNP Z RWY12","eff":"20250220","ch":"83680","rpi":"M12A","rwy":"12","route":"Z","gpa":"03.00","tch":"00015.5","cw":"105.00","ltpLat":"414627.5895N","ltpLon":"1404817.5995E","fpapLat":"414557.5735N","fpapLon":"1405021.1555E","hal":"40.0","val":"50.0","crc":"69B323C3","ellh":"+00625","orth":"28.1"},"RNPZRWY12":{"chart":"RNP Z RWY12","eff":"20250220","ch":"83680","rpi":"M12A","rwy":"12","route":"Z","gpa":"03.00","tch":"00015.5","cw":"105.00","ltpLat":"414627.5895N","ltpLon":"1404817.5995E","fpapLat":"414557.5735N","fpapLon":"1405021.1555E","hal":"40.0","val":"50.0","crc":"69B323C3","ellh":"+00625","orth":"28.1"},"RNPZRWY30@20250220":{"chart":"RNP Z RWY30","eff":"20250220","ch":"53127","rpi":"M30A","rwy":"30","route":"Z","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"414600.5615N","ltpLon":"1405022.5820E","fpapLat":"414636.9835N","fpapLon":"1404822.0795E","hal":"40.0","val":"50.0","crc":"5F964DC7","ellh":"+00803","orth":"46.0"},"RNPZRWY30":{"chart":"RNP Z RWY30","eff":"20250220","ch":"53127","rpi":"M30A","rwy":"30","route":"Z","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"414600.5615N","ltpLon":"1405022.5820E","fpapLat":"414636.9835N","fpapLon":"1404822.0795E","hal":"40.0","val":"50.0","crc":"5F964DC7","ellh":"+00803","orth":"46.0"}},"RJCK":{"RNPRWY35@20250417":{"chart":"RNP RWY35","eff":"20250417","ch":"46963","rpi":"M35A","rwy":"35","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430149.6680N","ltpLon":"1441154.5465E","fpapLat":"430305.2840N","fpapLon":"1441114.8770E","hal":"40.0","val":"50.0","crc":"F9C3454C","ellh":"+01179","orth":"88.1"},"RNPRWY35":{"chart":"RNP RWY35","eff":"20261224","ch":"46963","rpi":"M35A","rwy":"35","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430149.6680N","ltpLon":"1441154.5465E","fpapLat":"430305.2840N","fpapLon":"1441114.8770E","hal":"40.0","val":"50.0","crc":"F9C3454C","ellh":"+01179","orth":"88.1"},"RNPXRWY17@20250417":{"chart":"RNP X RWY17","eff":"20250417","ch":"76251","rpi":"M17A","rwy":"17","route":"X","gpa":"03.00","tch":"00016.7","cw":"105.00","ltpLat":"430305.2840N","ltpLon":"1441114.8770E","fpapLat":"430149.6680N","fpapLon":"1441154.5465E","hal":"40.0","val":"50.0","crc":"A0B919FD","ellh":"+01279","orth":"98.0"},"RNPXRWY17":{"chart":"RNP X RWY17","eff":"20261224","ch":"76251","rpi":"M17A","rwy":"17","route":"X","gpa":"03.00","tch":"00016.7","cw":"105.00","ltpLat":"430305.2840N","ltpLon":"1441114.8770E","fpapLat":"430149.6680N","fpapLon":"1441154.5465E","hal":"40.0","val":"50.0","crc":"A0B919FD","ellh":"+01279","orth":"98.0"},"RNPRWY35@20261224":{"chart":"RNP RWY35","eff":"20261224","ch":"46963","rpi":"M35A","rwy":"35","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430149.6680N","ltpLon":"1441154.5465E","fpapLat":"430305.2840N","fpapLon":"1441114.8770E","hal":"40.0","val":"50.0","crc":"F9C3454C","ellh":"+01179","orth":"88.1"},"RNPXRWY17@20261224":{"chart":"RNP X RWY17","eff":"20261224","ch":"76251","rpi":"M17A","rwy":"17","route":"X","gpa":"03.00","tch":"00016.7","cw":"105.00","ltpLat":"430305.2840N","ltpLon":"1441114.8770E","fpapLat":"430149.6680N","fpapLon":"1441154.5465E","hal":"40.0","val":"50.0","crc":"A0B919FD","ellh":"+01279","orth":"98.0"}},"RJCM":{"RNPRWY36@20260219":{"chart":"RNP RWY36","eff":"20260219","ch":"81751","rpi":"M36A","rwy":"36","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"435209.8350N","ltpLon":"1440955.7670E","fpapLat":"435330.4920N","fpapLon":"1440945.3395E","hal":"40.0","val":"50.0","crc":"28C6AB24","ellh":"+00719","orth":"41.1"},"RNPRWY36":{"chart":"RNP RWY36","eff":"20260219","ch":"81751","rpi":"M36A","rwy":"36","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"435209.8350N","ltpLon":"1440955.7670E","fpapLat":"435330.4920N","fpapLon":"1440945.3395E","hal":"40.0","val":"50.0","crc":"28C6AB24","ellh":"+00719","orth":"41.1"},"RNPZRWY18@20240418":{"chart":"RNP Z RWY18","eff":"20240418","ch":"83687","rpi":"M18A","rwy":"18","route":"Z","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"435330.4920N","ltpLon":"1440945.3395E","fpapLat":"435209.8350N","fpapLon":"1440955.7670E","hal":"40.0","val":"50.0","crc":"257C1F8B","ellh":"+00618","orth":"31.0"},"RNPZRWY18":{"chart":"RNP Z RWY18","eff":"20240418","ch":"83687","rpi":"M18A","rwy":"18","route":"Z","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"435330.4920N","ltpLon":"1440945.3395E","fpapLat":"435209.8350N","fpapLon":"1440955.7670E","hal":"40.0","val":"50.0","crc":"257C1F8B","ellh":"+00618","orth":"31.0"}},"RJCN":{"RNPRWY08@20260319":{"chart":"RNP RWY08","eff":"20260319","ch":"59564","rpi":"M08A","rwy":"08","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"433428.1900N","ltpLon":"1445653.0495E","fpapLat":"433449.2600N","fpapLon":"1445817.3505E","hal":"40.0","val":"50.0","crc":"71C61926","ellh":"+01021","orth":"70.6"},"RNPRWY08":{"chart":"RNP RWY08","eff":"20260319","ch":"59564","rpi":"M08A","rwy":"08","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"433428.1900N","ltpLon":"1445653.0495E","fpapLat":"433449.2600N","fpapLon":"1445817.3505E","hal":"40.0","val":"50.0","crc":"71C61926","ellh":"+01021","orth":"70.6"},"RNPWRWY26LPVONLY@20260319":{"chart":"RNP W RWY26(LPV only)","eff":"20260319","ch":"89641","rpi":"M26A","rwy":"26","route":"W","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"433449.2600N","ltpLon":"1445817.3505E","fpapLat":"433428.1900N","fpapLon":"1445653.0495E","hal":"40.0","val":"50.0","crc":"CFA59FBD","ellh":"+00954","orth":"63.9"},"RNPWRWY26LPVONLY":{"chart":"RNP W RWY26(LPV only)","eff":"20260319","ch":"89641","rpi":"M26A","rwy":"26","route":"W","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"433449.2600N","ltpLon":"1445817.3505E","fpapLat":"433428.1900N","fpapLon":"1445653.0495E","hal":"40.0","val":"50.0","crc":"CFA59FBD","ellh":"+00954","orth":"63.9"}},"RJCO":{"RNPRWY14@20260319":{"chart":"RNP RWY14","eff":"20260319","ch":"75888","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430719.8510N","ltpLon":"1412229.1365E","fpapLat":"430641.1115N","fpapLon":"1412322.2875E","hal":"40.0","val":"50.0","crc":"CED803AB","ellh":"+00374","orth":"5.7"},"RNPRWY14":{"chart":"RNP RWY14","eff":"20260319","ch":"75888","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430719.8510N","ltpLon":"1412229.1365E","fpapLat":"430641.1115N","fpapLon":"1412322.2875E","hal":"40.0","val":"50.0","crc":"CED803AB","ellh":"+00374","orth":"5.7"},"RNPRWY32@20260319":{"chart":"RNP RWY32","eff":"20260319","ch":"66537","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430645.5665N","ltpLon":"1412316.1770E","fpapLat":"430724.3050N","fpapLon":"1412223.0240E","hal":"40.00","val":"50.00","crc":"56210C49","ellh":"+00394","orth":"7.7"},"RNPRWY32":{"chart":"RNP RWY32","eff":"20260319","ch":"66537","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"430645.5665N","ltpLon":"1412316.1770E","fpapLat":"430724.3050N","fpapLon":"1412223.0240E","hal":"40.00","val":"50.00","crc":"56210C49","ellh":"+00394","orth":"7.7"}},"RJDA":{"RNPYRWY13@20261224":{"chart":"RNP Y RWY13","eff":"20261224","ch":"62480","rpi":"M13D","rwy":"13","route":"Y","gpa":"03.00","tch":"00008.8","cw":"105.00","ltpLat":"322906.1830N","ltpLon":"1300916.1515E","fpapLat":"322834.9770N","fpapLon":"1301009.6190E","hal":"40.0","val":"50.0","crc":"091AFF76","ellh":"+01335","orth":"100.8"},"RNPYRWY13":{"chart":"RNP Y RWY13","eff":"20261224","ch":"62480","rpi":"M13D","rwy":"13","route":"Y","gpa":"03.00","tch":"00008.8","cw":"105.00","ltpLat":"322906.1830N","ltpLon":"1300916.1515E","fpapLat":"322834.9770N","fpapLon":"1301009.6190E","hal":"40.0","val":"50.0","crc":"091AFF76","ellh":"+01335","orth":"100.8"},"RNPYRWY31@20261224":{"chart":"RNP Y RWY31","eff":"20261224","ch":"87939","rpi":"M31D","rwy":"31","route":"Y","gpa":"03.00","tch":"00008.8","cw":"105.00","ltpLat":"322847.7745N","ltpLon":"1300947.6955E","fpapLat":"322918.9775N","fpapLon":"1300854.2235E","hal":"40.0","val":"50.0","crc":"7E5B304E","ellh":"+01335","orth":"100.8"},"RNPYRWY31":{"chart":"RNP Y RWY31","eff":"20261224","ch":"87939","rpi":"M31D","rwy":"31","route":"Y","gpa":"03.00","tch":"00008.8","cw":"105.00","ltpLat":"322847.7745N","ltpLon":"1300947.6955E","fpapLat":"322918.9775N","fpapLon":"1300854.2235E","hal":"40.0","val":"50.0","crc":"7E5B304E","ellh":"+01335","orth":"100.8"}},"RJDB":{"RNPRWY02@20230615":{"chart":"RNP RWY02","eff":"20230615","ch":"87808","rpi":"M02A","rwy":"02","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"334437.2865N","ltpLon":"1294704.7065E","fpapLat":"334531.5680N","fpapLon":"1294715.4170E","hal":"40.0","val":"50.0","crc":"5C72DF61","ellh":"+00382","orth":"6.7"},"RNPRWY02":{"chart":"RNP RWY02","eff":"20230615","ch":"87808","rpi":"M02A","rwy":"02","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"334437.2865N","ltpLon":"1294704.7065E","fpapLat":"334531.5680N","fpapLon":"1294715.4170E","hal":"40.0","val":"50.0","crc":"5C72DF61","ellh":"+00382","orth":"6.7"},"RNPRWY20@20230615":{"chart":"RNP RWY20","eff":"20230615","ch":"73916","rpi":"M20A","rwy":"20","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"334515.7155N","ltpLon":"1294712.2885E","fpapLat":"334421.4340N","fpapLon":"1294701.5790E","hal":"40.0","val":"50.0","crc":"660F91B2","ellh":"+00471","orth":"15.6"},"RNPRWY20":{"chart":"RNP RWY20","eff":"20230615","ch":"73916","rpi":"M20A","rwy":"20","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"334515.7155N","ltpLon":"1294712.2885E","fpapLat":"334421.4340N","fpapLon":"1294701.5790E","hal":"40.0","val":"50.0","crc":"660F91B2","ellh":"+00471","orth":"15.6"}},"RJDT":{"RNPRWY14@20240613":{"chart":"RNP RWY14","eff":"20240613","ch":"66690","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"341727.7595N","ltpLon":"1291924.2050E","fpapLat":"341643.3790N","fpapLon":"1292015.7765E","hal":"40.0","val":"50.0","crc":"1534DDCD","ellh":"+00930","orth":"62.3"},"RNPRWY14":{"chart":"RNP RWY14","eff":"20240613","ch":"66690","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"341727.7595N","ltpLon":"1291924.2050E","fpapLat":"341643.3790N","fpapLon":"1292015.7765E","hal":"40.0","val":"50.0","crc":"1534DDCD","ellh":"+00930","orth":"62.3"},"RNPRWY32@20240613":{"chart":"RNP RWY32","eff":"20240613","ch":"42287","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"341643.3790N","ltpLon":"1292015.7765E","fpapLat":"341727.7595N","fpapLon":"1291924.2050E","hal":"40.0","val":"50.0","crc":"EA5E957D","ellh":"+00861","orth":"55.4"},"RNPRWY32":{"chart":"RNP RWY32","eff":"20240613","ch":"42287","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"341643.3790N","ltpLon":"1292015.7765E","fpapLat":"341727.7595N","fpapLon":"1291924.2050E","hal":"40.0","val":"50.0","crc":"EA5E957D","ellh":"+00861","orth":"55.4"}},"RJEO":{"RNPRWY13@20260319":{"chart":"RNP RWY13","eff":"20260319","ch":"81047","rpi":"M13A","rwy":"13","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"420429.8670N","ltpLon":"1392530.7315E","fpapLat":"420402.2720N","fpapLon":"1392634.4865E","hal":"40.0","val":"50.0","crc":"D63254BC","ellh":"+00878","orth":"54.8"},"RNPRWY13":{"chart":"RNP RWY13","eff":"20260319","ch":"81047","rpi":"M13A","rwy":"13","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"420429.8670N","ltpLon":"1392530.7315E","fpapLat":"420402.2720N","fpapLon":"1392634.4865E","hal":"40.0","val":"50.0","crc":"D63254BC","ellh":"+00878","orth":"54.8"},"RNPRWY31@20260319":{"chart":"RNP RWY31","eff":"20260319","ch":"62166","rpi":"M31A","rwy":"31","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"420405.4465N","ltpLon":"1392627.1545E","fpapLat":"420433.0405N","fpapLon":"1392523.3970E","hal":"40.0","val":"50.0","crc":"D0B5F768","ellh":"+00760","orth":"42.8","img":1},"RNPRWY31":{"chart":"RNP RWY31","eff":"20260319","ch":"62166","rpi":"M31A","rwy":"31","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"420405.4465N","ltpLon":"1392627.1545E","fpapLat":"420433.0405N","fpapLon":"1392523.3970E","hal":"40.0","val":"50.0","crc":"D0B5F768","ellh":"+00760","orth":"42.8","img":1}},"RJER":{"RNPRWY25@20260319":{"chart":"RNP RWY25","eff":"20260319","ch":"45317","rpi":"M25A","rwy":"25","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"451447.0530N","ltpLon":"1411149.9960E","fpapLat":"451415.3275N","fpapLon":"1411040.7490E","hal":"40.0","val":"50.0","crc":"9A7FDBC0","ellh":"+00632","orth":"34.5"},"RNPRWY25":{"chart":"RNP RWY25","eff":"20260319","ch":"45317","rpi":"M25A","rwy":"25","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"451447.0530N","ltpLon":"1411149.9960E","fpapLat":"451415.3275N","fpapLon":"1411040.7490E","hal":"40.0","val":"50.0","crc":"9A7FDBC0","ellh":"+00632","orth":"34.5"},"RNPYRWY07LPVONLY@20260319":{"chart":"RNP Y RWY07 (LPV only)","eff":"20260319","ch":"59694","rpi":"M07A","rwy":"07","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"451415.3275N","ltpLon":"1411040.7490E","fpapLat":"451447.0530N","fpapLon":"1411149.9960E","hal":"40.0","val":"50.0","crc":"03C84212","ellh":"+00590","orth":"30.2"},"RNPYRWY07LPVONLY":{"chart":"RNP Y RWY07 (LPV only)","eff":"20260319","ch":"59694","rpi":"M07A","rwy":"07","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"451415.3275N","ltpLon":"1411040.7490E","fpapLat":"451447.0530N","fpapLon":"1411149.9960E","hal":"40.0","val":"50.0","crc":"03C84212","ellh":"+00590","orth":"30.2"}},"RJFC":{"RNPRWY14@20230615":{"chart":"RNP RWY14","eff":"20230615","ch":"68021","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"302324.9135N","ltpLon":"1303912.8885E","fpapLat":"302246.7970N","fpapLon":"1303958.6910E","hal":"40.0","val":"50.0","crc":"A76A627B","ellh":"+00638","orth":"33.2"},"RNPRWY14":{"chart":"RNP RWY14","eff":"20261201","ch":"68021","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"302324.9135N","ltpLon":"1303912.8885E","fpapLat":"302246.7970N","fpapLon":"1303958.6910E","hal":"40.0","val":"50.0","crc":"A76A627B","ellh":"+00638","orth":"33.2"},"RNPRWY14@20261201":{"chart":"RNP RWY14","eff":"20261201","ch":"68021","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"302324.9135N","ltpLon":"1303912.8885E","fpapLat":"302246.7970N","fpapLon":"1303958.6910E","hal":"40.0","val":"50.0","crc":"A76A627B","ellh":"+00638","orth":"33.2"},"RNPRWY32@20230615":{"chart":"RNP RWY32","eff":"20230615","ch":"74738","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"302251.1820N","ltpLon":"1303953.4230E","fpapLat":"302329.2980N","fpapLon":"1303907.6190E","hal":"40.0","val":"50.0","crc":"7043F61C","ellh":"+00675","orth":"37.0"},"RNPRWY32":{"chart":"RNP RWY32","eff":"20261201","ch":"74738","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"302251.1820N","ltpLon":"1303953.4230E","fpapLat":"302329.2980N","fpapLon":"1303907.6190E","hal":"40.0","val":"50.0","crc":"7043F61C","ellh":"+00675","orth":"37.0"},"RNPRWY32@20261201":{"chart":"RNP RWY32","eff":"20261201","ch":"74738","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"302251.1820N","ltpLon":"1303953.4230E","fpapLat":"302329.2980N","fpapLon":"1303907.6190E","hal":"40.0","val":"50.0","crc":"7043F61C","ellh":"+00675","orth":"37.0"}},"RJFE":{"RNPRWY03@20240613":{"chart":"RNP RWY03","eff":"20240613","ch":"88033","rpi":"M03A","rwy":"03","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"323929.3105N","ltpLon":"1284941.4435E","fpapLat":"324027.7825N","fpapLon":"1285014.8040E","hal":"40.0","val":"50.0","crc":"E0818BF5","ellh":"+00987","orth":"67.7"},"RNPRWY03":{"chart":"RNP RWY03","eff":"20240613","ch":"88033","rpi":"M03A","rwy":"03","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"323929.3105N","ltpLon":"1284941.4435E","fpapLat":"324027.7825N","fpapLon":"1285014.8040E","hal":"40.0","val":"50.0","crc":"E0818BF5","ellh":"+00987","orth":"67.7"},"RNPRWY21@20240613":{"chart":"RNP RWY21","eff":"20240613","ch":"85668","rpi":"M21A","rwy":"21","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"324027.7825N","ltpLon":"1285014.8040E","fpapLat":"323929.3105N","fpapLon":"1284941.4435E","hal":"40.0","val":"50.0","crc":"7B7068FB","ellh":"+01140","orth":"82.9"},"RNPRWY21":{"chart":"RNP RWY21","eff":"20240613","ch":"85668","rpi":"M21A","rwy":"21","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"324027.7825N","ltpLon":"1285014.8040E","fpapLat":"323929.3105N","fpapLon":"1284941.4435E","hal":"40.0","val":"50.0","crc":"7B7068FB","ellh":"+01140","orth":"82.9"}},"RJFF":{"RNPRWY16L@20250320":{"chart":"RNP RWY16L","eff":"20250320","ch":"56966","rpi":"M16A","rwy":"16L","gpa":"03.00","tch":"00017.7","cw":"105.00","ltpLat":"333548.8630N","ltpLon":"1302635.4830E","fpapLat":"333429.8705N","fpapLon":"1302729.4540E","hal":"40.0","val":"50.0","crc":"299CD01B","ellh":"+00371","orth":"4.5"},"RNPRWY16L":{"chart":"RNP RWY16L","eff":"20250320","ch":"56966","rpi":"M16A","rwy":"16L","gpa":"03.00","tch":"00017.7","cw":"105.00","ltpLat":"333548.8630N","ltpLon":"1302635.4830E","fpapLat":"333429.8705N","fpapLon":"1302729.4540E","hal":"40.0","val":"50.0","crc":"299CD01B","ellh":"+00371","orth":"4.5"},"RNPRWY34R@20250320":{"chart":"RNP RWY34R","eff":"20250320","ch":"91049","rpi":"M34A","rwy":"34R","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"333429.8705N","ltpLon":"1302729.4540E","fpapLat":"333548.8630N","fpapLon":"1302635.4830E","hal":"40.0","val":"50.0","crc":"1C55BCEE","ellh":"+00424","orth":"9.8"},"RNPRWY34R":{"chart":"RNP RWY34R","eff":"20250320","ch":"91049","rpi":"M34A","rwy":"34R","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"333429.8705N","ltpLon":"1302729.4540E","fpapLat":"333548.8630N","fpapLon":"1302635.4830E","hal":"40.0","val":"50.0","crc":"1C55BCEE","ellh":"+00424","orth":"9.8"}},"RJFG":{"RNPRWY13@20231228":{"chart":"RNP RWY 13","eff":"20231228","ch":"61693","rpi":"M13A","rwy":"13","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"303635.9110N","ltpLon":"1305858.2130E","fpapLat":"303600.6245N","fpapLon":"1310001.2545E","hal":"40.0","val":"50.0","crc":"1527D649","ellh":"+02666","orth":"237.1"},"RNPRWY13":{"chart":"RNP RWY 13","eff":"20261201","ch":"61693","rpi":"M13A","rwy":"13","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"303635.9110N","ltpLon":"1305858.2130E","fpapLat":"303600.6245N","fpapLon":"1310001.2545E","hal":"40.0","val":"50.0","crc":"1527D649","ellh":"+02666","orth":"237.1"},"RNPRWY13@20261201":{"chart":"RNP RWY 13","eff":"20261201","ch":"61693","rpi":"M13A","rwy":"13","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"303635.9110N","ltpLon":"1305858.2130E","fpapLat":"303600.6245N","fpapLon":"1310001.2545E","hal":"40.0","val":"50.0","crc":"1527D649","ellh":"+02666","orth":"237.1"},"RNPRWY31@20231228":{"chart":"RNP RWY 31","eff":"20231228","ch":"88975","rpi":"M31A","rwy":"31","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"303600.6245N","ltpLon":"1310001.2545E","fpapLat":"303635.9110N","fpapLon":"1305858.2130E","hal":"40.0","val":"50.0","crc":"2EE6E3AF","ellh":"+02605","orth":"231.2"},"RNPRWY31":{"chart":"RNP RWY 31","eff":"20261201","ch":"88975","rpi":"M31A","rwy":"31","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"303600.6245N","ltpLon":"1310001.2545E","fpapLat":"303635.9110N","fpapLon":"1305858.2130E","hal":"40.0","val":"50.0","crc":"2EE6E3AF","ellh":"+02605","orth":"231.2"},"RNPRWY31@20261201":{"chart":"RNP RWY 31","eff":"20261201","ch":"88975","rpi":"M31A","rwy":"31","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"303600.6245N","ltpLon":"1310001.2545E","fpapLat":"303635.9110N","fpapLon":"1305858.2130E","hal":"40.0","val":"50.0","crc":"2EE6E3AF","ellh":"+02605","orth":"231.2"}},"RJFK":{"RNPRWY34@20240125":{"chart":"RNP RWY34","eff":"20240125","ch":"75684","rpi":"M34A","rwy":"34","gpa":"03.00","tch":"00017.3","cw":"105.00","ltpLat":"314730.0345N","ltpLon":"1304338.3800E","fpapLat":"314854.3765N","fpapLon":"1304241.3430E","hal":"40.0","val":"50.0","crc":"7F3AEA21","ellh":"+02939","orth":"262.2"},"RNPRWY34":{"chart":"RNP RWY34","eff":"20240125","ch":"75684","rpi":"M34A","rwy":"34","gpa":"03.00","tch":"00017.3","cw":"105.00","ltpLat":"314730.0345N","ltpLon":"1304338.3800E","fpapLat":"314854.3765N","fpapLon":"1304241.3430E","hal":"40.0","val":"50.0","crc":"7F3AEA21","ellh":"+02939","orth":"262.2"}},"RJFT":{"RNPRWY07@20251201":{"chart":"RNP RWY07","eff":"20251201","ch":"62129","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00016.4","cw":"105.00","ltpLat":"324953.4390N","ltpLon":"1305026.1345E","fpapLat":"325035.2220N","fpapLon":"1305210.3335E","hal":"40.0","val":"50.0","crc":"5C458595","ellh":"+02153","orth":"182.5"},"RNPRWY07":{"chart":"RNP RWY07","eff":"20251201","ch":"62129","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00016.4","cw":"105.00","ltpLat":"324953.4390N","ltpLon":"1305026.1345E","fpapLat":"325035.2220N","fpapLon":"1305210.3335E","hal":"40.0","val":"50.0","crc":"5C458595","ellh":"+02153","orth":"182.5"}},"RJFU":{"RNPRWY14@20251201":{"chart":"RNP RWY 14","eff":"20251201","ch":"79608","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"325537.2480N","ltpLon":"1295409.7775E","fpapLat":"325424.8850N","fpapLon":"1295527.0410E","hal":"40.0","val":"50.0","crc":"B756639A","ellh":"+00367","orth":"4.5"},"RNPRWY14":{"chart":"RNP RWY 14","eff":"20251201","ch":"79608","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"325537.2480N","ltpLon":"1295409.7775E","fpapLat":"325424.8850N","fpapLon":"1295527.0410E","hal":"40.0","val":"50.0","crc":"B756639A","ellh":"+00367","orth":"4.5"},"RNPRWY32@20251201":{"chart":"RNP RWY 32","eff":"20251201","ch":"43917","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00016.2","cw":"105.00","ltpLat":"325424.8850N","ltpLon":"1295527.0410E","fpapLat":"325537.2480N","fpapLon":"1295409.7775E","hal":"40.0","val":"50.0","crc":"10898D02","ellh":"+00370","orth":"4.8"},"RNPRWY32":{"chart":"RNP RWY 32","eff":"20251201","ch":"43917","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00016.2","cw":"105.00","ltpLat":"325424.8850N","ltpLon":"1295527.0410E","fpapLat":"325537.2480N","fpapLon":"1295409.7775E","hal":"40.0","val":"50.0","crc":"10898D02","ellh":"+00370","orth":"4.8"}},"RJKA":{"RNPZRWY03@20260401":{"chart":"RNP Z RWY03","eff":"20260401","ch":"68150","rpi":"M03A","rwy":"03","route":"Z","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"282521.1620N","ltpLon":"1294229.1275E","fpapLat":"282619.5815N","fpapLon":"1294301.2745E","hal":"40.0","val":"50.0","crc":"2C1731A7","ellh":"+00373","orth":"8.5"},"RNPZRWY03":{"chart":"RNP Z RWY03","eff":"20260401","ch":"68150","rpi":"M03A","rwy":"03","route":"Z","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"282521.1620N","ltpLon":"1294229.1275E","fpapLat":"282619.5815N","fpapLon":"1294301.2745E","hal":"40.0","val":"50.0","crc":"2C1731A7","ellh":"+00373","orth":"8.5"},"RNPZRWY21@20260401":{"chart":"RNP Z RWY21","eff":"20260401","ch":"43438","rpi":"M21A","rwy":"21","route":"Z","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"282619.5815N","ltpLon":"1294301.2745E","fpapLat":"282521.1620N","fpapLon":"1294229.1275E","hal":"40.0","val":"50.0","crc":"A4D8FDB0","ellh":"+00333","orth":"4.5"},"RNPZRWY21":{"chart":"RNP Z RWY21","eff":"20260401","ch":"43438","rpi":"M21A","rwy":"21","route":"Z","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"282619.5815N","ltpLon":"1294301.2745E","fpapLat":"282521.1620N","fpapLon":"1294229.1275E","hal":"40.0","val":"50.0","crc":"A4D8FDB0","ellh":"+00333","orth":"4.5"}},"RJKB":{"RNPRWY22@20261224":{"chart":"RNP RWY22","eff":"20261224","ch":"90795","rpi":"M22A","rwy":"22","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"272611.9555N","ltpLon":"1284233.7655E","fpapLat":"272526.3935N","fpapLon":"1284159.1045E","hal":"40.0","val":"50.0","crc":"B03AD70A","ellh":"+00546","orth":"23.9"},"RNPRWY22":{"chart":"RNP RWY22","eff":"20261224","ch":"90795","rpi":"M22A","rwy":"22","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"272611.9555N","ltpLon":"1284233.7655E","fpapLat":"272526.3935N","fpapLon":"1284159.1045E","hal":"40.0","val":"50.0","crc":"B03AD70A","ellh":"+00546","orth":"23.9"},"RNPYRWY04LPVONLY@20261224":{"chart":"RNP Y RWY04 (LPV ONLY)","eff":"20261224","ch":"69016","rpi":"M04A","rwy":"04","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"272535.6665N","ltpLon":"1284206.1585E","fpapLat":"272621.2280N","fpapLon":"1284240.8210E","hal":"40.0","val":"50.0","crc":"6864F088","ellh":"+00608","orth":"30.1"},"RNPYRWY04LPVONLY":{"chart":"RNP Y RWY04 (LPV ONLY)","eff":"20261224","ch":"69016","rpi":"M04A","rwy":"04","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"272535.6665N","ltpLon":"1284206.1585E","fpapLat":"272621.2280N","fpapLon":"1284240.8210E","hal":"40.0","val":"50.0","crc":"6864F088","ellh":"+00608","orth":"30.1"}},"RJKI":{"RNPRWY07@20240711":{"chart":"RNP RWY07","eff":"20240711","ch":"84586","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"281909.7150N","ltpLon":"1295520.2855E","fpapLat":"281932.2905N","fpapLon":"1295617.0375E","hal":"40.0","val":"50.0","crc":"2634AFC8","ellh":"+00334","orth":"6.2"},"RNPRWY07":{"chart":"RNP RWY07","eff":"20261201","ch":"84586","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"281909.7150N","ltpLon":"1295520.2855E","fpapLat":"281932.2905N","fpapLon":"1295617.0375E","hal":"40.0","val":"50.0","crc":"2634AFC8","ellh":"+00334","orth":"6.2"},"RNPRWY07@20261201":{"chart":"RNP RWY07","eff":"20261201","ch":"84586","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"281909.7150N","ltpLon":"1295520.2855E","fpapLat":"281932.2905N","fpapLon":"1295617.0375E","hal":"40.0","val":"50.0","crc":"2634AFC8","ellh":"+00334","orth":"6.2"},"RNPYRWY25LPVONLY@20240711":{"chart":"RNP Y RWY25 (LPV only)","eff":"20240711","ch":"73707","rpi":"M25A","rwy":"25","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"281925.7000N","ltpLon":"1295600.4670E","fpapLat":"281903.1220N","fpapLon":"1295503.7170E","hal":"40.0","val":"50.0","crc":"06DA9E79","ellh":"+00325","orth":"5.3"},"RNPYRWY25LPVONLY":{"chart":"RNP Y RWY25 (LPV only)","eff":"20261201","ch":"73707","rpi":"M25A","rwy":"25","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"281925.7000N","ltpLon":"1295600.4670E","fpapLat":"281903.1220N","fpapLon":"1295503.7170E","hal":"40.0","val":"50.0","crc":"06DA9E79","ellh":"+00325","orth":"5.3"},"RNPYRWY25LPVONLY@20261201":{"chart":"RNP Y RWY25 (LPV only)","eff":"20261201","ch":"73707","rpi":"M25A","rwy":"25","route":"Y","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"281925.7000N","ltpLon":"1295600.4670E","fpapLat":"281903.1220N","fpapLon":"1295503.7170E","hal":"40.0","val":"50.0","crc":"06DA9E79","ellh":"+00325","orth":"5.3"}},"RJNO":{"RNPRWY08@20240905":{"chart":"RNP RWY08","eff":"20240905","ch":"83158","rpi":"M08A","rwy":"08","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"361030.0320N","ltpLon":"1331847.7060E","fpapLat":"361054.4595N","fpapLon":"1332001.8525E","hal":"40.0","val":"50.0","crc":"1A0AB58B","ellh":"+01107","orth":"76.8"},"RNPRWY08":{"chart":"RNP RWY08","eff":"20240905","ch":"83158","rpi":"M08A","rwy":"08","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"361030.0320N","ltpLon":"1331847.7060E","fpapLat":"361054.4595N","fpapLon":"1332001.8525E","hal":"40.0","val":"50.0","crc":"1A0AB58B","ellh":"+01107","orth":"76.8"},"RNPRWY26@20240905":{"chart":"RNP RWY26","eff":"20240905","ch":"66498","rpi":"M26A","rwy":"26","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"361054.4595N","ltpLon":"1332001.8525E","fpapLat":"361030.0320N","fpapLon":"1331847.7060E","hal":"40.0","val":"50.0","crc":"BB23D7F9","ellh":"+01168","orth":"82.9"},"RNPRWY26":{"chart":"RNP RWY26","eff":"20240905","ch":"66498","rpi":"M26A","rwy":"26","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"361054.4595N","ltpLon":"1332001.8525E","fpapLat":"361030.0320N","fpapLon":"1331847.7060E","hal":"40.0","val":"50.0","crc":"BB23D7F9","ellh":"+01168","orth":"82.9"}},"RJOC":{"RNPRWY07@20250807":{"chart":"RNP RWY07","eff":"20250807","ch":"80943","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"352432.8070N","ltpLon":"1325249.8095E","fpapLat":"352505.7945N","fpapLon":"1325358.0770E","hal":"40.0","val":"50.0","crc":"30102B24","ellh":"+00360","orth":"1.4"},"RNPRWY07":{"chart":"RNP RWY07","eff":"20250807","ch":"80943","rpi":"M07A","rwy":"07","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"352432.8070N","ltpLon":"1325249.8095E","fpapLat":"352505.7945N","fpapLon":"1325358.0770E","hal":"40.0","val":"50.0","crc":"30102B24","ellh":"+00360","orth":"1.4"},"RNPRWY25@20240711":{"chart":"RNP RWY25","eff":"20240711","ch":"57263","rpi":"M25A","rwy":"25","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"352505.7945N","ltpLon":"1325358.0770E","fpapLat":"352432.8070N","fpapLon":"1325249.8095E","hal":"40.0","val":"50.0","crc":"F401BF48","ellh":"+00389","orth":"4.3"},"RNPRWY25":{"chart":"RNP RWY25","eff":"20240711","ch":"57263","rpi":"M25A","rwy":"25","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"352505.7945N","ltpLon":"1325358.0770E","fpapLat":"352432.8070N","fpapLon":"1325249.8095E","hal":"40.0","val":"50.0","crc":"F401BF48","ellh":"+00389","orth":"4.3"}},"RJOO":{"RNPRWY32L@20260806":{"chart":"RNP RWY32L","eff":"20260806","ch":"68881","rpi":"M32A","rwy":"32L","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"344619.8985N","ltpLon":"1352706.7455E","fpapLat":"344728.7535N","fpapLon":"1352543.3300E","hal":"40.0","val":"50.0","crc":"D799CA35","ellh":"+00469","orth":"9.6"},"RNPRWY32L":{"chart":"RNP RWY32L","eff":"20261126","ch":"68881","rpi":"M32A","rwy":"32L","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"344619.8985N","ltpLon":"1352706.7455E","fpapLat":"344728.7535N","fpapLon":"1352543.3300E","hal":"40.0","val":"50.0","crc":"D799CA35","ellh":"+00469","orth":"9.6"},"RNPRWY32L@20261126":{"chart":"RNP RWY32L","eff":"20261126","ch":"68881","rpi":"M32A","rwy":"32L","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"344619.8985N","ltpLon":"1352706.7455E","fpapLat":"344728.7535N","fpapLon":"1352543.3300E","hal":"40.0","val":"50.0","crc":"D799CA35","ellh":"+00469","orth":"9.6"},"RNPRWY32R@20260806":{"chart":"RNP RWY32R","eff":"20260806","ch":"94098","rpi":"M32B","rwy":"32R","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"344700.9970N","ltpLon":"1352634.0960E","fpapLat":"344742.9515N","fpapLon":"1352543.2590E","hal":"40.0","val":"50.0","crc":"49D4256C","ellh":"+00478","orth":"10.6"},"RNPRWY32R":{"chart":"RNP RWY32R","eff":"20261126","ch":"94098","rpi":"M32B","rwy":"32R","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"344700.9970N","ltpLon":"1352634.0960E","fpapLat":"344742.9515N","fpapLon":"1352543.2590E","hal":"40.0","val":"50.0","crc":"49D4256C","ellh":"+00478","orth":"10.6"},"RNPRWY32R@20261126":{"chart":"RNP RWY32R","eff":"20261126","ch":"94098","rpi":"M32B","rwy":"32R","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"344700.9970N","ltpLon":"1352634.0960E","fpapLat":"344742.9515N","fpapLon":"1352543.2590E","hal":"40.0","val":"50.0","crc":"49D4256C","ellh":"+00478","orth":"10.6"}},"RJSK":{"RNPZRWY10@20250417":{"chart":"RNP Z RWY10","eff":"20250417","ch":"91409","rpi":"M10A","rwy":"10","route":"Z","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"393700.9295N","ltpLon":"1401215.1950E","fpapLat":"393651.6070N","fpapLon":"1401359.3150E","hal":"40.0","val":"50.0","crc":"884983FD","ellh":"+01268","orth":"87.9"},"RNPZRWY10":{"chart":"RNP Z RWY10","eff":"20250417","ch":"91409","rpi":"M10A","rwy":"10","route":"Z","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"393700.9295N","ltpLon":"1401215.1950E","fpapLat":"393651.6070N","fpapLon":"1401359.3150E","hal":"40.0","val":"50.0","crc":"884983FD","ellh":"+01268","orth":"87.9"},"RNPZRWY28@20250417":{"chart":"RNP Z RWY28","eff":"20250417","ch":"43906","rpi":"M28A","rwy":"28","route":"Z","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"393651.6070N","ltpLon":"1401359.3150E","fpapLat":"393700.9295N","fpapLon":"1401215.1950E","hal":"40.0","val":"50.0","crc":"CA86C5B4","ellh":"+01346","orth":"95.6"},"RNPZRWY28":{"chart":"RNP Z RWY28","eff":"20250417","ch":"43906","rpi":"M28A","rwy":"28","route":"Z","gpa":"03.00","tch":"00016.5","cw":"105.00","ltpLat":"393651.6070N","ltpLon":"1401359.3150E","fpapLat":"393700.9295N","fpapLon":"1401215.1950E","hal":"40.0","val":"50.0","crc":"CA86C5B4","ellh":"+01346","orth":"95.6"}},"RORY":{"RNPRWY14@20260416":{"chart":"RNP RWY14","eff":"20260416","ch":"89546","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"270252.4555N","ltpLon":"1282351.4800E","fpapLat":"270211.4935N","fpapLon":"1282432.5860E","hal":"40.0","val":"50.0","crc":"B6A26D6F","ellh":"+00421","orth":"10.7"},"RNPRWY14":{"chart":"RNP RWY14","eff":"20261201","ch":"89546","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"270252.4555N","ltpLon":"1282351.4800E","fpapLat":"270211.4935N","fpapLon":"1282432.5860E","hal":"40.0","val":"50.0","crc":"B6A26D6F","ellh":"+00421","orth":"10.7"},"RNPRWY14@20261201":{"chart":"RNP RWY14","eff":"20261201","ch":"89546","rpi":"M14A","rwy":"14","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"270252.4555N","ltpLon":"1282351.4800E","fpapLat":"270211.4935N","fpapLon":"1282432.5860E","hal":"40.0","val":"50.0","crc":"B6A26D6F","ellh":"+00421","orth":"10.7"},"RNPRWY32@20260416":{"chart":"RNP RWY32","eff":"20260416","ch":"49469","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"270223.4560N","ltpLon":"1282420.5825E","fpapLat":"270304.4175N","fpapLon":"1282339.4735E","hal":"40.0","val":"50.0","crc":"977D3979","ellh":"+00472","orth":"15.8"},"RNPRWY32":{"chart":"RNP RWY32","eff":"20261201","ch":"49469","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"270223.4560N","ltpLon":"1282420.5825E","fpapLat":"270304.4175N","fpapLon":"1282339.4735E","hal":"40.0","val":"50.0","crc":"977D3979","ellh":"+00472","orth":"15.8"},"RNPRWY32@20261201":{"chart":"RNP RWY32","eff":"20261201","ch":"49469","rpi":"M32A","rwy":"32","gpa":"03.00","tch":"00015.0","cw":"105.00","ltpLat":"270223.4560N","ltpLon":"1282420.5825E","fpapLat":"270304.4175N","fpapLon":"1282339.4735E","hal":"40.0","val":"50.0","crc":"977D3979","ellh":"+00472","orth":"15.8"}}};/*FASD-END*/
/* --- APPROACH MINIMA TYPE（マニュアル 7-2〜7-5・8-9〜8-10） --- */
function appX(pl){const A=ap(pl.route.dst);return A&&(A.iac||[]).find(q=>q.n===pl.proc.app)}
function daNum(m){const c=m&&m.c||{};const v=(c.H||c.A||c.B||[])[0];const n=v&&parseFloat(String(v));return isFinite(n)?n:9e9}
// 選べる最低気象条件の種類：LPV／LNAV/VNAV（LNAV の MDA を含む）／RNP AR の RNP 値
function minOpts(pl){const x=appX(pl);if(!x||!/RNP|RNAV/.test(x.n))return [];const M=x.m||[];const o=[];
  const lpv=M.filter(m=>m.l==='LPV'||m.l==='LP');if(lpv.length)o.push({k:lpv.some(m=>m.l==='LPV')?'LPV':'LP',rnp:0.3,da:Math.min(...lpv.map(daNum))});
  const lv=M.filter(m=>/^LNAV/.test(m.l||''));if(lv.length)o.push({k:'LNAV/VNAV',rnp:0.3,da:Math.min(...lv.map(daNum))});
  M.forEach(m=>{const r=/^RNP\s*(0\.\d+)/.exec(m.l||'');if(r&&!o.some(q=>q.k==='RNP '+r[1]))o.push({k:'RNP '+r[1],rnp:+r[1],da:daNum(m)})});return o}
function fasOf(pl){const x=appX(pl);if(!x)return null;const D=FASD[pl.route.dst];if(!D)return null;const k=x.n.replace(/[\s()]/g,'').toUpperCase();const e=(x.eff||'').replace(/-/g,'');return D[k+'@'+e]||D[k]||null}
function minDefault(o){if(!o.length)return null;const l=o.find(q=>q.k==='LPV'||q.k==='LP');if(l)return l;return o.slice().sort((a,b)=>a.da-b.da)[0]}
function minSel(pl){const o=minOpts(pl);if(!o.length)return null;const s=F.minSel&&F.minSel.app===pl.proc.app&&F.minSel.dst===pl.route.dst&&o.find(q=>q.k===F.minSel.k);return s||minDefault(o)}
PAGES.AMIN={draw(){const pl=plan();const o=minOpts(pl);const cur=minSel(pl);title('APPROACH MINIMA TYPE');putR(row(1),'RETURN>','w');F._mo=[];
    o.slice(0,3).forEach((q,k)=>{const ln=1+k*2;const on=cur&&cur.k===q.k;put(row(ln),0,'<'+q.k+(on?'(SEL)':''),on?'g':'w','l');if(q.k==='LPV'||q.k==='LP'){const f=fasOf(pl);if(f&&f.ch)put(lab(ln+1),1,f.ch+'/'+(f.rpi||''),'g')}else if(/^RNP/.test(q.k)&&false){}F._mo[ln]=q});
    if(!o.length)putC(row(3),'NO RNAV APPROACH','w')},
  lsk(s,i){if(s==='R'&&i===1)return go('ARR');if(s!=='L')return;const q=F._mo&&F._mo[i];if(!q)return;const pl=plan();F.minSel={dst:pl.route.dst,app:pl.proc.app,k:q.k};F._lpvMsg=false;saveF();draw()}};
/* --- 予測 RAIM（マニュアル 6-79〜6-84）。衛星の軌道暦は持たないので、除外した衛星の数から決める模擬計算（推定） --- */
function raimS(){F.raim=F.raim||{};const R=F.raim;R.prnD=R.prnD||['','','',''];R.prnP=R.prnP||['','','',''];return R}
function raimAt(t,prns,key){const n=prns.filter(Boolean).length;if(n<2)return 'YES';const slot=Math.floor(t/300000);let h=0;const s=key+'|'+slot+'|'+prns.join(',');for(let i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))>>>0;return (h%10)<(n-1)*2?'NO':'YES'}
function destEtaMs(){const L=legs();const rem=remain(L,F.pos);if(rem.tot==null)return null;const m=rem.tot/Math.max(1,gsNow())*60;let b=Date.now();if(!flying()&&F.etd){const n=new Date();b=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate(),+F.etd.slice(0,2),+F.etd.slice(2))}return b+m*60000}
function raimEta(){const R=raimS();const e=destEtaMs();if(e==null)return null;if(R.eta==null||Math.abs(e-R.eta)>600000||R.etaDst!==activePlan().route.dst){R.eta=e;R.etaDst=activePlan().route.dst}return R.eta}
const raimBusy=k=>{const R=raimS();return R['c'+k]&&Date.now()-R['c'+k]<2500};
function raimCalc(k){const R=raimS();R['c'+k]=Date.now();saveF();setTimeout(()=>{if(F.open)draw()},2600)}
const rcol=v=>v==='YES'?'g':'a';
PAGES.RAIM={draw(){title('PREDICTIVE RAIM');big(lab(1),lab(2),lab(3));const R=raimS();const pl=activePlan();putC(lab(1),'FROM GPS 1','w');put(row(1),0,'<DEST','w');putR(row(1),'PILOT SEL>','w');
    // 2L：目的地と ETA、3L：RNP と RAIM の予測。2R・3R：操縦士が選んだ地点（マニュアル 6-79、実機の画面）
    const e=raimEta();const rd=(()=>{const o=minSel(pl);return o&&o.rnp?o.rnp:0.3})();
    put(lab(2),0,pl.route.dst||'----','g');put(row(2),0,e?zt(e):'----Z','g');putC(row(2),'~<-TIME->~','w');
    put(lab(3),0,rd.toFixed(2),'g');putC(lab(3),'~<-RNP-->~','w');putC(row(3),'~<-RAIM->~','w');if(e&&pl.route.dst){const v=raimAt(e,R.prnD,'D'+pl.route.dst);put(row(3),0,v,rcol(v))}else put(row(3),0,'---','w');
    putR(lab(2),R.pid||'-----',R.pid?'g':'c');putR(row(2),R.pt!=null?zt(R.pt):'----Z',R.pt!=null?'g':'c');putR(lab(3),(R.prnp||0.3).toFixed(2),'g');if(R.pid&&R.pt!=null){const v=raimAt(R.pt,R.prnP,'P'+R.pid);putR(row(3),v,rcol(v))}else putR(row(3),'---','w');
    put(row(6),0,'<POS SENSORS','w');putR(row(6),'RETURN>','w')},
  lsk(s,i){const R=raimS();const sp=F.sp.trim().toUpperCase();if(i===6)return s==='L'?go('POSS'):go('GPSST',1);if(i===1)return go(s==='L'?'DRAIM':'PRAIM',0);
    // 2R：識別符号（英字）か時刻（4 桁）、3R：RNP（0.01〜9.99）
    if(s==='R'&&(i===2||i===3)&&sp){if(sp==='*DELETE*'){if(i===2){R.pid='';R.pt=null}else R.prnp=null}
      else if(i===2&&/^\d{4}Z?$/.test(sp)){const m=/^(\d{2})(\d{2})/.exec(sp);if(+m[1]>23||+m[2]>59)return msg('INVALID ENTRY');const n=new Date();let t=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate(),+m[1],+m[2]);if(t<Date.now()-3600000)t+=86400000;R.pt=t}
      else if(i===2){if(!(ap(sp)||fixPos(sp)))return msg('NOT IN DATA BASE');R.pid=sp}
      else{const v=+sp;if(!(v>=0.01&&v<=9.99))return msg('INVALID ENTRY');R.prnp=v}
      F.sp='';raimCalc('P');return draw()}}};
function raimGrid(t,prns,key){const v=d=>raimAt(t+d*60000,prns,key);const q=d=>v(d)+' '+zt(t+d*60000);
  put(lab(2),1,'RAIM°TIME','w');putR(lab(2),'RAIM°TIME ','w');big(lab(3));
  [[row(2),-15,5],[lab(3),-10,10],[row(3),-5,15]].forEach(([ln,a,b])=>{put(ln,0,q(a),rcol(v(a)));putR(ln,q(b),rcol(v(b)))})}
function prnPage(arr,k){put(lab(1),1,'DESELECTED SATELLITES','w');[[2,'L',0],[2,'R',1],[3,'L',2],[3,'R',3]].forEach(([ln,sd,j])=>{put(lab(ln),sd==='L'?1:13,'PRN','w');const t=arr[j]?String(arr[j]).padStart(2,'0'):'--';sd==='L'?put(row(ln),0,t,'c'):putR(row(ln),t,'c')})}
function prnLsk(arr,k,s,i){if(i!==2&&i!==3)return;const j=(i-2)*2+(s==='R'?1:0);const sp=F.sp.trim();if(!sp)return;if(sp==='*DELETE*')arr[j]='';else{const n=+sp;if(!(n>=1&&n<=32&&/^\d+$/.test(sp)))return msg('INVALID ENTRY');arr[j]=String(n)}F.sp='';raimCalc(k);draw()}
PAGES.DRAIM={draw(){pages(2);title('DESTINATION RAIM',F.pg,2);const R=raimS();const pl=activePlan();
    if(F.pg===0){const e=raimEta();put(lab(1),1,'PLACE','w');put(row(1),0,pl.route.dst||'----','g');putR(lab(1),'RAIM°TIME ','w');
      if(raimBusy('D')){putC(row(4),'COMPUTING RAIM','w')}else if(e){const v=raimAt(e,R.prnD,'D'+pl.route.dst);putR(row(1),v+' '+zt(e),rcol(v));raimGrid(e,R.prnD,'D'+pl.route.dst)}else putR(row(1),'--- ----Z','w')}
    else prnPage(R.prnD,'D');put(row(6),0,'<POS SENSORS','w');putR(row(6),'PRED RAIM>','w')},
  lsk(s,i){if(i===6)return s==='L'?go('POSS'):go('RAIM');if(F.pg===1)prnLsk(raimS().prnD,'D',s,i)}};
PAGES.PRAIM={draw(){pages(2);title('PILOT SELECT RAIM',F.pg,2);const R=raimS();
    if(F.pg===0){put(lab(1),1,'PLACE','w');put(row(1),0,R.pid||'-----',R.pid?'g':'c');putR(lab(1),'RAIM°TIME ','w');
      if(raimBusy('P')){putR(row(1),'--- '+(R.pt!=null?zt(R.pt):'----Z'),'c');putC(row(4),'COMPUTING RAIM','w')}else if(R.pid&&R.pt!=null){const v=raimAt(R.pt,R.prnP,'P'+R.pid);putR(row(1),v+' '+zt(R.pt),rcol(v));raimGrid(R.pt,R.prnP,'P'+R.pid)}else putR(row(1),'--- '+(R.pt!=null?zt(R.pt):'----Z'),'c')}
    else prnPage(R.prnP,'P');put(row(6),0,'<POS SENSORS','w');putR(row(6),'PRED RAIM>','w')},
  lsk(s,i){const R=raimS();if(i===6)return s==='L'?go('POSS'):go('RAIM');if(F.pg===1)return prnLsk(R.prnP,'P',s,i);if(i!==1)return;const sp=F.sp.trim();if(!sp)return;
    if(sp==='*DELETE*'){if(s==='L')R.pid='';else R.pt=null}
    else if(s==='L'){if(!(ap(sp)||fixPos(sp)))return msg('NOT IN DATA BASE');R.pid=sp}
    else{const m=/^(\d{2})(\d{2})Z?$/.exec(sp);if(!m||+m[1]>23||+m[2]>59)return msg('INVALID ENTRY');const n=new Date();let t=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate(),+m[1],+m[2]);if(t<Date.now()-3600000)t+=86400000;R.pt=t}
    F.sp='';raimCalc('P');draw()}};
PAGES.ARR={draw(){const pl=plan(),P=pl.proc;title('ARRIVAL');putR(lab(1),'AIRPORT ','w');putR(row(1),pl.route.dst,'w');
    // 選ぶ前はプロンプトを大きい行に、選んだあとはプロンプトを見出しの行に上げて、選んだものを大きい行に（マニュアル 4-42・4-47）
    const c=minSel(pl),o=minOpts(pl);const f=c&&(c.k==='LPV'||c.k==='LP')?fasOf(pl):null;const chT=f&&f.ch?f.ch+'/'+(f.rpi||'----'):'';
    const sel=(n,pr,val,maxw,cl)=>{if(val){put(lab(n),1,pr,'w','s');put(row(n),1,String(val).slice(0,maxw),cl||'g','l')}else put(row(n),0,pr,'w')};
    const rw=arrRw(pl);sel(1,'<SURFACE',rw?'RW'+rw:'',12);
    let apT='';if(P.app){const tr=P.arrMode==='vec'?'VECTOR':(iafOf(pl)||'');apT=(tr?tr+'.':'')+appType(P.app).replace(/\s+/g,'')}sel(2,'<APPROACH',apT,c?W-2-c.k.length:22,isCop(P.app)?'d':'g');
    let stT='';if(P.star&&P.arrMode==='star'){const E=entriesFor(ap(pl.route.dst).star,P.star);const e=[...E.rw,...E.tr][P.starE];const tn=e&&(e[10]||'');stT=(tn&&!/ARRIVAL/.test(tn)?tn+'.':'')+P.star.replace(/-RNAV$/,'').replace(/ ARRIVAL$/,'')}sel(3,'<STAR',stT,chT?W-2-chT.length:22);
    if(c){putR(lab(2),'RNAV MIN'+(o.length>1?'>':' '),'w');putR(row(2),c.k,'g');if(chT)putR(row(3),chT,'g')}
    put(row(6),0,'<REVIEW','w');putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){const sp=F.sp.trim();if(s==='R'){if(i===6)activate();else if(i===2&&minOpts(plan()).length)go('AMIN');return}
    if(sp==='*DELETE*'){const P=pend().proc;if(i===1){F.arrSurf='';const A=ap(plan().route.dst);const x=(A&&A.iac||[]).find(q=>q.n===P.app);if(x){P.app='';if(!P.star)P.arrMode='star'}}else if(i===2){P.app='';if(!P.star)P.arrMode='star'}else if(i===3){P.star='';P.starE=0;P.arrMode=P.app?'full':'star'}F.sp='';return draw()}
    if(i===1)go('ASURF');else if(i===2)go('APPR');else if(i===3)go('STAR');else if(i===6)review('ARR')}};
PAGES.ASURF={draw(){const pl=plan(),A=ap(pl.route.dst);const rw=(A&&A.rw||[]).map(r=>({t:r.id,v:r.id}));pages(Math.max(1,Math.ceil(rw.length/4)));
    title(pl.route.dst+' SURFACES',F.pg,F._pages);put(lab(1),1,'RUNWAY','w');putR(lab(1),'HELIPAD ','w');F._o={};
    const act=arrRw(activePlan());for(let k=0;k<4;k++){const o=rw[F.pg*4+k];if(!o)break;const sel=o.v===arrRw(pl);put(row(k+1),0,'<'+o.t+(sel&&F.mod&&o.v!==act?' (SEL)':o.v===act?' (ACT)':''),sel?'g':'w');F._o['L'+(k+1)]=o}putR(row(6),'ARRIVAL>','w')},
  lsk(s,i){if(s==='R'&&i===6)return go('ARR');const o=F._o[s+i];if(!o)return;const pl=pend();const A=ap(pl.route.dst);const x=(A.iac||[]).find(q=>q.n===pl.proc.app);
    if(x&&x.rw!==o.v){pl.proc.app='';if(!pl.proc.star)pl.proc.arrMode='star'}F.arrSurf=o.v;go('ARR')}};
PAGES.APPR={draw(){const pl=plan(),A=ap(pl.route.dst);const sf=F.arrSurf;const o=(A&&A.iac||[]).filter(x=>!sf||String(x.rw)===String(sf)).map(x=>({t:appType(x.n).replace(/\s+/g,''),sub:x.rw,v:x.n,cop:isCop(x.n)}));pages(Math.max(1,Math.ceil(o.length/10)));
    title(pl.route.dst+' APPROACH',F.pg,F._pages);F._o={};
    for(let k=0;k<10;k++){const q=o[F.pg*10+k];if(!q)break;const side=k<5?'L':'R';const ln=1+(k%5);const on=q.v===pl.proc.app;
      const cl=on?(q.cop?'d':'g'):(q.cop?'d':'w');if(side==='L'){put(row(ln),0,'<'+pad(q.t,10).trimEnd(),cl);put(lab(ln+1),1,q.sub,cl)}else{putR(row(ln),pad(q.t,10).trimEnd()+'>',cl);putR(lab(ln+1),q.sub+' ',cl)}F._o[side+ln]=q}
    if(!o.length)put(row(1),1,'NONE','w');put(row(6),0,'<STAR','w');putR(row(6),'ARRIVAL>','w')},
  lsk(s,i){if(i===6)return go(s==='L'?'STAR':'ARR');const o=F._o[s+i];if(!o)return;const P=pend().proc;P.app=o.v;if(!P.star||P.arrMode!=='star')P.arrMode='full';F.arrSurf='';go('ATRANS')}};
function iafOf(pl){const G=window.PGEO&&PGEO[pl.route.dst]&&PGEO[pl.route.dst]['APP|'+pl.proc.app];if(!G||!G.F)return '';const f=G.F.find(f=>/^IAF/.test(String(f[3]||'')));return f?f[0]:''}
PAGES.ATRANS={draw(){const pl=plan(),P=pl.proc;title(pl.route.dst+' APPROACH TRANS');put(lab(1),1,'VECTORS','w');put(row(1),0,'<VECTORS'+(P.arrMode==='vec'?' (SEL)':''),P.arrMode==='vec'?'g':'w');
    const ia=iafOf(pl);put(row(2),1,ia||'FULL',P.arrMode!=='vec'?'g':'w');F._o={L2:{v:'full'}};put(row(6),0,'<STAR','w');putR(row(6),'ARRIVAL>','w')},
  lsk(s,i){const P=pend().proc;if(i===6)return go(s==='L'?'STAR':'ARR');if(s!=='L')return;if(i===1){P.arrMode='vec';go('ARR')}else if(i===2){P.arrMode=P.star?'star':'full';go('STAR')}}};
PAGES.STAR={draw(){const pl=plan(),A=ap(pl.route.dst);const o=(A&&A.star||[]).map(x=>({t:x[0].replace(/-RNAV$/,''),v:x[0]}));pages(Math.max(1,Math.ceil(o.length/10)));
    title(pl.route.dst+' STAR',F.pg,F._pages);F._o={};const sel=pl.proc.arrMode==='star'?pl.proc.star:'';
    for(let k=0;k<10;k++){const q=o[F.pg*10+k];if(!q)break;const side=k<5?'L':'R';const ln=1+(k%5);const on=q.v===sel;if(side==='L')put(row(ln),0,'<'+pad(q.t,10),on?'g':'w');else putR(row(ln),pad(q.t,10).trimEnd()+'>',on?'g':'w');F._o[side+ln]=q}
    if(!o.length)put(row(1),1,'NONE','w');put(row(6),0,'<SURFACE','w');putR(row(6),'ARRIVAL>','w')},
  lsk(s,i){if(i===6)return go(s==='L'?'ASURF':'ARR');const o=F._o[s+i];if(!o)return;const P=pend().proc;Object.assign(P,{star:o.v,starE:0,arrMode:'star'});
    const E=entriesFor(ap(plan().route.dst).star,o.v);go([...E.rw,...E.tr].length>1?'STRANS':'ARR')}};
PAGES.STRANS={draw(){const pl=plan();const E=entriesFor(ap(pl.route.dst).star,pl.proc.star);const all=[...E.rw,...E.tr];
    const o=all.map((e,k)=>({t:e[10]&&!/ARRIVAL/.test(e[10])?e[10]:(e[0]&&e[0].length?'RW'+e[0].join('/'):e[1][0]),v:k}));pages(Math.max(1,Math.ceil(o.length/10)));
    title(pl.route.dst+' STAR TRANS',F.pg,F._pages);F._o={};for(let k=0;k<10;k++){const q=o[F.pg*10+k];if(!q)break;const side=k<5?'L':'R';const ln=1+(k%5);const on=q.v===pl.proc.starE;if(side==='L')put(row(ln),0,'<'+pad(q.t,10),on?'g':'w');else putR(row(ln),pad(q.t,10).trimEnd()+'>',on?'g':'w');F._o[side+ln]=q}
    put(row(6),0,'<SURFACE','w');putR(row(6),'ARRIVAL>','w')},
  lsk(s,i){if(i===6)return go(s==='L'?'ASURF':'ARR');const o=F._o[s+i];if(!o)return;pend().proc.starE=o.v;go('ARR')}};

/* ---------- NAV INDEX・NAV IDENT・POSITION INIT ---------- */
PAGES.NAVX={draw(){pages(2);title('NAV INDEX',F.pg,2);
    if(F.pg===0){put(row(1),0,'<FPL LIST');putR(row(1),'FPL SEL>');put(row(2),0,'<WPT LIST');putR(row(2),'DATA BASE>');put(row(3),0,'<NAV IDENT');putR(row(3),'FLT SUM>');put(row(4),0,'<POS SENSORS');put(row(5),0,'<CROSS PTS');putR(row(5),'PATTERNS>');put(row(6),0,'<DEPARTURE');putR(row(6),'ARRIVAL>')}
    else{put(row(1),0,'<POS INIT');putR(row(1),'CONVERSION>');put(row(2),0,'<DATA LOAD');putR(row(2),'MAINTENANCE>')}},
  lsk(s,i){const k=s+i;if(F.pg===0){if(k==='L1')return go('FPLLIST',0);if(k==='R1'){X.conf=null;return go('FPLSEL')}if(k==='L2')return go('WPTLIST',0);if(k==='R2'){X.db=null;return go('DBW',0)}if(k==='R3')return go('FLTSUM');if(k==='L5')return go('XPTS');if(k==='L3')return go('IDENT');if(k==='L4')return go('POSS');if(k==='R5')return go('PATT');if(k==='L6')return openDep();if(k==='R6')return openArr();if(['L1','R1','L2','R2','R3','L5'].includes(k))return NA()}
    else{if(k==='L1')return go('POSI');if(k==='R1')return go('CONV',0);if(k==='L2')return go('DLOAD');if(k==='R2')return go('MAINT',0)}}};
PAGES.IDENT={draw(){title('NAV IDENT');const d=new Date();const mo=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
    const dt=x=>{const q=new Date(x+'T00:00:00Z');return isNaN(q)?'-----':String(q.getUTCDate()).padStart(2,'0')+mo[q.getUTCMonth()]+'/'+String(q.getUTCFullYear()).slice(2)};
    put(lab(1),1,'DATE','w');put(row(1),0,String(d.getUTCDate()).padStart(2,'0')+mo[d.getUTCMonth()]+String(d.getUTCFullYear()).slice(2),'c');putR(lab(1),'ACTIVE NDB ','w');
    let e='',n='';try{e=AIRAC_EFF;n=AIRAC_NEXT}catch(x){}putR(row(1),e?'~'+dt(e).slice(0,2)+'~'+dt(e).slice(2,5)+' ~'+dt(n).slice(0,2)+'~'+dt(n).slice(2,5)+'/'+dt(n).slice(-2):'-----','g');
    put(lab(2),1,'UTC','w');put(row(2),0,String(d.getUTCHours()).padStart(2,'0')+String(d.getUTCMinutes()).padStart(2,'0')+'~z~','c');
    {putR(lab(2),'NON-ACTIVE NDB ','w');const nx=n?new Date(new Date(n+'T00:00:00Z').getTime()+28*864e5).toISOString().slice(0,10):'';putR(row(2),n?'~'+dt(n).slice(0,2)+'~'+dt(n).slice(2,5)+' ~'+dt(nx).slice(0,2)+'~'+dt(nx).slice(2,5)+'/'+dt(nx).slice(-2)+'>':'-----','g')}
    put(lab(3),1,'SW','w');put(row(3),0,'EMU7.3','g');putR(lab(3),'NDB '+(e?e.slice(2,4)+e.slice(5,7):'----')+' JPN','w');putR(row(3),'AW139-JAPAN AIP','g');
    put(row(6),0,'<MAINTENANCE','w');putR(row(6),'POS INIT>','w');if(!F.posOk)put(row(6),W-9,'POS INIT>','b','s')},
  lsk(s,i){if(i===6){if(s==='R')go('POSI');else go('MAINT',0)}}};
// POSITION INIT（マニュアル 4-7・4-8）：LAST POS／近くの空港の基準点（REF WPT）／GPS 1 POS のどれかを LOAD
function refWpt(){if(F.refWpt&&F.refWpt.p)return F.refWpt;const base=F.lastPos||F.gpsPos;
  if(base){let best=null,bd=3;for(const k of Object.keys(DB)){const A=ap(k);if(!A||!A.p)continue;const d=gc(base,A.p);if(d<=bd){bd=d;best=k}}if(best)return {id:best,p:ap(best).p}}
  const pl=activePlan();const A=ap(pl.route.dep);return base?null:(A?{id:pl.route.dep,p:A.p}:null)}
// GPS のモード：位置が取れていて SBAS が ON なら D（DIFFERENTIAL）、OFF なら N（NAVIGATION）、取れていなければ null（ACQUISITION）。
// GPS 1 STATUS の MODE と PROGRESS 1/3 の GPS-D の表示をそろえる（実機の写真：DIFFERENTIAL のとき GPS-D）
function gpsMode(){return (F.src==='GPS'?F.gpsPos:F.pos)?(CFG().sbas===false?'N':'D'):null}
function gpsOne(){if(F.src==='GPS')return F.gpsPos||null;const L=legs();return L[0]&&L[0].pos?L[0].pos:null}
PAGES.POSI={draw(){title('POSITION INIT');const rw=refWpt();const g=gpsOne();const ld=k=>F.posLd===k?'(LOADED) ':'';
    put(lab(1),1,'LAST POS','w');putR(lab(1),ld(1),'g');put(row(1),0,F.lastPos?llTxt(F.lastPos):'--------------','c');if(F.lastPos)putR(row(1),'LOAD>','w');
    put(lab(2),1,(rw?rw.id:'')+' REF WPT','w');putR(lab(2),ld(2),'g');put(row(2),0,rw?llTxt(rw.p):'□□□□□','c');if(rw)putR(row(2),'LOAD>','w');
    put(lab(3),1,'GPS 1 POS','w');putR(lab(3),ld(3),'g');put(row(3),0,g?llTxt(g):'--------------','c');if(g)putR(row(3),'LOAD>','w');
    put(row(6),0,'<POS SENSORS','w');if(F.posOk)putR(row(6),'FLT PLAN>','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();
    if(s==='L'&&i===6)return go('POSS');if(s==='R'&&i===6&&F.posOk)return go('FPL',0);
    if(s==='L'&&i===2&&sp){if(sp==='*DELETE*'){F.refWpt=null;F.sp='';return draw()}const ll=llIn(sp);const q=ll?{p:ll}:placeIn(sp);if(!q)return msg(/^[NS]\d/.test(sp)?'INVALID ENTRY':'NOT IN DATA BASE');F.refWpt={id:ll?'':(q.def&&q.def!==sp?'':sp),p:q.p};F.sp='';return draw()}
    if(s!=='R'||i>3)return;const rw=refWpt();const p=i===1?F.lastPos:i===2?(rw&&rw.p):gpsOne();if(!p)return;
    if(F.src==='SIM'){simStop();F.pos=p.slice();F.act=1;F.dto=null;F.hs=null;F.os=null;F.hdgT=null}F.posOk=true;F.posLd=i;draw()}};
const llTxt=p=>{const f2=(v,P,d)=>{const a=Math.abs(v),D=Math.floor(a);let M=Math.round((a-D)*600)/10;let DD=D;if(M>=60){M=0;DD++}return P+String(DD).padStart(d,'0')+'°'+M.toFixed(1).padStart(4,'0')};return f2(p[0],p[0]>=0?'N':'S',2)+' '+f2(p[1],p[1]>=0?'E':'W',3);const f=(v,P,N,d)=>{const a=Math.abs(v),D=Math.floor(a),M=(a-D)*60;return P+String(D).padStart(d,'0')+'°'+M.toFixed(2).padStart(5,'0')};return f(p[0],p[0]>=0?'N':'S','',2)+' '+f(p[1],p[1]>=0?'E':'W','',3)};

/* ---------- 模擬の位置（エミュレーター専用） ---------- */
PAGES.SIM={draw(){title('POS SENSORS (EMU)');const p=F.pos;
    put(lab(1),1,'SOURCE','w');put(row(1),0,'<'+(F.src==='GPS'?'GPS (DEVICE)':'SIMULATOR'),'g');putR(lab(1),'SIM RATE ','w');putR(row(1),'X'+F.sim.x+'>','c');
    put(lab(2),1,'FMS POS','w');put(row(2),0,p?llTxt(p):'---------------','g');
    put(lab(3),1,'SIM GS','w');put(row(3),0,Math.round(gsNow())+'KT','c');if(F.src==='SIM')putR(row(3),(F.sim.run?'STOP':'START')+'>',F.sim.run?'a':'g');
    if(F.src==='SIM')putR(row(4),'TO ORIGIN>','w');
    put(lab(5),1,'TO WPT','w');const L=legs();put(row(5),0,L[F.act]?L[F.act].id:'----','m');
    put(row(6),0,'<NAV INDEX','w');putR(row(6),'PROGRESS>','w')},
  lsk(s,i){const k=s+i;if(k==='L1'){F.src=F.src==='GPS'?'SIM':'GPS';saveF();srcApply();draw();return}
    if(k==='R1'){F.sim.x={1:4,4:16,16:64,64:128,128:256,256:1}[F.sim.x]||1;draw();return}
    if(k==='L3'){const v=+F.sp;if(F.sp&&v>=30&&v<=300){F.sim.gs=v;F.sp='';draw()}else if(F.sp)msg('INVALID ENTRY');return}
    if(k==='R3'&&F.src==='SIM'){if(!F.sim.run&&needPos())return;F.sim.run?simStop():simStart();draw();return}
    if(k==='R4'&&F.src==='SIM'){simReset();return}
    if(k==='L6')return go('NAVX',0);if(k==='R6')return go('PROG',0)}};

/* ---------- PROGRESS（マニュアル 10-1〜10-4） ---------- */
function fuelAt(min){const fob=+PV.get('fob')||0,ff=+PV.get('ff')||0;if(!fob||!ff)return null;return toU(fob-burned-ff*min/60)}
// RNP の優先順（FMS マニュアル 8-9）：操縦士の手入力 → データベースの手順の値 → 操縦士が入れた飛行段階の値 → 既定値
const RNPD={dep:1,arr:1,app:0.3,rad:0.5,enr:2,rem:4,mis:1};
const rnpPh=k=>{const P=F.rnpP||{};return P[k]!=null?P[k]:RNPD[k]};
function rnpLeg(L,i){const l=L[i];if(!l)return rnpPh('enr');if(l.seg==='APP'){const o=minSel(activePlan());if(o&&o.rnp)return o.rnp;return rnpPh('app')}if(l.seg==='MISS')return rnpPh('mis');if(l.seg==='SID'||(i<=2&&l.seg!=='STAR'&&!F.pos))return rnpPh('dep');if(l.seg==='STAR')return rnpPh('arr');return rnpPh('enr')}
function rnpNow(L){if(F.mot)return null;if(F.rnpM)return F.rnpM;return rnpLeg(L,F.act)}
// 手入力の RNP の自動取り消し（8-10）：次の区間の RNP が小さいと、手前で PILOT RNP CANCEL NEXT WP、その区間に入ると取り消して PILOT RNP CANCELLED
function rnpChk(L){if(!F.rnpM||F.mot)return;const a=rnpLeg(L,F.act);if(a<F.rnpM){F.rnpM=null;F.rnpW=null;saveF();msg('PILOT RNP CANCELLED');return}
  const to=L[F.act],n=L[F.act+1];if(!to||!to.pos||!n||!F.pos)return;const d=gc(F.pos,to.pos),gs=Math.max(60,gsNow());if(d/gs*60<=2&&rnpLeg(L,F.act+1)<F.rnpM&&F.rnpW!==to.id){F.rnpW=to.id;msg('PILOT RNP CANCEL NEXT WP')}}
PAGES.PROG={draw(){pages(3);title('PROGRESS',F.pg,3);const L=legs();const gs=gsNow();const rem=F.posOk?remain(L,F.pos):{to:null,next:null,tot:null};
    if(F.pg===0){putR(lab(1),'DIST  ETE  FUEL','w');put(lab(1),1,'TO','w');put(lab(2),1,'NEXT','w');put(lab(3),1,'DEST','w');
      const line=(r,id,d,k)=>{put(row(r),0,pad(id||'----',6),k);if(d!=null){const m=d/gs*60;const f=fuelAt(m);putR(row(r),nm(d).padStart(5)+' '+etef(m)+' '+(f==null?'---':String(f)).padStart(4),'w')}};
      line(1,L[F.act]&&L[F.act].id,rem.to,'m');line(2,L[F.act+1]&&L[F.act+1].id,rem.next,'w');line(3,activePlan().route.dst,rem.tot,'w');
      put(lab(5),1,(gpsMode()==='D'?'GPS-D ':'GPS   ')+'RNP='+(rnpNow(L)==null?'----':rnpNow(L).toFixed(2))+' EPU=0.05','g');{const c=closestNav(F.pos,1)[0];const n1=F.nav1||(c&&c.id),n2=F.nav2||(c&&c.id);const fq=id=>{const q=id&&navFreq(id,F.pos);return q?q.f:'---.--'};put(row(5),0,(F.nav1?' ':'~A~')+(n1||'----')+' '+fq(n1),'g');putR(row(5),(F.nav2?' ':'~A~')+(n2||'----')+' '+fq(n2),'g')}
      put(row(6),0,'<NAV 1','w');put(row(6),6,'<--SELECT-->','w');putR(row(6),'NAV 2>','w')}
    else if(F.pg===1){const Fm=fmsSet();const L2=L;const crzFt=lvlFt(PV.get('lvl'))||5000;const ph=phase(L2,rem);
      const spd=ph==='CLB'?(PV.get('clb')||'---'):ph==='DES'?(PV.get('dsc')||'---'):(PV.get('crz')||casFromTas(+PV.get('tas')||120,crzFt));
      put(lab(1),1,'SPD/ALT CMD','w');put(row(1),0,spd+'/'+(crzFt>=14000?'FL'+String(crzFt/100).padStart(3,'0'):crzFt),'c');
      const tt=tocTod(L2,rem,crzFt);put(lab(2),1,'TOC','w');put(row(2),0,tt.toc,'c');put(lab(3),1,'TOD','w');put(row(3),0,tt.tod,'c');
      const fq=(+PV.get('fob'))?toU(+PV.get('fob')-burned):null;putR(lab(2),'FUEL QTY ','w');putR(row(2),fq==null?'----':String(fq),'c');
      putR(lab(3),'GROSS WT ','w');const gw=grossWt(fq);putR(row(3),gw==null?'-----':String(gw),'c');put(row(6),0,'<RNP','w');putR(row(6),'VNAV DATA>','w')}
    else{put(lab(1),1,'XTK ERROR','w');put(row(1),0,rem.xtk==null?'----':(rem.xtk>0?'R':'L')+(Math.abs(rem.xtk)<1?Math.abs(rem.xtk).toFixed(2):Math.abs(rem.xtk).toFixed(1))+'~NM~','g');
      putR(lab(1),'OFFSET ','w');putR(row(1),F.ofs?F.ofs.replace(/NM$/,'~NM~'):'- --.-~NM~','c');
      const tr=trackNow(L);put(lab(2),1,'TRACK  DRIFT    HDG','w');put(row(2),0,tr==null?'---°':cT(tr),'g');put(row(2),9,'0°','g');putR(row(2),tr==null?'---°':cT(tr),'g');
      put(lab(3),1,'WIND        -->    GS','w');{const w=windNow();if(w&&tr!=null){put(row(3),0,d3(w.d)+'~T~/'+String(w.s).padStart(2,'0'),'g');const rel=(w.d-tr)*Math.PI/180;const hw=Math.round(w.s*Math.cos(rel)),xw=Math.round(w.s*Math.sin(rel));put(row(3),8,(hw>=0?'↓':'↑')+Math.abs(hw)+' '+Math.abs(xw),'g');const dr=Math.round(Math.asin(Math.max(-1,Math.min(1,w.s*Math.sin(rel)/Math.max(40,+PV.get('tas')||120))))*180/Math.PI);put(row(2),9,Math.abs(dr)+'°','g');putR(row(2),cT((tr+dr+360)%360),'g')}else put(row(3),0,'---~T~/--','c')}putR(row(3),String(Math.round(gs)),'g');
      put(row(6),0,'<AIR DATA','w');putR(row(6),'FLT SUM>','w')}},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();
    if(F.pg===0&&s==='L'&&(i===1||i===2)&&sp){const L=legs();const k=L.findIndex((l,q)=>q>=F.act&&l.id===sp);if(k<0)return msg('NOT IN FLT PLAN');F.sp='';return msg(sp+' '+nm(cumDist(L)[k])+'NM')}
    if(F.pg===2&&s==='R'&&i===1&&sp){if(sp==='*DELETE*'){F.ofs='';F.ofsW=false;F.sp='';return draw()}if(!/^[LR]\d{1,2}(\.\d)?$/.test(sp))return msg('INVALID ENTRY');if(!ofsAllowed())return msg('INVALID ENTRY');F.ofs=sp[0]+(+sp.slice(1)).toFixed(1)+'NM';F.ofsW=false;F.sp='';return draw()}
    if(i===6){const k=F.pg+s;if(k==='0L'||k==='0R'){X.nv=s==='L'?1:2;return go('NAVT')}if(k==='1L'){X.rnpPend=null;return go('RNPS')}if(k==='1R')return go('VNAVD');if(k==='2L')return go('AIRD');if(k==='2R')return go('FLTSUM')}}};
function phase(L,rem){const tt=tocTodN(L,rem,lvlFt(PV.get('lvl'))||5000);if(tt.toc!=null&&tt.toc>0)return 'CLB';if(tt.tod!=null&&tt.tod<=0)return 'DES';return 'CRZ'}
// 上昇・降下の点（TOC/TOD）。経路の線（旋回込み）に沿った出発からの距離で求める
function vprof(L){const sp=staticPath(L);if(!sp||sp.pts.length<2)return null;const pts=sp.pts;const cum=[0];for(let k=1;k<pts.length;k++)cum[k]=cum[k-1]+gc(pts[k-1],pts[k]);
  const legD=i=>sp.seq[i]!=null?cum[sp.seq[i]]:null;const pl=activePlan();const A=ap(pl.route.dep),B=ap(pl.route.dst);const crz=lvlFt(PV.get('lvl'))||5000;const gs=+PV.get('tas')||120;
  const roc=+S.perf.roc||1000;const ang=+(PV.get('ang')||3);const k1=roc*60/gs,k2=6076*Math.tan(ang*Math.PI/180);const e0=A?A.e||0:0;
  const altNum=l=>{const v=(F.vc[l.id]&&F.vc[l.id].alt)||l.alt;if(!v)return null;const m=String(v).match(/^(FL)?(\d+)/);return m?(m[1]?+m[2]*100:+m[2]):null};
  let tgt=null;for(let i=1;i<L.length;i++){const l=L[i];if(l.seg==='MISS')break;if(!/STAR|APP/.test(l.seg))continue;const a=altNum(l);if(a!=null&&a<crz&&legD(i)!=null){tgt={d:legD(i),a};break}}
  if(!tgt){const k=L.findIndex(l=>l.seg==='MISS');const last=(k>0?k:L.length)-1;if(B&&legD(last)!=null)tgt={d:legD(last),a:(B.e||0)+50}}
  let tocD=A?Math.max(0,(crz-e0)/k1):null;let todD=tgt?tgt.d-(crz-tgt.a)/k2:null;
  if(tocD!=null&&todD!=null&&todD<tocD){const x=(tgt.a+tgt.d*k2-e0)/(k1+k2);tocD=todD=Math.max(0,x)}
  const at=d=>{if(d==null||d<0)return null;for(let k=1;k<pts.length;k++)if(cum[k]>=d){const f=(d-cum[k-1])/Math.max(1e-6,cum[k]-cum[k-1]);return [pts[k-1][0]+(pts[k][0]-pts[k-1][0])*f,pts[k-1][1]+(pts[k][1]-pts[k-1][1])*f]}return null};
  let flown=0;if(flying()&&F.pos&&L[F.act]&&L[F.act].pos&&legD(F.act)!=null)flown=Math.max(0,legD(F.act)-gc(F.pos,L[F.act].pos));
  return {tocD,todD,flown,at}}
function tocTodN(L,rem,crzFt){const v=vprof(L);if(!v)return {toc:null,tod:null};return {toc:v.tocD!=null?v.tocD-v.flown:null,tod:v.todD!=null?v.todD-v.flown:null}}
function vMarks(L,P,cls,fs){const v=vprof(L);if(!v)return '';let s='';[['TOC',v.tocD],['TOD',v.todD]].forEach(([n,d])=>{if(d==null||d<=v.flown)return;if(n==='TOD'&&v.tocD===v.todD&&d===v.tocD)n='TOC/TOD';if(n==='TOC/TOD'&&s)return;const q0=v.at(d);if(!q0)return;const q=P(q0);
  s+=`<circle cx="${q[0]}" cy="${q[1]}" r="${fs*0.32}" class="vm"/><path d="M${q[0]-fs*0.23},${q[1]-fs*0.23}L${q[0]+fs*0.23},${q[1]+fs*0.23}M${q[0]+fs*0.23},${q[1]-fs*0.23}L${q[0]-fs*0.23},${q[1]+fs*0.23}" class="vm"/><text x="${q[0]-fs*0.55}" y="${q[1]}" class="${cls}" font-size="${fs*1.05}" text-anchor="end" dominant-baseline="central">${n}</text>`});return s}
function tocTod(L,rem,crzFt){const n=tocTodN(L,rem,crzFt);const gs=gsNow();const f=d=>d==null?'-----':d<=0?'PAST':nm(d)+'NM/'+etef(d/gs*60);return {toc:f(n.toc),tod:f(n.tod)}}
function grossWt(fq){const Fm=fmsSet();const g=k=>+(PV.get(k)||0);if(!PV.get('bow')||fq==null)return null;return Math.round(g('bow')+fq+g('pil')+g('row')+g('bag')+g('hook')+g('str'))}
function trackNow(L){const l=L[F.act];if(!l||!l.pos||!F.pos||gc(F.pos,l.pos)<0.05)return l&&l.crs!=null?l.crs:null;return magOf(crs(F.pos,l.pos),mv(activePlan()))}

/* ---------- PERF（マニュアル 3-7・4-16〜4-19） ---------- */
PAGES.PERFX={draw(){title('PERF INDEX');put(row(1),0,'<PERF INIT');putR(row(1),'FUEL MGT>');put(row(2),0,'<TAKEOFF');putR(row(2),'LANDING>');put(row(3),0,'<PERF PLAN');putR(row(3),'APPRCH SPD>');put(row(4),0,'<PERF DATA')},
  lsk(s,i){const k=s+i;if(k==='L1')return go('PINIT',0);if(k==='R2')return go('LAND');if(k==='R3'){X.aret='PERFX';X.aretPg=0;return go('APPSPD',0)}if(k==='R1')return go('FUELMGT',0);if(k==='L2')return go('TAKEOFF',0);if(k==='L3')return go('PPLAN',0);if(k==='L4')return go('PDATA',0)}};
PAGES.PINIT={draw(){pages(3);const u=U();
    if(F.pg===0){title('PERFORMANCE INIT',0,3);put(lab(1),1,'ACFT TYPE','w');put(row(1),0,'AW139','c');putR(lab(1),'TAIL # ','w');putR(row(1),pad(S.fpl.id||'-------',8),'c');
      put(lab(2),1,'PERF MODE','w');put(row(2),0,F.pmode||'PILOT SPD/FF','c');putR(row(2),'OR>','w')}
    else if(F.pg===1){title('PERFORMANCE INIT-'+(u==='KG'?'KG':'LB'),1,3);const crzFt=lvlFt(PV.get('lvl'))||null;
      put(lab(1),1,'CLIMB','w');put(row(1),0,String(PV.get('clb')||'---'),'c');
      put(lab(2),1,'CRUISE','w');put(row(2),0,String(PV.get('crz')||(PV.get('tas')?casFromTas(+PV.get('tas'),crzFt||0):'---')),'c');putR(lab(2),'CRZ FF ','w');putR(row(2),String(toU(PV.get('ff'))||'---'),'c');
      put(lab(3),1,'DESCENT','w');put(row(3),0,(PV.get('dsc')||'---')+'/'+(+(PV.get('ang')||3)).toFixed(1)+'°','c');
      putR(lab(4),'INIT CRZ ALT ','w');putR(row(4),crzFt?String(crzFt):'-----','c');
      put(lab(5),1,'CRZ WINDS  AT ALTITUDE','w');const w=String(PV.get('wind')||'').match(/^(\d{1,3})\/(\d{1,3})$/);put(row(5),0,w?w[1].padStart(3,'0')+'T/'+w[2].padStart(2,'0'):'000T/00','c');putR(row(5),crzFt?String(crzFt).padStart(4,'0'):'0000','c');
      put(row(6),0,'<APP/GA SPD','w')}
    else{title('PERFORMANCE INIT-'+(u==='KG'?'KG':'LB'),2,3);const v=k=>PV.get(k)?String(PV.get(k)):'----';const fq=(+PV.get('fob'))?toU(+PV.get('fob')-burned):null;
      put(lab(1),1,'BOW','w');put(row(1),0,v('bow'),'c');putR(lab(1),'BASIC CG ','w');putR(row(1),PV.get('bcg')?String(PV.get('bcg'))+(u==='KG'?'M':'IN'):'-----','c');
      put(lab(2),1,'FUEL (GAUGE)','w');put(row(2),0,fq==null?'----':String(fq),'c');putR(lab(2),'STR F/A ','w');putR(row(2),v('str'),'c');
      put(lab(3),1,'PILOTS','w');put(row(3),0,v('pil'),'c');putR(lab(3),'ROW1/2/3 ','w');putR(row(3),v('row'),'c');
      put(lab(4),1,'BAGGAGE','w');put(row(4),0,v('bag'),'c');putR(lab(4),'HOIST/HOOK ','w');putR(row(4),v('hook'),'c');
      put(lab(5),1,'GROSS WT','w');const gw=grossWt(fq);put(row(5),1,gw==null?'-----':String(gw),'c');putR(lab(5),'CG ','w');putR(row(5),'-----','c');
      putR(row(6),'CONFIRM INIT>','b','s')}},
  lsk(s,i){const k=s+i;const sp=F.sp.trim().toUpperCase();
    if(F.pg===0&&k==='R2'){F.pmode=(F.pmode||'PILOT SPD/FF')==='PILOT SPD/FF'?'CURRENT GS/FF':'PILOT SPD/FF';return draw()}
    if(F.pg===1&&k==='L6'){X.aret='PINIT';X.aretPg=1;return go('APPSPD',0)}if(F.pg===2&&k==='R6'){F.perfOk=true;saveF();return go('FPL',0)}
    if(!sp)return;const del=sp==='*DELETE*';
    const num=(lo,hi)=>{const n=+sp;if(!(n>=lo&&n<=hi))throw 0;return Math.round(n)};
    try{if(F.pg===1){if(k==='L1')PV.set('clb',del?'':String(num(40,200)));
        else if(k==='L2')PV.set('crz',del?'':String(num(40,200)));
        else if(k==='R2')PV.set('ff',String(Math.round(fromU(num(10,5000)))));
        else if(k==='L3'){const m=sp.match(/^(\d{2,3})?(?:\/(\d(?:\.\d)?))?$/);if(!m||(!m[1]&&!m[2]))throw 0;if(m[1]){const v=+m[1];if(v<40||v>200)throw 0;PV.set('dsc',String(v))}if(m[2]){const a=+m[2];if(a<1||a>6)throw 0;PV.set('ang',a.toFixed(1))}}
        else if(k==='R4'){const v=sp.replace(/^FL/,'');if(!/^\d{2,5}$/.test(v))throw 0;const ft=v.length<=3&&sp.startsWith('FL')?+v*100:+v;if(ft<500||ft>25000)throw 0;PV.set('lvl',ft>=14000?'F'+String(ft/100).padStart(3,'0'):'A'+String(Math.round(ft/100)).padStart(3,'0'))}
        else if(k==='L5'){const m=sp.replace(/T/,'').match(/^(\d{1,3})\/(\d{1,3})$/);if(!m)throw 0;PV.set('wind',(+m[1])+'/'+(+m[2]))}
        else throw 0}
      else if(F.pg===2){const map={L1:'bow',R1:'bcg',R2:'str',L3:'pil',R3:'row',L4:'bag',R4:'hook'};
        if(k==='L2')PV.set('fob',String(Math.round(fromU(num(0,5000)))));else if(map[k])PV.set(map[k],del?'':(k==='R1'?String(+sp):String(num(0,9000))));else throw 0}
      else throw 0;F.sp='';draw()}catch(e){msg('INVALID ENTRY')}}};
PAGES.APPSPD={draw(){pages(2);const v=k=>PV.get(k);
    if(F.pg===0){title('APPROACH SPEED',0,2);put(lab(1),1,'INIT SPEED','w');put(row(1),0,(v('app')||'---')+' ~KTS~','c');putR(row(1),'RETURN>','w');put(lab(2),1,'INIT DIST','w');put(row(2),0,(+(v('appd')||15)).toFixed(1)+' ~NM~','c');
      put(lab(3),1,'FINAL SPEED','w');put(row(3),0,(v('appf')||'---')+' ~KTS~','c');put(lab(4),1,'FINAL DIST','w');put(row(4),0,(+(v('appfd')||0.5)).toFixed(1)+' ~NM~','c');put(row(6),0,'<VNAV DATA','w')}
    else{title('GO-AROUND SPEEDS',1,2);put(lab(1),1,'SPEED','w');put(row(1),0,String(v('ga')||'---'),'c');putR(row(1),'RETURN>','w')}},
  lsk(s,i){const k=s+i;if(k==='R1')return go(X.aret||'PERFX',X.aretPg||0);if(k==='L6'&&F.pg===0)return go('VNAVD');const sp=F.sp.trim();if(!sp)return;const del=sp==='*DELETE*';const v=+sp;
    const key=F.pg===0?{L1:'app',L2:'appd',L3:'appf',L4:'appfd'}[k]:{L1:'ga'}[k];if(!key)return msg('INVALID ENTRY');
    if(!del){const ok=/d$/.test(key)?(v>0&&v<=50):(v>=40&&v<=200);if(!ok)return msg('INVALID ENTRY')}PV.set(key,del?'':(/d$/.test(key)?v.toFixed(1):String(Math.round(v))));F.sp='';draw()}};
PAGES.LAND={draw(){title('LANDING',0,2);const pl=activePlan();const B=ap(pl.route.dst);const rw=arrRw(pl);const r=rw&&B?rwyOf(pl.route.dst,rw):null;
    put(lab(1),1,'RUNWAY     HDG  LENGTH','w');put(row(1),0,r?pad(rw+' '+pl.route.dst,9):(pl.route.dst||'----'),'c');if(r){put(row(1),10,d3(magOf(r.b,mv(pl)))+'°','c');putR(row(1),String(Math.round(r.l*3.281)),'c')}
    let m=null;try{m=wxFor(pl.route.dst).metar}catch(e){}const t=m?tempOf(m.raw):null;
    put(lab(2),1,'OAT<---SURFACE--->WIND','w');put(row(2),0,t==null?'---°C':(t>=0?'+':'')+t+'°C','c');if(m&&m.wind)putR(row(2),(m.wind.dir==null?'VRB':d3(m.wind.dir))+'°/'+m.wind.spd,'c');else putR(row(2),'---°/--','c');
    put(lab(3),1,'P ALT/B SET','w');const q=m&&(m.raw||'').match(/\sQ(\d{4})/);put(row(3),0,q?'----/'+q[1]:'----/----','c');putR(lab(3),'ELEV ','w');putR(row(3),B?String(Math.round(B.e||0)).padStart(4,'0'):'----','c');
    if(CFG().tc)put(row(5),0,'<TEMP COMP','w');putR(row(5),'ARRIVAL>','w');put(row(6),0,'<DESCENT','w');putR(row(6),'FLT PLAN>','w')},
  lsk(s,i){const k=s+i;if(k==='R5')return openArr();if(k==='R6')return go('FPL',0);if(k==='L5'||k==='L6')return NA()}};

/* ---------- MENU（エミュレーターの設定）・RADIO ---------- */
// MCDU MENU（マニュアル 3-11：整備と状態の情報へ入るページ）
PAGES.MENU={draw(){title('MCDU MENU');put(row(1),0,'<FMS 1','w');put(lab(1),1,'ACTIVE','g');put(row(2),0,'<DATALINK','w');put(row(3),0,'<FMS MAINTENANCE','w');put(row(4),0,'<NAV IDENT','w');put(row(5),0,'<MCDU MAINTENANCE','w')},
  lsk(s,i){if(s!=='L')return;if(i===1)go('FPL',0);else if(i===2)go('DLK');else if(i===3)go('MAINT',0);else if(i===4)go('IDENT');else if(i===5)go('MCDUM')}};
PAGES.MCDUST={draw(){title('MCDU STATUS');put(lab(1),1,'MCDU','w');put(row(1),0,'MCDU 1  NORMAL','g');put(lab(2),1,'FMS','w');put(row(2),0,'FMS 1   '+(F.opm||'SINGLE'),'g');put(lab(3),1,'DISPLAY','w');put(row(3),0,'BRT AUTO','g');put(row(6),0,'<RETURN','w')},
  lsk(s,i){if(s==='L'&&i===6)go('MCDUM')}};
PAGES.MSG={draw(){title('MESSAGES');F.msgs.slice(0,5).forEach((m,k)=>{put(row(k+1),0,pad(m.t,18),'w');putR(lab(k+1),new Date(m.at).toISOString().slice(11,16)+'Z ','w')});if(!F.msgs.length)put(row(1),0,'NO MESSAGES','w');
    put(row(6),0,'<FLT PLAN');putR(row(6),'CLEAR>')},
  lsk(s,i){if(i===6){if(s==='L')go('FPL',0);else{F.msgs=[];draw()}}}};
PAGES.HELP={draw(){title('KEY HELP');const t=['WPT: TYPE + LSK(INSERT)','AWY: Y11.AGRIS + LSK','DEL + LSK = DELETE','ALT: /9000A + RIGHT LSK','DIR + LSK = DIRECT TO','HOLD: DIR,<PATTERN,<HOLD','PBD: RYUTO/270/8 + LSK','P//D: RYUTO//8 + LSK',' ON RYUTO LINE: BEFORE',' LATER LINE: AFTER (EST)'];
    t.forEach((x,k)=>put(1+k,0,x,'w'));put(row(6),0,'<FLT PLAN')},lsk(s,i){if(i===6&&s==='L')go('FPL',0)}};
PAGES.RADIO={draw(){title('RADIO');putC(row(2),'NOT AVAILABLE','a');putC(row(3),'IN EMULATOR','a')},lsk(){}};
function toggleLink(){if(F.link){F.own=appPlan();F.link=false}else{F.link=true}F.mod=null;saveF();draw();
  toast(F.link?'FMS の計画をアプリの計画と連動させました':'FMS の計画を練習用に切り離しました（アプリの計画は変わりません）')}

/* ---------- その他のページ（マニュアルの各章に合わせた画面。データがないものは推定・空欄） ---------- */
const X={};                                   // ページ間の受け渡し
const navaids=()=>Object.entries(NAV.F).filter(([k,v])=>v[2]===1&&/^[A-Z]{2,3}$/.test(k));
// 無線施設の周波数（アプリに入っている AIP の飛行場の無線施設だけ。ない局は ---.--）
function navFreq(id,p){try{const L=(typeof AIPX!=='undefined'&&AIPX.nav||[]).filter(x=>x[0]===id&&x[4]);if(!L.length)return null;let b=L[0];if(p&&L.length>1){let bd=1e9;L.forEach(x=>{const d=gc(p,[x[2],x[3]]);if(d<bd){bd=d;b=x}})}return {f:(+b[4]).toFixed(2),ch:b[5]||'',k:b[1]}}catch(e){return null}}
function navByFreq(f,p){try{const L=(AIPX.nav||[]).filter(x=>x[4]&&Math.abs(+x[4]-f)<0.001);if(!L.length)return null;let b=L[0],bd=1e9;if(p)L.forEach(x=>{const d=gc(p,[x[2],x[3]]);if(d<bd){bd=d;b=x}});return b[0]||null}catch(e){return null}}
function navTune(n,id){const q=navFreq(id,F.pos);F['nav'+n]=id;F.radio['nav'+n]=q?q.f:'---.--';saveF();return q}
function closestNav(p,n){if(!p)return [];return navaids().map(([k,v])=>({id:k,p:[v[0],v[1]],d:gc(p,[v[0],v[1]])})).sort((a,b)=>a.d-b.d).slice(0,n)}
const mvTxt=v=>Math.abs(Math.round(v))+'°'+(v<0?'W':'E');
// 緯度経度の入力（マニュアル 12-1 の表）：緯度と経度を続けて書く。例 N3757.3E13906.7、N50W50。
// 桁は左から度・分の順に詰める：N1→1°、N12→12°、N123→12°30′、N1234→12°34′、N1234.56／W1→1°、W123→123°、W1234→123°40′、W12345.67
const llIn=t=>{const m=String(t).replace(/\s/g,'').match(/^([NS])(\d{1,4})(\.\d{1,2})?([EW])(\d{1,5})(\.\d{1,2})?$/);if(!m)return null;
  const part=(d,dec,dd)=>{if(dec&&d.length!==dd+2)return null;if(d.length<=dd)return [+d,0];if(d.length===dd+1)return [+d.slice(0,dd),+d[dd]*10];return [+d.slice(0,dd),+(d.slice(dd)+(dec||''))]};
  const a=part(m[2],m[3],2),o=part(m[5],m[6],3);if(!a||!o||a[1]>=60||o[1]>=60)return null;
  const la=(a[0]+a[1]/60)*(m[1]==='S'?-1:1),lo=(o[0]+o[1]/60)*(m[4]==='W'?-1:1);return Math.abs(la)>90||Math.abs(lo)>180?null:[la,lo]};
// 場所の入力：fix・空港・緯度経度・P/B/D（場所/方位/距離）・P/B/P/B
function placeIn(t){t=String(t).toUpperCase().trim();const ll=llIn(t);if(ll)return {p:ll,def:t};
  const one=s=>{const A=ap(s);if(A&&A.p)return A.p;const q=fixPos(s);return q||null};
  const v=mv(activePlan());let m=t.match(/^([A-Z0-9]{2,5})\/(\d{1,3}(?:\.\d)?)(T)?\/(\d{1,3}(?:\.\d+)?)$/);
  if(m){const a=one(m[1]);if(!a)return null;const b=(+m[2]+(m[3]?0:v)+360)%360;return {p:dest(a,b,+m[4]),def:t}}
  m=t.match(/^([A-Z0-9]{2,5})\/(\d{1,3})(T)?\/([A-Z0-9]{2,5})\/(\d{1,3})(T)?$/);
  if(m){const a=one(m[1]),c=one(m[4]);if(!a||!c)return null;const b1=(+m[2]+(m[3]?0:v)+360)%360,b2=(+m[5]+(m[6]?0:v)+360)%360;const x=isect(a,b1,c,b2);return x?{p:x,def:t}:null}
  const p=one(t);return p?{p,def:''}:null}
// 2 本の方位線の交点（局所の平面で計算）
function isect(a,b1,c,b2){const k=Math.cos(a[0]*Math.PI/180);const cx=(c[1]-a[1])*60*k,cy=(c[0]-a[0])*60;const R=Math.PI/180;
  const d1=[Math.sin(b1*R),Math.cos(b1*R)],d2=[Math.sin(b2*R),Math.cos(b2*R)];const den=d1[0]*d2[1]-d1[1]*d2[0];if(Math.abs(den)<1e-6)return null;
  const t=(cx*d2[1]-cy*d2[0])/den;if(t<0)return null;return [a[0]+d1[1]*t/60,a[1]+d1[0]*t/(60*k)]}
// 操縦士の waypoint（航法データに加え、ルートにも使える）
F.pw=F.pw||{};
function pwApply(){try{for(const [k,v] of Object.entries(F.pw))NAV.F[k]=[v.p[0],v.p[1],0]}catch(e){}}
function pwAdd(id,p,def,tmp){F.pw[id]={p,def:def||'',tmp:!!tmp};pwApply();saveF()}
// 手順（SID・STAR・進入）の fix の前に waypoint を入れる（航空路の区間と同じように、手順の中でも挿入できる）
// 地点//距離の *PDxx を作って、計画の線上の正しい区間に入れる
function pdInsert(L,li,place,dist,alt){const pi=L.findIndex((l,k)=>k<=li&&l.id===place&&l.pos);if(pi<0)return msg('NOT IN FLT PLAN');const before=pi===li;
  // 計画の線（waypoint を直線で結んだ線）に沿って距離を測る
  let k=pi,rem=dist,pt=null,seg=-1;
  if(before){for(k=pi;k>=1&&rem>=0;k--){const a=L[k].pos,b=L[k-1].pos;if(!a||!b)break;const d=gc(a,b);if(rem<=d){pt=dest(a,crs(a,b),rem);seg=k;break}rem-=d}}
  else{for(k=pi;k<L.length-1;k++){const a=L[k].pos,b=L[k+1].pos;if(!a||!b)break;const d=gc(a,b);if(rem<=d){pt=dest(a,crs(a,b),rem);seg=k+1;break}rem-=d}}
  if(!pt)return msg('INTERSECTION NOT FOUND');
  const id=tmpWpt('PD',pt,place+'//'+dist);F.sp='';if(alt){const v=parseVC('/'+alt.replace(/^\//,''));if(v){F.vc[id]=Object.assign(F.vc[id]||{},v);saveF()}}
  const t=L[seg];let ok=false;
  if(t.seg==='ENR'&&t.ei!=null)ok=edit(pl=>enrInsert(pl,t.ei,id));
  else if(seg===L.slot&&slotIsEntry(L,seg)){const lastSid=L.filter(x=>x.seg==='SID').pop();ok=edit(pl=>enrInsert(pl,enrList(pl.route.rte).length,id,lastSid&&lastSid.id))}
  else if(t.seg==='DEST'){const lastSid=L.filter(x=>x.seg==='SID').pop();ok=edit(pl=>enrInsert(pl,enrList(pl.route.rte).length,id,lastSid&&lastSid.id))}
  else{ok=procPin(t,id);draw()}
  if(!ok)return msg('INVALID ENTRY');
  // 地点と *PD の間に別の waypoint があるときは知らせる（Honeywell の CHECK *PD PLACEMENT）
  if(Math.abs(seg-pi)>1)msg('CHECK *PD PLACEMENT');return true}
// FPL の「到着の最初の行」に入れるとき：その行が STAR の入口なら航空路の最後に足す。
//  STAR の入口が航空路の最後の fix と同じでまとまっているとき（例：TERAD）は、その行（2 番目の fix）の前に手順の中として入れる
function slotIsEntry(L,li){const l=L[li];if(!l||l.seg==='DEST')return true;const p=L[li-1];if(!p||!p.pos)return true;
  try{const pl=activePlan();const st=withPlan(pl,()=>{const C=routeCalc();return C&&C.arr&&C.arr.fixes&&C.arr.fixes[0]});return !(st&&st===p.id&&st!==l.id)}catch(e){return true}}
function procPin(l,id){if(!l||l.tmp||!/SID|STAR|APP|MISS/.test(l.seg))return false;const pl0=activePlan(),P0=pl0.proc||{};const pk=[pl0.route.dep,pl0.route.dst,P0.sid,P0.star,P0.app].join('|');
  if(F.pinsKey!==pk){F.pins={};F.pinsKey=pk}F.pins=F.pins||{};(F.pins[l.id]=F.pins[l.id]||[]).push(id);saveF();return true}
// 手順（SID・STAR・進入・復行）の waypoint の削除（マニュアル 4-?「計画は DEL キーで1つずつ消せる」）。前後の waypoint を直接つなぐ（推定）。
// 滑走路・MAPt・目的地は消さない（進入の誘導の基準になるため。INVALID DELETE）。手順を選び直すと元に戻る（挿入した fix と同じ扱い）
function procDelOk(l){return !!l&&!l.tmp&&/SID|STAR|APP|MISS/.test(l.seg)&&!/^RW\d/.test(l.id)&&l.role!=='MAPt'}
function procDel(l){const pl0=activePlan(),P0=pl0.proc||{};const pk=[pl0.route.dep,pl0.route.dst,P0.sid,P0.star,P0.app].join('|');
  if(F.pinsKey!==pk){F.pins={};F.pinsKey=pk}F.pins=F.pins||{};const D=F.pins['#DEL']=F.pins['#DEL']||[];const k=l.seg+'|'+l.id;if(!D.includes(k))D.push(k);
  if(F.pins[l.id])delete F.pins[l.id];saveF()}
function tmpWpt(pref,p,def){let n=1;while(NAV.F[pref+String(n).padStart(2,'0')]||F.pw[pref+String(n).padStart(2,'0')])n++;const id=pref+String(n).padStart(2,'0');pwAdd(id,p,def,true);return id}
F.fpls=F.fpls||{};
const used=()=>burned;

/* --- 保存した飛行計画（FLIGHT PLAN LIST・FLT PLAN SELECT） --- */
PAGES.FPLLIST={draw(){const o=Object.keys(F.fpls).sort();pages(Math.max(1,Math.ceil(o.length/8)));title('FLIGHT PLAN LIST',F.pg,F._pages);
    put(lab(1),1,'SHOW FPL','w');putR(lab(1),'ORG/DEST ','w');put(row(1),0,'----------','w');putR(row(1),'-----','w');F._o={};
    for(let k=0;k<8;k++){const n=o[F.pg*8+k];if(!n)break;const side=k%2?'R':'L';const ln=2+(k>>1);if(side==='L')put(row(ln),1,n,'w');else putR(row(ln),n+' ','w');F._o[side+ln]=n}
    putR(row(6),'FPL SEL>','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();if(s==='R'&&i===6){X.sel=X.sel||'';return go('FPLSEL')}
    if(i===1){if(!sp)return;if(!/^[A-Z0-9-]{3,10}$/.test(sp))return msg('INVALID ENTRY');X.sfp=sp;if(!F.fpls[sp]){const m=sp.match(/^([A-Z]{4})-([A-Z]{4})/);F.fpls[sp]={route:{dep:m&&ap(m[1])?m[1]:'',dst:m&&ap(m[2])?m[2]:'',rte:'',alt:''},proc:clone(EMPTYP),gs:120};saveF()}F.sp='';return go('SFPL')}
    const n=F._o[s+i];if(!n)return;if(sp==='*DELETE*'){delete F.fpls[n];saveF();F.sp='';return draw()}F.sp=n;draw()}};
PAGES.SFPL={draw(){const n=X.sfp;const f=F.fpls[n];if(!f)return go('FPLLIST');title(pad(n,10)+' FPL');const E=enrList(f.route.rte);
    const pts=[f.route.dep,...E.map(e=>e.fix),f.route.dst].filter(Boolean).map(id=>{const A=ap(id);return A?A.p:fixPos(id)}).filter(Boolean);let dd=0;for(let k=1;k<pts.length;k++)dd+=gc(pts[k-1],pts[k]);
    put(lab(1),1,'ORIGIN  DIST/ETE    GS','w');put(row(1),0,f.route.dep||'-----','w');put(row(1),7,Math.round(dd)+'/'+etef(dd/(f.gs||120)*60),'c');putR(row(1),'@ '+(f.gs||120),'c');
    const per=3;const list=E.map(e=>e.via&&e.via!=='DCT'?e.via+'.'+e.fix:e.fix);pages(Math.max(1,Math.ceil((list.length+1)/per)));const k0=F.pg*per;F._o={};
    for(let k=0;k<per;k++){const ln=2+k;const it=list[k0+k];if(it!=null){put(row(ln),0,pad(it,12),'w');F._o['L'+ln]={k:k0+k}}else if(k0+k===list.length){put(lab(ln),1,'VIA.TO','w');put(row(ln),0,'-----','w');F._o['L'+ln]={k:k0+k,add:true}}}
    putR(lab(5),'DEST ','w');putR(row(5),f.route.dst||'-----','w');put(row(6),0,'<PATTERN','w');putR(row(6),'FPL SEL>','w')},
  lsk(s,i){const n=X.sfp;const f=F.fpls[n];const sp=F.sp.trim().toUpperCase();if(i===6){if(s==='L')return go('PATT');X.sel=n;return go('FPLSEL')}
    if(s==='R'&&i===1){const v=+sp;if(!(v>=40&&v<=300))return msg('INVALID ENTRY');f.gs=v;saveF();F.sp='';return draw()}
    if(s==='L'&&i===1){if(!ap(sp))return msg('NOT IN DATA BASE');f.route.dep=sp;saveF();F.sp='';return draw()}
    if(s==='R'&&i===5){if(!ap(sp))return msg('NOT IN DATA BASE');f.route.dst=sp;saveF();F.sp='';return draw()}
    const o=F._o[s+i];if(!o||!sp)return;
    if(sp==='*DELETE*'){if(o.add)return msg('INVALID DELETE');enrDelete(f,o.k);saveF();F.sp='';return draw()}
    if(sp===f.route.dst&&o.add){F.sp='';return draw()}
    if(enrInsert(f,o.k,sp,f.route.dep)){saveF();F.sp='';draw()}}};
PAGES.FPLSEL={draw(){title('FLT PLAN SELECT');if(X.conf){putC(row(2),'CONFIRM REPLACING','w');putC(row(3),'ACTIVE FLIGHT PLAN','w');put(row(6),0,'<NO','w');putR(row(6),'YES>','w');return}
    put(lab(1),1,'FLT PLAN','w');put(row(1),0,X.sel||'----------','w');putR(row(1),'ACTIVATE>','w','l');putR(row(2),'INVERT/ACTIVATE>','w','l');put(row(6),0,'<FPL LIST','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();
    if(X.conf){if(i!==6)return;if(s==='R'){const f=F.fpls[X.sel];const inv=X.conf==='inv';X.conf=null;edit(pl=>{const E=enrList(f.route.rte);let r=f.route.rte;
        if(inv){const ids=[...E].reverse();r=rteOf(ids.map((e,k)=>({fix:e.fix,via:k===0?'DCT':(ids[k-1].via||'DCT')})))}
        pl.route={dep:inv?f.route.dst:f.route.dep,dst:inv?f.route.dep:f.route.dst,rte:r,alt:''};pl.proc=clone(EMPTYP)});if(f.pat&&!inv){Object.entries(f.pat).forEach(([k,v])=>{F.pat[k]=Object.assign(F.pat[k]||{},clone(v))});saveF()}F.act=1;F.dto=null;return go('FPL',0)}X.conf=null;return draw()}
    if(s==='L'&&i===1&&sp){if(!F.fpls[sp]){X.sfp=sp;return PAGES.FPLLIST.lsk('L',1)}X.sel=sp;F.sp='';return draw()}
    if(s==='L'&&i===6)return go('FPLLIST');if(!X.sel)return;
    if(s==='R'&&(i===1||i===2)){X.conf=i===2?'inv':'act';draw()}}};
function saveActive(name){if(!/^[A-Z0-9-]{3,10}$/.test(name))return msg('INVALID ENTRY');if(F.fpls[name])return msg('DUPLICATE FLT PLAN NAME');if(flying())return msg('INVALID ENTRY');
  const pl=activePlan();F.fpls[name]={route:{dep:pl.route.dep,dst:pl.route.dst,rte:pl.route.rte,alt:''},proc:clone(EMPTYP),gs:+PV.get('tas')||120};{const pr={};const E=enrList(pl.route.rte).map(e=>e.fix);Object.entries(F.pat||{}).forEach(([k,v])=>{if(v.rad&&E.includes(k))pr[k]={rad:clone(v.rad)}});if(Object.keys(pr).length)F.fpls[name].pat=pr}saveF();F.sp='';msg('FPL SAVED '+name)}

/* --- 操縦士の waypoint（PILOT WPT LIST・PILOT WAYPOINT） --- */
PAGES.WPTLIST={draw(){const o=Object.keys(F.pw).sort();pages(Math.max(1,Math.ceil(o.length/8)));title('PILOT WPT LIST',F.pg,F._pages);put(lab(1),1,'SHOW WAYPOINT','w');put(row(1),0,'-----','w');F._o={};
    for(let k=0;k<8;k++){const n=o[F.pg*8+k];if(!n)break;const side=k%2?'R':'L';const ln=2+(k>>1);if(side==='L')put(row(ln),1,(F.pw[n].tmp?'*':'')+n,'w');else putR(row(ln),(F.pw[n].tmp?'*':'')+n+' ','w');F._o[side+ln]=n}},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();
    if(s==='L'&&i===1&&sp){const pi=placeIn(sp);if(pi&&!/^[A-Z0-9]{1,5}$/.test(sp)){X.pw={id:'',p:pi.p,def:pi.def}}else{if(!/^[A-Z0-9]{1,5}$/.test(sp))return msg('INVALID ENTRY');X.pw=F.pw[sp]?{id:sp,p:F.pw[sp].p,def:F.pw[sp].def,ex:true}:{id:sp,p:null,def:''}}F.sp='';return go('PWPT')}
    const n=F._o[s+i];if(!n)return;if(sp==='*DELETE*'){delete F.pw[n];delete NAV.F[n];saveF();F.sp='';return draw()}X.pw={id:n,p:F.pw[n].p,def:F.pw[n].def,ex:true};go('PWPT')}};
PAGES.PWPT={draw(){const w=X.pw;title('PILOT WAYPOINT');put(lab(1),1,'WAYPOINT','w');put(row(1),0,w.id||'-----','w');
    if(w.p){put(row(2),1,llTxt(w.p),'c');putR(lab(3),'MAG VAR ','w');putR(row(3),mvTxt(mv(activePlan())),'c');if(w.def)put(row(3),0,pad(w.def,14),'c')}
    else{put(lab(2),1,'LAT LON','w');put(row(2),0,'---°--.-- ----°--.--','w');put(lab(3),1,'P/B/D OR P/B/P/B','w');put(row(3),0,'-----','w')}
    const g=gpsOne();if(g&&!w.ex){put(lab(5),1,'GPS 1 POS','w');put(row(5),0,llTxt(g),'c');putR(row(5),'LOAD>','w')}put(row(6),0,'<WPT LIST','w')},
  lsk(s,i){const w=X.pw;const sp=F.sp.trim().toUpperCase();const fin=()=>{if(w.id&&w.p){if(NAV.F[w.id]&&!F.pw[w.id])return msg('ALREADY EXISTS');pwAdd(w.id,w.p,w.def);w.ex=true}F.sp='';draw()};
    if(s==='L'&&i===6)return go('WPTLIST');
    if(s==='L'&&i===1&&sp){if(!/^[A-Z0-9]{1,5}$/.test(sp))return msg('INVALID ENTRY');if(NAV.F[sp]&&!F.pw[sp])return msg('ALREADY EXISTS');w.id=sp;return fin()}
    if(s==='L'&&i===2&&sp){const p=llIn(sp);if(!p)return msg('INVALID ENTRY');w.p=p;w.def='';return fin()}
    if(s==='L'&&i===3&&sp){const pi=placeIn(sp);if(!pi||!pi.def)return msg('INVALID ENTRY');w.p=pi.p;w.def=/\/[A-Z]/.test(sp)?'':pi.def;return fin()}
    if(s==='R'&&i===5){const g=gpsOne();if(!g)return;w.p=g.slice();w.def='';return fin()}}};

/* --- DATA BASE WPT --- */
PAGES.DBW={draw(){const id=X.db;if(!id){title('DATA BASE WPT');put(lab(1),1,'WAYPOINT','w');put(row(1),0,'-----','w');put(row(6),0,'<WPT LIST','w');putR(row(6),'NOTAM>','w');return}
    const A=ap(id.split('.')[0]);const rwid=id.split('.')[1];
    if(A&&!rwid){pages(3);title('DATA BASE WPT',F.pg,3);put(lab(1),1,'WAYPOINT','w');put(row(1),0,id,'w');
      if(F.pg===0){putR(lab(1),'TYPE ','w');putR(row(1),A.h?'HELIPORT':'AIRPORT','g');put(lab(2),1,pad(A.n||'',22),'w');put(row(3),1,'COUNTRY JAPAN','w')}
      else if(F.pg===1){put(row(2),1,llTxt(A.p),'c');put(lab(3),1,'ELEVATION','w');put(row(3),1,String(Math.round(A.e||0)),'c');putR(lab(3),'MAG VAR ','w');putR(row(3),mvTxt(A.mv!=null?A.mv:-8),'c')}
      else{put(row(2),0,'<RUNWAYS','w');put(row(3),0,'<HELIPADS','w')}put(row(6),0,'<WPT LIST','w');return}
    if(A&&rwid){const r=rwyOf(id.split('.')[0],rwid);pages(3);title('DATA BASE WPT',F.pg,3);put(lab(1),1,'WAYPOINT','w');put(row(1),0,id,'w');
      if(F.pg===0){putR(lab(1),'TYPE ','w');putR(row(1),'RUNWAY','g');put(lab(2),1,pad(A.n||'',22),'w');put(row(3),1,'COUNTRY JAPAN','w')}
      else if(F.pg===1){putR(lab(1),'RW BRG ','w');putR(row(1),r?d3(magOf(r.b,A.mv!=null?A.mv:-8))+'°':'---','c');put(row(2),1,r&&r.t?llTxt(r.t):'------','c');put(lab(3),1,'ELEVATION','w');put(row(3),1,String(Math.round(A.e||0)),'c');putR(lab(3),'MAG VAR ','w');putR(row(3),mvTxt(A.mv!=null?A.mv:-8),'c')}
      else{putR(lab(2),'LENGTH ','w');putR(row(2),r?String(Math.round(r.l*3.281)):'----','c');put(lab(3),1,'ILS GS','w');put(row(3),0,'---','c');putR(lab(3),'DISP THRSHLD ','w');putR(row(3),'0','c')}
      put(row(6),0,'<WPT LIST','w');putR(row(6),'RETURN>','w');return}
    title('DATA BASE WPT');const f=NAV.F[id];const pw=F.pw[id];put(lab(1),1,'WAYPOINT','w');put(row(1),0,id,'w');
    if(f&&f[2]===1){put(row(1),id.length+1,pad((NAV.N||{})[id]||'',9).toUpperCase(),'w');putR(lab(1),'FREQ ','w');putR(row(1),'---.--','c');put(lab(2),1,'TYPE NAVAID   CLASS --','w')}
    else put(row(1),id.length+1,pw?'PILOT':'JPN','w');
    const p=pw?pw.p:(f?[f[0],f[1]]:null);put(row(2),1,p?llTxt(p):'','c');putR(lab(3),'MAG VAR ','w');putR(row(3),mvTxt(mv(activePlan())),'c');put(row(6),0,'<WPT LIST','w');putR(row(6),'NOTAM>','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();
    if(s==='L'&&i===1&&sp){const id=sp;if(ap(id)||NAV.F[id]||F.pw[id]){X.db=id;F.sp='';return go('DBW')}return msg('NOT IN DATA BASE')}
    if(s==='L'&&i===6)return go('WPTLIST');if(s==='R'&&i===6){if(X.db&&X.db.includes('.')){X.db=X.db.split('.')[0];return go('DBW',2)}return go('NOTAM')}
    if(X.db&&!X.db.includes('.')&&ap(X.db)&&F.pg===2&&s==='L'){if(i===2)return go('RWYS');if(i===3)return msg('NO HELIPADS')}}};
PAGES.RWYS={draw(){const id=X.db;const A=ap(id);title(id+' RUNWAYS');F._o={};(A&&A.rw||[]).slice(0,12).forEach((r,k)=>{const side=k<6?'L':'R';const ln=1+(k%6);if(side==='L')put(row(ln),0,'<'+r.id,'w');else putR(row(ln),r.id+'>','w');F._o[side+ln]=r.id})},
  lsk(s,i){const r=F._o[s+i];if(!r)return;X.db=X.db+'.'+r;go('DBW')}};
PAGES.NOTAM={draw(){title('NOTAM NAVAIDS');F.notamN=F.notamN||{p:['','',''],t:['','','']};const N=F.notamN;put(lab(1),2,'PERMANENT','w');putR(lab(1),'TEMPORARY ','w');for(let k=0;k<3;k++){put(row(k+1),0,N.p[k]||'----','c');putR(row(k+1),N.t[k]||'----','c')}put(row(6),0,'<VOR/DME','w');putR(row(6),'DATA BASE WPT>','w')},
  lsk(s,i){if(i===6){if(s==='L')return go('VORDME',0);X.db=null;return go('DBW',0)}if(i>3)return;const sp=F.sp.trim().toUpperCase();if(!sp)return;const N=F.notamN;const a=s==='L'?N.p:N.t;if(sp==='*DELETE*')a[i-1]='';else{if(!navaids().some(([k])=>k===sp))return msg('NOT IN DATA BASE');a[i-1]=sp}F.sp='';saveF();draw()}};

/* --- POS SENSORS・FMS UPDATE・GPS STATUS・VOR/DME --- */
PAGES.POSS={draw(){title('POS SENSORS');put(lab(1),1,'FMS POS','w');putR(lab(1),'UPDATE>','w');put(row(1),2,F.pos?llTxt(F.pos):'--------','g');
    put(lab(2),1,'GPS 1','w');putR(lab(2),'STATUS>','w');const g=gpsOne();put(row(2),0,g?'U':' ','g');put(row(2),2,g?llTxt(F.src==='GPS'?g:(F.pos||g)):'NO DATA','g');
    put(row(6),0,'<VOR/DME','w');putR(row(6),'POS INIT>','w')},
  lsk(s,i){const k=s+i;if(k==='R1')return go('FMSUPD');if(k==='R2')return go('GPSST',0);if(k==='L6')return go('VORDME',0);if(k==='R6')return go('POSI')}};
PAGES.FMSUPD={draw(){title('FMS UPDATE');put(lab(1),1,'FMS POSITION','w');put(row(1),0,F.pos?llTxt(F.pos):'--------','g');put(lab(2),1,'UPDATE SOURCE','w');put(row(2),0,'<MANUAL','w');putR(row(2),'SENSOR>','w');put(row(6),0,'<POS SENSORS','w')},
  lsk(s,i){const k=s+i;const sp=F.sp.trim().toUpperCase();if(k==='L6')return go('POSS');
    if(k==='L2'){if(!sp)return msg('ENTER POSITION');const pi=placeIn(sp);if(!pi)return msg('NOT IN DATA BASE');F.pos=pi.p.slice();F.sp='';return msg('FMS POS UPDATED')}
    if(k==='R2'){const g=gpsOne();if(!g)return msg('NO GPS');if(F.src==='GPS')F.pos=g.slice();return msg('FMS POS UPDATED')}}};
PAGES.GPSST={draw(){pages(2);title('GPS 1 STATUS',F.pg,2);const g=F.src==='GPS'?F.gpsPos:F.pos;
    if(F.pg===0){putC(lab(1),'GPS POSITION','w');putC(row(1),g?llTxt(g):'NO DATA','g');put(lab(2),1,'GRD SPD='+Math.round(gsNow()),'w');putR(lab(2),'GPS ALT ','w');putR(row(2),String(lvlFt(PV.get('lvl'))||0),'g');{const gs=gsNow(),h=(F.hdgT||0)*Math.PI/180;const vn=Math.round(gs*Math.cos(h)),ve=Math.round(gs*Math.sin(h));put(row(2),0,(vn>=0?'N':'S')+Math.abs(vn)+'~KT~ '+(ve>=0?'E':'W')+Math.abs(ve)+'~KT~','g')}
      putC(lab(3),'MILES FR FMS POS','w');const d=g&&F.pos?gc(g,F.pos):0;{const dn=g&&F.pos?(g[0]-F.pos[0])*60:0,de=g&&F.pos?(g[1]-F.pos[1])*60*Math.cos(g[0]*Math.PI/180):0;putC(row(3),(dn>=0?'N':'S')+Math.abs(dn).toFixed(1)+' '+(de>=0?'E':'W')+Math.abs(de).toFixed(1)+' TOTAL '+d.toFixed(1),'g')}put(row(6),0,'<POS SENSORS','w');putR(row(6),'PRED RAIM>','w')}
    else{const kv=(ln,col,k,v)=>{put(ln,col,k,'w');put(ln,col+k.length,v,'g')};const d=new Date();const MO=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
      big(lab(1),lab(2),lab(3));const kc=(ln,col,k,v)=>{put(ln,col,k,'w');put(ln,col+k.length,v,'c')};kv(lab(1),0,'HINT=',g?'0.01NM':'-.--NM');kc(lab(1),12,'VINT=',g?'75FT':'--FT');kv(row(1),0,'HFOM=',g?'0.00NM':'-.--NM');kc(row(1),12,'VFOM=',g?'28FT':'--FT');
      put(lab(2),W-8,'UTC ','w');putR(lab(2),String(d.getUTCHours()).padStart(2,'0')+String(d.getUTCMinutes()).padStart(2,'0'),'g');put(row(2),W-12,'DATE ','w');putR(row(2),String(d.getUTCDate()).padStart(2,'0')+MO[d.getUTCMonth()]+String(d.getUTCFullYear()).slice(2),'g');
      kv(lab(3),1,'MODE=',gpsMode()==='D'?'DIFFERENTIAL':gpsMode()==='N'?'NAVIGATION':'ACQUISITION');kv(row(3),1,'SATELLITES TRACKED = ',g?'9':'0');put(row(6),0,'<POS SENSORS','w');putR(row(6),'PRED RAIM>','w')}},
  lsk(s,i){if(i!==6)return;if(s==='L')return go('POSS');return go('RAIM')}};

PAGES.VORDME={draw(){pages(2);title('VOR/DME '+(F.pg+1),F.pg,2);putR(lab(1),'BRG  DIST','w');const v=mv(activePlan());const tuned=F.pg===0?F.nav1:F.nav2;
    closestNav(F.pos,3).forEach((n,k)=>{{const q=navFreq(n.id,F.pos);put(row(k+1),0,(tuned===n.id?' ':'~u~')+n.id+' '+(q?q.f:'---.--'),'g')}putR(row(k+1),d3(magOf(crs(n.p,F.pos),v))+' '+n.d.toFixed(1).padStart(5),'g')});
    put(row(6),0,'<POS SENSORS','w');putR(row(6),'NOTAM>','w')},lsk(s,i){if(i===6)return go(s==='L'?'POSS':'NOTAM')}};

/* --- NAV 1／NAV 2（近い局 10）・RADIO・DATALINK --- */
F.radio=F.radio||{com1:'118.70',com2:'121.50',nav1:'---.--',nav2:'---.--',adf:'----',xpdr:'2000'};
PAGES.NAVT={draw(){const n=X.nv||1;title('NAV '+n);F._o={};closestNav(F.pos,10).forEach((q,k)=>{const side=k<5?'L':'R';const ln=1+(k%5);const on=(n===1?F.nav1:F.nav2)===q.id;const fq=navFreq(q.id,q.p);const t=q.id+' '+q.d.toFixed(0)+'NM';if(fq){if(k<5)put(lab(ln),1,fq.f,'c');else putR(lab(ln),fq.f+' ','c')}
      if(side==='L')put(row(ln),0,'<'+t,on?'g':'w');else putR(row(ln),t+'>',on?'g':'w');F._o[side+ln]=q.id});put(row(6),0,'<PROGRESS','w');putR(row(6),'TUNED>','w')},
  lsk(s,i){const n=X.nv||1;if(i===6){if(s==='L')return go('PROG',0);return msg((n===1?F.nav1:F.nav2)||'AUTOTUNE')}const id=F._o[s+i];if(!id)return;const q=navTune(n,id);if(!q)msg('FREQ NOT IN DB');go('PROG',0)}};
PAGES.RADIO={draw(){title('RADIO');const r=F.radio;F.tbox=F.tbox||'com1';put(lab(1),1,'COM 1','w');put(row(1),0,r.com1,'g');putR(lab(1),'COM 2 ','w');putR(row(1),r.com2,'g');
    put(lab(2),1,'NAV 1','w');const nf=n=>{const v=r['nav'+n];if(v&&v!=='---.--')return v;const q=F['nav'+n]&&navFreq(F['nav'+n],F.pos);return q?q.f:'---.--'};put(row(2),0,(F.nav1?F.nav1+' ':'')+nf(1),'g');putR(lab(2),'NAV 2 ','w');putR(row(2),(F.nav2?F.nav2+' ':'')+nf(2),'g');putC(row(4),'NAV: IDENT OR FREQ','w');
    put(lab(3),1,'ADF','w');put(row(3),0,r.adf,'g');putR(lab(3),'XPDR ','w');putR(row(3),r.xpdr,'g');putC(row(5),'(EMULATOR: NO AUDIO)','w');
    // カーソルの枠（LSK で動かし、同心ノブで値を変える）
    {const b=F.tbox;const pos={com1:[row(1),'L'],com2:[row(1),'R'],nav1:[row(2),'L'],nav2:[row(2),'R'],adf:[row(3),'L'],xpdr:[row(3),'R']}[b];if(pos){const v=b.startsWith('nav')?nf(b==='nav1'?1:2):String(r[b]);if(pos[1]==='L')put(pos[0],b.startsWith('nav')&&F[b]?F[b].length+1:0,v,'x');else putR(pos[0],v,'x')}}},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();const k={L1:'com1',R1:'com2',L2:'nav1',R2:'nav2',L3:'adf',R3:'xpdr'}[s+i];if(!k)return;F.tbox=k;if(!sp)return draw();
    if((k==='nav1'||k==='nav2')&&/^[A-Z]{2,4}$/.test(sp)){if(!fixPos(sp)&&!navFreq(sp))return msg('NOT IN DATA BASE');const q=navTune(k==='nav1'?1:2,sp);F.sp='';if(!q)msg('FREQ NOT IN DB');return draw()}
    // 周波数は小数点なしでも入る（実機：1187→118.7、11872→118.72、118725→118.725。HF の XXYYYZ と同じ考え方。Primus EPIC 10-52）
    let fq=sp;if((k.startsWith('com')||k.startsWith('nav'))&&/^1\d{3,5}$/.test(sp))fq=sp.slice(0,3)+'.'+sp.slice(3);
    if((k==='nav1'||k==='nav2')&&/^1[01]\d\.\d{1,2}$/.test(fq)){const sp=fq;const v=+sp;if(v<108||v>117.95)return msg('INVALID ENTRY');const n=k==='nav1'?1:2;F['nav'+n]=navByFreq(v,F.pos)||'';F.radio[k]=v.toFixed(2);F.sp='';saveF();return draw()}
    const com=k.startsWith('com');const ok=k==='xpdr'?/^[0-7]{4}$/.test(sp):k==='adf'?/^\d{3,4}(\.\d)?$/.test(sp):/^1[1-3]\d\.\d{1,3}$/.test(fq)&&(!com||(+fq>=118&&+fq<137));if(!ok)return msg('INVALID ENTRY');F.radio[k]=com?(+fq).toFixed(3):k.startsWith('nav')?(+fq).toFixed(2):sp;F.sp='';draw()}};
PAGES.DLK={draw(){title('DATALINK');put(row(1),0,'<FPL REQUEST','w');put(row(2),0,'<WEATHER REQUEST','w');put(row(3),0,'<MESSAGES','w');put(lab(5),1,'STATUS','w');put(row(5),0,'NO COMM (EMULATOR)','a')},
  lsk(s,i){if(s==='L'&&i<=3)msg('NO COMM')}};

/* --- FLIGHT SUMMARY・CROSSING POINTS --- */
F.fs=F.fs||{to:null,land:null,air:0,gnd:0};
PAGES.FLTSUM={draw(){title('FLIGHT SUMMARY');const s=F.fs||{air:0,gnd:0};put(lab(1),1,'T/O     ENROUTE   LAND','w');put(row(1),0,s.to?zt(s.to).replace('Z','~z~'):'----','g');put(row(1),8,s.to?etef(((s.land||Date.now())-s.to)/60000*F.sim.x):'--+--','g');putR(row(1),s.land?zt(s.land).replace('Z','~z~'):'----','g');
    const u=toU(used());put(lab(2),1,'FUEL USED   AVG TAS/GS','w');put(row(2),0,u==null?'----':String(u),'g');putR(row(2),Math.round(+PV.get('tas')||0)+'/'+Math.round(gsNow()),'g');
    put(lab(3),1,'AIR <--DIST--> GROUND','w');put(row(3),0,Math.round(s.air)+'~NM~','g');putR(row(3),Math.round(s.gnd)+'~NM~','g');{const o=CFG().out;if(o.sto||o.prn)put(row(6),0,'<'+(o.prn&&o.sto?'PRINT/SAVE':o.prn?'PRINT':'SAVE'),'w')}putR(row(6),'PROGRESS 3>','w')},
  lsk(s,i){const sp=F.sp.trim();if(s==='L'&&i===2&&sp==='*DELETE*'){burned=0;F.sp='';return draw()}if(!(i===6&&(s==='R'||CFG().out.sto||CFG().out.prn)))return;if(s==='R')return go('PROG',2);const doPrint=CFG().out.prn&&!CFG().out.sto;
    const fsx=F.fs||{air:0,gnd:0};const t=`FLIGHT SUMMARY\nT/O ${fsx.to?zt(fsx.to):'-'} LAND ${fsx.land?zt(fsx.land):'-'}\nFUEL USED ${toU(used())}\nAIR ${Math.round(fsx.air)}NM GND ${Math.round(fsx.gnd)}NM`;if(doPrint){try{const fr=document.createElement('iframe');fr.style.display='none';document.body.appendChild(fr);fr.contentDocument.write('<pre>'+t+'</pre>');fr.contentDocument.close();fr.contentWindow.print();setTimeout(()=>fr.remove(),3000)}catch(e){}return msg('PRINTING')}
    try{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/plain'}));a.download='FLTSUM_'+zt(Date.now())+'.txt';document.body.appendChild(a);a.click();setTimeout(()=>a.remove(),1000)}catch(e){}msg('FLTSUM SAVED')}};
PAGES.XPTS={draw(){title('CROSSING POINTS');put(row(1),0,'<PPOS DIR','w');putR(row(1),'LAT/LON>','w');put(row(2),0,'<CROSS RADIAL','w');putR(row(2),'PT ABEAM>','w')},
  lsk(s,i){const k=s+i;X.xp={};if(k==='L1')go('XPPOS');else if(k==='R1')go('XLL');else if(k==='L2')go('XRAD');else if(k==='R2')go('XABM')}};
function xLine(def,p){const v=mv(activePlan());if(!p||!F.pos)return;const c=magOf(crs(F.pos,p),v),d=gc(F.pos,p),m=d/gsNow()*60;const f=fuelAt(m);
  put(lab(2),1,'DIRECT TO','w');put(row(2),0,pad(def,22),'c');put(lab(3),1,'CRS   DIST  ETE   FUEL','w');put(row(3),0,d3(c)+'°','g');put(row(3),5,nm(d).padStart(5),'g');put(row(3),12,etef(m),'g');putR(row(3),f==null?'---':String(f),'g')}
// 飛行計画の線に沿って、条件を満たす最初の点
function alongFind(test){const L=legs();let p=F.pos||(L[0]&&L[0].pos);if(!p)return null;for(let i=F.act;i<L.length;i++){const q=L[i].pos;if(!q)continue;const d=gc(p,q);const n=Math.max(2,Math.ceil(d/0.5));
    let prev=p;for(let k=1;k<=n;k++){const c=dest(p,crs(p,q),d*k/n);const r=test(prev,c);if(r)return r;prev=c}p=q}return null}
PAGES.XPPOS={draw(){title('PPOS DIRECT');const x=X.xp;put(lab(1),1,'WAYPOINT   RAD/DIS FR','w');put(row(1),0,x.id||'-----','w');
    if(x.p&&F.pos&&F.posOk){putR(row(1),d3(magOf(crs(x.p,F.pos),mv(activePlan())))+'/'+Math.round(gc(x.p,F.pos)),'g');xLine(x.id,x.p)}put(row(6),0,'<CROSS PTS','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();if(s==='L'&&i===6)return go('XPTS');if(s==='L'&&i===1&&sp){const pi=placeIn(sp);if(!pi)return msg('NOT IN DATA BASE');X.xp={id:sp,p:pi.p};F.sp='';return draw()}if(s==='L'&&i===2&&X.xp.id){F.sp=X.xp.id;draw()}}};
PAGES.XABM={draw(){title('POINT ABEAM');const x=X.xp;put(lab(1),1,'WAYPOINT     PT ABEAM','w');put(row(1),0,x.id||'-----','w');if(x.def){putR(row(1),x.def.split('/').slice(1).join('/'),'g');xLine(x.def,x.q)}put(row(6),0,'<CROSS PTS','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();if(s==='L'&&i===6)return go('XPTS');if(s==='L'&&i===2&&X.xp.def){F.sp=X.xp.def;return draw()}
    if(s==='L'&&i===1&&sp){const pi=placeIn(sp);if(!pi)return msg('NOT IN DATA BASE');let best=null,bd=1e9;alongFind((a,c)=>{const d=gc(pi.p,c);if(d<bd){bd=d;best=c}return null});
      if(!best)return msg('NO CROSSING POINT FOUND');const b=Math.round(magOf(crs(pi.p,best),mv(activePlan())));X.xp={id:sp,q:best,def:sp+'/'+String(b).padStart(3,'0')+'/'+Math.round(bd)};F.sp='';draw()}}};
PAGES.XRAD={draw(){title('CROSS RADIAL');const x=X.xp;put(lab(1),1,'WAYPOINT  CROSS','w');put(row(1),0,x.id||'-----','w');putR(row(1),'RADIAL '+(x.r!=null?x.r.toFixed(1):'---.-'),'c');if(x.def){putR(lab(2),'AT '+x.d+'NM ','w');xLine(x.def,x.q)}put(row(6),0,'<CROSS PTS','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();const x=X.xp;if(s==='L'&&i===6)return go('XPTS');if(s==='L'&&i===2&&x.def){F.sp=x.def;return draw()}
    if(s==='L'&&i===1&&sp){const pi=placeIn(sp);if(!pi)return msg('NOT IN DATA BASE');x.id=sp;x.p=pi.p;F.sp=''}
    else if(s==='R'&&i===1&&sp){const v=+sp;if(!(v>=0&&v<=360))return msg('INVALID ENTRY');x.r=v;F.sp=''}else return;
    if(x.p&&x.r!=null){const tr=(x.r+mv(activePlan())+360)%360;const side=c=>Math.sin((crs(x.p,c)-tr)*Math.PI/180);let r=alongFind((a,c)=>side(a)*side(c)<=0&&Math.cos((crs(x.p,c)-tr)*Math.PI/180)>0?c:null);
      if(!r){x.def=null;return msg('NO CROSSING POINT FOUND')}x.q=r;x.d=Math.round(gc(x.p,r));x.def=x.id+'/'+x.r.toFixed(1)+'/'+x.d}draw()}};
PAGES.XLL={draw(){title('CROSS LAT/LON');const x=X.xp;put(lab(1),1,'LAT OR LON','w');put(row(1),0,x.t||'-------','c');if(x.def)xLine(x.def,x.q);put(row(6),0,'<CROSS PTS','w')},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();const x=X.xp;if(s==='L'&&i===6)return go('XPTS');if(s==='L'&&i===2&&x.def){F.sp=x.def;return draw()}
    if(i===1&&sp){const m=sp.match(/^([NSEW])(\d{2,3})(\d{2})?$/);if(!m)return msg('INVALID ENTRY');const val=(+m[2]+(m[3]?+m[3]/60:0))*(m[1]==='S'||m[1]==='W'?-1:1);const lat=/[NS]/.test(m[1]);
      const r=alongFind((a,c)=>{const fa=(lat?a[0]:a[1])-val,fc=(lat?c[0]:c[1])-val;return fa*fc<=0?c:null});x.t=sp;F.sp='';if(!r){x.def=null;return msg('NO CROSSING POINT FOUND')}
      x.q=r;const f2=(v,P,N,d)=>(v>=0?P:N)+String(Math.floor(Math.abs(v))).padStart(d,'0')+((Math.abs(v)%1)*60).toFixed(2).padStart(5,'0');x.def=f2(r[0],'N','S',2)+f2(r[1],'E','W',3);draw()}}};

/* --- CONVERSION 1/4〜4/4 --- */
X.cv=X.cv||{};
PAGES.CONV={draw(){pages(4);title('CONVERSION',F.pg,4);const c=X.cv;const f=(v,d)=>v==null?'------.-':(Math.round(v*Math.pow(10,d))/Math.pow(10,d)).toFixed(d);
    if(F.pg===0){put(lab(1),1,'FT','w');putR(lab(1),'M ','w');put(row(1),0,f(c.ft,1),'c');putR(row(1),f(c.ft!=null?c.ft*0.3048:null,1),'c');
      put(lab(2),1,'LB','w');putR(lab(2),'KG ','w');put(row(2),0,f(c.lb,1),'c');putR(row(2),f(c.lb!=null?c.lb*0.45359:null,1),'c');
      put(lab(3),1,'GAL','w');putR(lab(3),'L ','w');put(row(3),0,f(c.gal,1),'c');putR(row(3),f(c.gal!=null?c.gal*3.78541:null,1),'c')}
    else if(F.pg===1){put(lab(1),1,'F','w');putR(lab(1),'C ','w');put(row(1),0,c.f==null?'---.-°':(c.f>=0?'+':'')+c.f.toFixed(1)+'°','c');putR(row(1),c.f==null?'---.-°':((c.f-32)/1.8>=0?'+':'')+((c.f-32)/1.8).toFixed(1)+'°','c');
      put(lab(2),1,'KTS','w');putR(lab(2),'M/S ','w');put(row(2),0,f(c.kt,1),'c');putR(row(2),f(c.kt!=null?c.kt*0.514444:null,1),'c');
      put(lab(3),1,'NM','w');putR(lab(3),'KM ','w');put(row(3),0,f(c.nm,1),'c');putR(row(3),f(c.nm!=null?c.nm*1.852:null,1),'c')}
    else if(F.pg===2){const sg=c.sg||0.799;put(lab(1),1,'LB    WT-VOLUME    KG','w');put(row(1),0,f(c.wlb,1),'c');putR(row(1),f(c.wlb!=null?c.wlb*0.45359:null,1),'c');
      put(lab(2),1,'GAL','w');putR(lab(2),'L ','w');put(row(2),0,f(c.wlb!=null?c.wlb*0.45359/sg/3.78541:null,1),'c');putR(row(2),f(c.wlb!=null?c.wlb*0.45359/sg:null,1),'c');
      put(lab(3),1,'LB/GAL <-SP WT->  KG/L','w');put(row(3),0,(sg*8.3454).toFixed(3),'c');putR(row(3),sg.toFixed(3),'c')}
    else{const el=c.el!=null?c.el:Math.round((ap(activePlan().route.dst)||{}).e||0);putC(lab(1),'QFE-QNH    ELEV','w');putR(row(1),String(el),'c');put(lab(2),1,'QFE','w');putR(lab(2),'QNH ','w');
      const qnh=c.qnh,qfe=qnh!=null?qnh-el/30:null;put(row(2),0,qfe!=null?(qfe/33.8639).toFixed(2):'--.--','c');put(row(2),7,'<--IN HG-->','w');putR(row(2),qnh!=null?(qnh/33.8639).toFixed(2):'--.--','c');
      put(row(3),0,qfe!=null?String(Math.round(qfe)):'----','c');put(row(3),7,'<-MB/HPA->','w');putR(row(3),qnh!=null?String(Math.round(qnh)):'----','c')}},
  lsk(s,i){const sp=F.sp.trim();if(!sp)return;const v=parseFloat(sp.replace('+',''));if(isNaN(v))return msg('INVALID ENTRY');const c=X.cv;const k=F.pg+s+i;
    const M={'0L1':()=>c.ft=v,'0R1':()=>c.ft=v/0.3048,'0L2':()=>c.lb=v,'0R2':()=>c.lb=v/0.45359,'0L3':()=>c.gal=v,'0R3':()=>c.gal=v/3.78541,
      '1L1':()=>c.f=v,'1R1':()=>c.f=v*1.8+32,'1L2':()=>c.kt=v,'1R2':()=>c.kt=v/0.514444,'1L3':()=>c.nm=v,'1R3':()=>c.nm=v/1.852,
      '2L1':()=>c.wlb=v,'2R1':()=>c.wlb=v/0.45359,'2L2':()=>c.wlb=v*3.78541*(c.sg||0.799)/0.45359,'2R2':()=>c.wlb=v*(c.sg||0.799)/0.45359,'2L3':()=>c.sg=v/8.3454,'2R3':()=>c.sg=v,
      '3R1':()=>c.el=v,'3L2':()=>c.qnh=v*33.8639+(c.el||0)/30,'3R2':()=>c.qnh=v*33.8639,'3L3':()=>c.qnh=v+(c.el||0)/30,'3R3':()=>c.qnh=v};
    if(!M[k])return msg('INVALID ENTRY');M[k]();F.sp='';draw()}};

/* --- DATA LOAD・MAINTENANCE --- */
PAGES.DLOAD={draw(){title('DATA LOAD');putC(lab(1),'DATA TO BE LOADED','w');put(row(1),0,'<CUSTOM DB','w');putR(row(1),'AIRCRAFT DB>','w');put(row(2),0,'<NAV DB','w');putR(row(2),'CUST & NAV>','w');putR(row(6),'MAINTENANCE>','w')},
  lsk(s,i){if(s==='R'&&i===6)return go('MAINT',0);if(i===2)return msg('NO DATA LOADER');if(i===1){X.dlx={db:s==='L'?'CUSTOM DB':'AIRCRAFT DB'};return go('DLX')}}};
PAGES.MAINT={draw(){pages(3);title('FMS 1 MAINTENANCE',F.pg,3);
    if(F.pg===0){put(lab(1),1,'ACTIVE MODE','w');put(row(1),0,F.opm||'SINGLE','g');put(lab(2),1,'SELECTED MODE','w');put(row(2),0,F.opm||'SINGLE','g');putR(row(2),'OR>','w');put(row(6),0,'<DATA LOAD','w');putR(row(6),'NAV IDENT>','w')}
    else if(F.pg===1){putC(lab(1),'FAILED SENSORS','w');putC(row(1),'NONE','g');put(row(6),0,'<SETUP','w');putR(row(6),'SENSOR HISTORY>','w')}
    else{put(lab(1),1,'ACTIVE HDG MODE','w');put(row(1),0,F.trueHdg?'TRUE':'MAG','g');put(lab(2),1,'SELECTED HDG MODE','w');put(row(2),0,F.trueHdg?'TRUE':'MAG','g');putR(row(2),'OR ~'+(F.trueHdg?'MAG':'TRUE')+'~>','w');put(row(6),0,'<RTN TO SRVC','w')}},
  lsk(s,i){const k=F.pg+s+i;if(k==='0R2')return go('OPMODE');if(k==='0L6')return go('DLOAD');if(k==='0R6')return go('IDENT');if(k==='1L6')return go('SETUP');if(k==='1R6')return msg('NO SENSOR HISTORY');if(k==='2R2'){F.trueHdg=!F.trueHdg;saveF();return draw()}if(k==='2L6')return go('RTS')}};
PAGES.OPMODE={draw(){title('OPERATING MODE');putR(row(1),'RETURN>','w');['DUAL','INITIATED XFR','INDEPENDENT','SINGLE'].forEach((m,k)=>put(row(k+2),0,'<'+m+((F.opm||'SINGLE')===m?' (SEL)':''),(F.opm||'SINGLE')===m?'g':'w'))},
  lsk(s,i){if(s==='R'&&i===1)return go('MAINT',0);if(s==='L'&&i>=2&&i<=5){F.opm=['DUAL','INITIATED XFR','INDEPENDENT','SINGLE'][i-2];go('MAINT',0)}}};
PAGES.SETUP={draw(){title('FMS SETUP');putR(row(1),'FLT CONFIG>','w');putR(row(2),'ENGR DATA>','w')},
  lsk(s,i){if(s==='R'&&i===1)return go('FCONF',0);if(s==='R'&&i===2)return go('ENGR')}};

/* --- PERF：FUEL MGT・TAKEOFF・PERF PLAN・WIND/TEMP・PERF DATA・DESCENT・TEMP COMP --- */
PAGES.FUELMGT={draw(){pages(2);const u=U();title('FUEL MGT-'+u,F.pg,2);const ff=toU(+PV.get('ff')||0)||0;const fq=(+PV.get('fob'))?toU(+PV.get('fob')-burned):null;const gs=gsNow(),tas=+PV.get('tas')||0;
    if(F.pg===0){put(lab(1),1,'FUEL','w');putR(lab(1),'FUEL FLOW ','w');put(row(1),0,fq==null?'----':String(fq),'c');putR(row(1),ff?String(ff):'---','c');
      put(lab(2),1,'GRD<---SPEED--->TRUE','w');put(row(2),0,String(Math.round(gs)),'g');putR(row(2),String(Math.round(tas)),'g');
      put(lab(3),1,'GRD<---SP RNG--->AIR','w');put(row(3),0,ff?(gs/ff).toFixed(3)+'NM/'+u:'----','g');putR(row(3),ff?(tas/ff).toFixed(3)+'NM/'+u:'----','g')}
    else{put(lab(1),1,'ENG   FLOW<-FUEL->USED','w');const ub=toU(used())||0;put(row(1),2,'1','w');put(row(1),6,String(Math.round(ff/2)),'g');putR(row(1),String(Math.round(ub/2)),'g');
      put(row(2),2,'2','w');put(row(2),6,String(Math.round(ff/2)),'g');putR(row(2),String(Math.round(ub/2)),'g');put(row(3),1,'TOT','w');put(row(3),6,String(ff),'g');putR(row(3),String(ub),'g')}
    put(row(6),0,'<PERF INIT','w')},
  lsk(s,i){const sp=F.sp.trim();if(s==='L'&&i===6)return go('PINIT',0);if(F.pg!==0||!sp)return;const v=+sp;
    if(s==='L'&&i===1){if(!(v>=0&&v<=5000))return msg('INVALID ENTRY');PV.set('fob',String(Math.round(fromU(v)+burned)))}else if(s==='R'&&i===1){if(!(v>=10&&v<=5000))return msg('INVALID ENTRY');PV.set('ff',String(Math.round(fromU(v))))}else return;F.sp='';draw()}};
function surfPage(kind){return {draw(){pages(2);const pl=activePlan();const apc=kind==='TO'?pl.route.dep:pl.route.dst;const A=ap(apc);const rw=kind==='TO'?pl.proc.drw:arrRw(pl);const r=rw&&A?rwyOf(apc,rw):null;
    title(kind==='TO'?'TAKEOFF':'LANDING',F.pg,2);const o=X[kind]||(X[kind]={});let m=null;try{m=wxFor(apc).metar}catch(e){}const t=o.t!=null?o.t:(m?tempOf(m.raw):null);const w=o.w||(m&&m.wind?{d:m.wind.dir,s:m.wind.spd}:null);
    const qm=m&&(m.raw||'').match(/\sQ(\d{4})/);const q=o.q||(qm?+qm[1]:1013);const el=r&&r.te!=null?Math.round(r.te):(A?Math.round(A.e||0):0);const palt=Math.round(el+(1013-q)*30);
    if(F.pg===0){put(lab(1),1,'RUNWAY    HDG  LENGTH','w');put(row(1),0,r?pad(rw+' '+apc,9):(apc||'----'),'c');if(r){put(row(1),10,d3(magOf(r.b,mv(pl)))+'°','c');putR(row(1),String(Math.round(r.l*3.281)),'c')}
      put(lab(2),1,'OAT<---SURFACE--->WIND','w');put(row(2),0,t==null?'---°C/---°F':(t>=0?'+':'')+t+'°C/'+((f=>(f>=0?'+':'')+f)(Math.round(t*9/5+32)))+'°F','c');putR(row(2),w?(w.d==null?'VRB':d3(w.d))+'°/'+w.s:'---°/--','c');
      put(lab(3),1,'P ALT/B SET','w');put(row(3),0,String(palt).padStart(4,'0')+'/'+q,'c');putR(lab(3),'ELEV ','w');putR(row(3),String(el).padStart(4,'0'),'c');
      if(kind==='TO'){putR(row(5),'DEPARTURE>','w');put(row(6),0,'<PERF DATA','w')}else{if(CFG().tc&&t!=null)put(row(5),0,'<TEMP COMP','w');putR(row(5),'ARRIVAL>','w');putR(row(6),'FLT PLAN>','w')}}
    else{put(lab(1),1,'SLOPE   WIDTH  THRSHLD','w');put(row(1),0,r?'0.0%':'----','g');put(row(1),9,r?'45':'---','g');putR(row(1),r?'0':'----','g');
      if(r&&w&&w.d!=null){const rel=(w.d-magOf(r.b,mv(pl)))*Math.PI/180;const hw=Math.round(w.s*Math.cos(rel)),xw=Math.round(w.s*Math.sin(rel));putR(lab(2),'WIND --> ','w');putR(row(2),(hw>=0?'↓':'↑')+Math.abs(hw)+'  '+Math.abs(xw),'g')}
      const isa=15-2*palt/1000;const da=t==null?null:Math.round(palt+120*(t-isa));put(lab(3),1,'DENSITY ALT','w');put(row(3),0,da==null?'----':String(da),'g');
      if(kind==='TO')put(row(6),0,'<PERF DATA','w');else putR(row(6),'FLT PLAN>','w')}},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();const k=F.pg+s+i;const o=X[kind]||(X[kind]={});
    if(k==='0R5'){return kind==='TO'?openDep():openArr()}if(k==='0L6'||k==='1L6'){if(kind==='TO')return go('PDATA',0);return}if(k==='0R6'||k==='1R6')return go('FPL',0);if(k==='0L5'&&kind==='LD'){if(CFG().tc&&(o.t!=null||(m=>m&&tempOf(m.raw)!=null)((()=>{try{return wxFor(activePlan().route.dst).metar}catch(e){return null}})())))return go('TCOMP');return}
    if(!sp)return;const del=sp==='*DELETE*';
    if(k==='0L2'){if(del)o.t=null;else{const v=parseFloat(sp);if(isNaN(v)||v<-60||v>60)return msg('INVALID ENTRY');o.t=Math.round(v)}}
    else if(k==='0R2'){if(del)o.w=null;else{const m=sp.match(/^(\d{1,3})\/(\d{1,2})$/);if(!m)return msg('INVALID ENTRY');o.w={d:+m[1],s:+m[2]}}}
    else if(k==='0L3'){if(del)o.q=null;else{const m=sp.match(/\/?(\d{4})$/);if(!m)return msg('INVALID ENTRY');o.q=+m[1]}}else return msg('INVALID ENTRY');F.sp='';draw()}}}
PAGES.TAKEOFF=surfPage('TO');PAGES.LAND=surfPage('LD');
F.wt=F.wt||{};
PAGES.PPLAN={draw(){const L=legs().filter((l,i)=>i===0||(!l.hidden&&l.seg!=='MISS'));const per=4;pages(Math.max(1,Math.ceil((L.length-1)/per)));title('PERF PLAN',F.pg,F._pages);
    const fob=+PV.get('fob')||0,ff=+PV.get('ff')||0;const gs=+PV.get('tas')||120;let cum=0;const rows=L.map((l,i)=>{if(i>0)cum+=l.d||0;const m=cum/gs*60;return {l,m,f:fob&&ff?toU(fob-ff*m/60):null}});
    put(lab(1),1,'FROM  FUEL/ETE','w');F._o={};put(row(6),0,'<PERF INIT','w');if(!rows.length)return;const f0=rows[0];put(row(1),0,pad(f0.l.id,6),'w');put(row(1),6,(f0.f==null?'---':f0.f)+'/','c');put(lab(2),1,'TO','w');F._o={};
    for(let k=0;k<per;k++){const r=rows[1+F.pg*per+k];if(!r)break;const ln=2+k;put(row(ln),0,pad(r.l.id,6),'w');put(row(ln),6,(r.f==null?'---':r.f)+'/'+etef(r.m),'c');putR(row(ln),'W/T>','w');F._o['R'+ln]=r.l.id}
    put(row(6),0,'<PERF INIT','w')},
  lsk(s,i){if(s==='L'&&i===6)return go('PINIT',0);const id=F._o[s+i];if(!id)return;X.wtid=id;X.wte=Object.assign({},F.wt[id]||{});go('WINDT')}};
PAGES.WINDT={draw(){title('WIND/TEMP');const id=X.wtid;const e=X.wte;const L=legs();const l=L.find(q=>q.id===id);const crz=lvlFt(PV.get('lvl'))||5000;const alt=e.alt||crz;
    put(lab(1),1,'WAYPOINT','w');put(row(1),0,id,'w');putR(row(1),'RETURN>','w');put(lab(2),1,'ALTITUDE','w');putR(lab(2),'WIND ','w');put(row(2),0,alt>=14000?'FL'+Math.round(alt/100):String(alt),e.alt?'h':'c');
    const w=e.w||(PV.get('wind')||'0/0');const m=String(w).match(/(\d+)\/(\d+)/);putR(row(2),m?d3(+m[1])+'T/'+m[2]:'---T/--',e.w?'h':'c');putR(lab(3),'TEMP ','w');const t=e.t!=null?e.t:Math.round(15-2*alt/1000);putR(row(3),(t>=0?'+':'')+t+'°C',e.t!=null?'h':'c');
    if(Object.keys(e).length){put(row(6),0,'<CLEAR','w');putR(row(6),'ENTER>','w')}},
  lsk(s,i){const sp=F.sp.trim().toUpperCase();const e=X.wte;const k=s+i;if(k==='R1')return go('PPLAN');if(k==='L6'){X.wte={};delete F.wt[X.wtid];saveF();return draw()}if(k==='R6'){F.wt[X.wtid]=e;saveF();return go('PPLAN')}if(!sp)return;
    if(k==='L2'){const m=sp.match(/^(FL)?(\d{2,5})$/);if(!m)return msg('INVALID ENTRY');e.alt=m[1]?+m[2]*100:+m[2]}else if(k==='R2'){const m=sp.replace('T','').match(/^(\d{1,3})\/(\d{1,3})$/);if(!m)return msg('INVALID ENTRY');e.w=(+m[1])+'/'+(+m[2])}
    else if(k==='R3'){const v=parseFloat(sp.replace('+',''));if(isNaN(v))return msg('INVALID ENTRY');e.t=Math.round(v)}else return;F.sp='';draw()}};
PAGES.PDATA={draw(){pages(4);title('PERF DATA',F.pg,4);const crz=lvlFt(PV.get('lvl'))||0;const A=ap(activePlan().route.dep);const palt=F.pg===2?Math.round(A?A.e||0:0):crz;const oat=Math.round(15-2*palt/1000);const da=Math.round(palt+120*(oat-(15-2*palt/1000)));
    if(F.pg<2){put(lab(1),1,'P ALT/OAT    DENS ALT','w');put(row(1),0,palt+'/'+(oat>=0?'+':'')+oat+'°C','c');putR(row(1),String(da),'c');put(lab(2),1,'IGE<--HOV CEIL-->OGE','w');put(row(2),0,'-----','c');putR(row(2),'-----','c');
      put(lab(3),1,'HV HT<--HV--->FLYWAY','w');put(row(3),0,'----','c');putR(row(3),'HT LOSS ---','c');const cur=F.pg===1;put(lab(4),1,'SPD<-'+(cur?'CUR':'BST')+' RANGE->DIST','w');const tas=+PV.get('tas')||120;const ff=+PV.get('ff')||0,fob=+PV.get('fob')||0;
      const end=ff&&fob?(fob-burned)/ff:null;put(row(4),0,String(Math.round(cur?tas:tas*1.05)),'c');putR(row(4),end?String(Math.round(end*tas)):'---','c');put(lab(5),1,'SPD<-'+(cur?'CUR':'BST')+' ENDUR->TIME','w');put(row(5),0,String(Math.round(cur?tas:tas*0.7)),'c');putR(row(5),end?etef(end*60).replace('+',''):'----','c');
      put(row(6),0,'<CAT A','w');putR(row(6),(cur?'BEST':'CURRENT')+' SPD>','w')}
    else if(F.pg===2){put(lab(1),1,'P ALT/OAT    DENS ALT','w');put(row(1),0,palt+'/'+(oat>=0?'+':'')+oat+'°C','c');putR(row(1),String(da),'c');putC(row(2),'CATEGORY A CEILING','w');put(lab(3),1,'HELIPAD    SHORT FLD','w');put(row(3),0,'-----HD','c');putR(row(3),'-----HD','c');put(lab(4),1,'CLEAR AREA    BACKUP','w');put(row(4),0,'-----HD','c');putR(row(4),'-----HD','c')}
    else{const p=F.pd||(F.pd={ecs:'ON',eaps:'YES',eapsOn:'OFF',heat:'OFF'});put(lab(1),1,'ECS','w');put(row(1),0,p.ecs,'c');put(lab(2),1,'EAPS INSTALLED','w');put(row(2),0,p.eaps,'c');put(lab(3),1,'EAPS','w');put(row(3),0,p.eapsOn,'c');put(lab(4),1,'HEATER','w');put(row(4),0,p.heat,'c')}},
  lsk(s,i){const k=F.pg+s+i;if(k==='0R6')return go('PDATA',1);if(k==='1R6')return go('PDATA',0);if(k==='0L6'||k==='1L6')return go('PDATA',2);
    if(F.pg===3&&s==='L'){const p=F.pd||(F.pd={ecs:'ON',eaps:'YES',eapsOn:'OFF',heat:'OFF'});const t={1:'ecs',2:'eaps',3:'eapsOn',4:'heat'}[i];if(!t)return;p[t]=p[t]==='ON'?'OFF':p[t]==='OFF'?'ON':p[t]==='YES'?'NO':'YES';draw()}}};
PAGES.DESC={draw(){title('DESCENT');const L=legs();const rem=remain(L,F.pos);const tt=tocTod(L,rem,lvlFt(PV.get('lvl'))||5000);put(lab(1),1,'DES SPD','w');put(row(1),0,String(PV.get('dsc')||'---'),'c');putR(lab(1),'ANGLE ','w');putR(row(1),(+(PV.get('ang')||3)).toFixed(1)+'°','c');
    put(lab(2),1,'TOD','w');put(row(2),0,tt.tod,'c');put(lab(3),1,'DEST ELEV','w');const B=ap(activePlan().route.dst);put(row(3),0,B?String(Math.round(B.e||0)):'----','c');put(row(6),0,'<LANDING','w');putR(row(6),'PERF INIT>','w')},
  lsk(s,i){if(i===6)return go(s==='L'?'LAND':'PINIT',s==='L'?0:1);const sp=F.sp.trim();if(!sp)return;const v=+sp;if(s==='L'&&i===1){if(!(v>=40&&v<=200))return msg('INVALID ENTRY');PV.set('dsc',String(v))}else if(s==='R'&&i===1){if(!(v>=1&&v<=6))return msg('INVALID ENTRY');PV.set('ang',v.toFixed(1))}else return;F.sp='';draw()}};
// 低温補正（ICAO の簡易式：補正量＝飛行場からの高さ×(ISA−気温)/(273+気温)）
// TEMP COMP（マニュアル 3-10、実機の画面の写真）：基準の標高は着陸する滑走路の末端の標高（LANDING の ELEV）、なければ飛行場標高。
// 補正量＝(高度−基準標高)×(ISA−OAT)/(273+OAT)。結果は 10ft 単位に切り上げ（写真：4000→4400、1700→1870、80→90、510→560、MDA 580→640 がこの式で全部合う）。
// 滑走路の waypoint は 末端標高＋50ft（TCH）を DB の高度として出す（写真の RW10 0080）。
function tcEl(pl){const B=ap(pl.route.dst);const rw=arrRw(pl);const r=rw&&B?rwyOf(pl.route.dst,rw):null;return r&&r.te!=null?r.te:(B?B.e||0:0)}
function tcAlt(l,pl){if(l.alt)return String(l.alt);if(/^RW\d/.test(l.id)){const B=ap(pl.route.dst);const r=B&&B.rw.find(q=>'RW'+q.id===l.id);if(r&&r.te!=null)return String(Math.round(r.te+50))}return ''}
function tcCor(a,el,t,need){if(!need)return a;const isa=15-2*el/1000;return Math.ceil((a+Math.max(0,a-el)*(isa-t)/(273+t))/10)*10}
PAGES.TCOMP={draw(){const pl=activePlan();const B=ap(pl.route.dst);const el=tcEl(pl);const o=X.LD||{};let m=null;try{m=wxFor(pl.route.dst).metar}catch(e){}const t=o.t!=null?o.t:(m?tempOf(m.raw):null);const cfg=CFG();
    const tt=(t==null?'---':(t>0?'+':'')+t)+'°C TEMP COMP';if(!cfg.tc){title(tt);putC(row(3),'TEMP COMP CONFIG OFF','w');put(row(6),0,'<LANDING','w');return}
    const isa=15-2*el/1000;const need=t!=null&&(t<isa||(cfg.tcm==='HOTCOLD'&&t>isa));const cor=a=>tcCor(a,el,t,need);
    const L=legs().filter(l=>(l.seg==='APP'||l.seg==='MISS')&&!l.hidden&&l.pos);const NP=Math.max(1,Math.ceil(L.length/5))+1;pages(NP);title(tt,F.pg,NP);
    if(F.pg===NP-1){put(lab(1),1,'MDA','w');putR(lab(1),'COMP MDA ','w');put(row(1),0,F.mdaPub!=null?String(F.mdaPub).padStart(4,'0'):'-----','c');if(F.mdaPub!=null)putR(row(1),String(cor(F.mdaPub)).padStart(4,'0'),'g');put(row(6),0,'<LANDING','w');return}
    putR(lab(1),'DB  <-ALT->  BARO ','w');F._tc=[];
    for(let k=0;k<5;k++){const l=L[F.pg*5+k];if(!l)break;put(row(k+1),0,pad(l.id,6),'g');const la=tcAlt(l,pl);if(la){const a=+la.replace(/[^0-9]/g,'');const suf=la.replace(/[0-9]/g,'');const c=cor(a);put(row(k+1),7,String(a).padStart(4,'0')+(suf?'~'+suf+'~':''),'c');if(t==null)putR(row(k+1),'-----','c');else putR(row(k+1),String(c).padStart(4,'0')+(suf?'~'+suf+'~':''),'b');F._tc.push([l.id,c,suf])}}
    put(row(6),0,'<LANDING','w');if(t==null)putC(lab(6),'ENTER OAT ON LANDING','a');if(need||F.tcOn)putR(row(6),(F.tcOn?'REMOVE':'ACTIVATE')+'>','w')},
  lsk(s,i){if(F.pg===F._pages-1&&s==='L'&&i===1){const sp=F.sp.trim();if(!sp)return;if(sp==='*DELETE*')F.mdaPub=null;else{if(!/^\d{1,4}$/.test(sp))return msg('INVALID ENTRY');F.mdaPub=+sp}F.sp='';saveF();return draw()}
    if(i!==6)return;if(s==='L')return go('LAND');if(F.pg===F._pages-1)return;if(F.tcOn){F.tcOn=false;(F.tcIds||[]).forEach(id=>delete F.vc[id]);F.tcIds=[];msg('TEMP COMP CANCELED');return}
    const pl=activePlan();const B=ap(pl.route.dst);const el=tcEl(pl);const o=X.LD||{};let m=null;try{m=wxFor(pl.route.dst).metar}catch(e){}const t=o.t!=null?o.t:(m?tempOf(m.raw):null);if(t==null)return;const isa=15-2*el/1000;if(!(t<isa||(CFG().tcm==='HOTCOLD'&&t>isa)))return;
    F.tcIds=[];legs().filter(l=>(l.seg==='APP'||l.seg==='MISS')&&tcAlt(l,pl)&&!l.hidden).forEach(l=>{const la=tcAlt(l,pl);const a=+la.replace(/[^0-9]/g,'');const c=tcCor(a,el,t,true);F.vc[l.id]=Object.assign(F.vc[l.id]||{},{alt:String(c)+la.replace(/[0-9]/g,'')});F.tcIds.push(l.id)});F.tcOn=true;saveF();draw()}};
// RNP SETTINGS（FMS マニュアル 8-8・10-9）：1L 手入力。2L・3L・1R・2R・3R は飛行段階の値（既定は小、入れた値は大）。
// 今の段階で必要な値より大きい手入力は反転表示にして、6L NO／6R YES で確かめる
PAGES.RNPS={draw(){title('RNP SETTINGS');const r=F.rnpM,pd=X.rnpPend;put(lab(1),1,'MANUAL','w');
    if(pd!=null){put(row(1),0,pd.toFixed(2),'h')}else put(row(1),0,r?r.toFixed(2):'--.--','c');
    const P=F.rnpP||{};const v=k=>{const x=rnpPh(k).toFixed(2);return P[k]!=null?x:'~'+x+'~'};
    putR(lab(1),'ARRIVAL ','w');putR(row(1),v('arr'),'c');put(lab(2),1,'DEPART','w');put(row(2),0,v('dep'),'c');putR(lab(2),'APP RNAV/RAD ','w');putR(row(2),v('app')+'/'+v('rad'),'c');
    put(lab(3),1,'ENRT/REMOTE','w');put(row(3),0,v('enr')+'/'+v('rem'),'c');putR(lab(3),'MISSED APP ','w');putR(row(3),v('mis'),'c');
    if(pd!=null){putC(lab(5),'CONFIRM ENTRY','w');put(row(6),0,'<NO','w');putR(row(6),'YES>','w')}else putR(row(6),'PROGRESS 2>','w')},
  lsk(s,i){const sp=F.sp.trim();
    if(i===6){if(X.rnpPend!=null){if(s==='R'){F.rnpM=X.rnpPend;F.rnpW=null;saveF()}X.rnpPend=null;return draw()}if(s==='R')return go('PROG',1);return}
    if(!sp)return;const num=t=>{if(!/^\d*\.?\d+$/.test(t))return null;const x=+t;return x>0&&x<=20?x:null};
    if(s==='L'&&i===1){if(sp==='*DELETE*'){F.rnpM=null;X.rnpPend=null;F.sp='';saveF();return draw()}
      const x=num(sp);if(x==null||x<0.3)return msg('INVALID ENTRY');F.sp='';const need=rnpLeg(legs(),F.act);if(x>need){X.rnpPend=x;return draw()}F.rnpM=x;F.rnpW=null;saveF();return draw()}
    const one={R1:'arr',L2:'dep',R3:'mis'}[s+i],two={R2:['app','rad'],L3:['enr','rem']}[s+i];if(!one&&!two)return;F.rnpP=F.rnpP||{};
    if(sp==='*DELETE*'){(one?[one]:two).forEach(k=>delete F.rnpP[k]);F.sp='';saveF();return draw()}
    if(one){const x=num(sp);if(x==null)return msg('INVALID ENTRY');F.rnpP[one]=x}
    else{const [a,b]=sp.split('/');const xa=a?num(a):undefined,xb=b!=null&&b!==''?num(b):undefined;if(xa===null||xb===null||(xa===undefined&&xb===undefined))return msg('INVALID ENTRY');if(xa!==undefined)F.rnpP[two[0]]=xa;if(xb!==undefined)F.rnpP[two[1]]=xb}
    F.sp='';saveF();draw()}};
PAGES.VNAVD={draw(){title('VNAV DATA');const L=legs();const rem=remain(L,F.pos);const crz=lvlFt(PV.get('lvl'))||5000;const n=tocTodN(L,rem,crz);const gs=gsNow();const f=d=>d==null?'-----':d<=0?'PAST':nm(d)+'NM/'+etef(d/gs*60);
    put(lab(1),1,'VNAV FOM   VERT DEV','w');put(row(1),0,'36FT','c');putR(row(1),'+0FT','c');put(lab(2),1,'      DIST/ETE   ALT','w');put(row(2),0,'TOC','w');put(row(2),4,f(n.toc),'c');putR(row(2),String(crz),'c');
    put(row(3),0,'TOD','w');put(row(3),4,f(n.tod),'c');putR(row(3),String(crz),'c');put(row(6),0,'<APPRCH SPD','w');putR(row(6),'PROGRESS 2>','w')},
  lsk(s,i){if(i===6){if(s==='L'){X.aret='VNAVD';X.aretPg=0;return go('APPSPD',0)}return go('PROG',1)}}};
PAGES.AIRD={draw(){title('AIR DATA 1');const alt=lvlFt(PV.get('lvl'))||0;const tas=+PV.get('tas')||0;const isa=15-2*alt/1000;const sat=Math.round(isa);const tat=sat+Math.round(tas*tas/87000);const sg=x=>(x>=0?'+':'')+x+'°C';
    const mach=tas/(38.967*Math.sqrt(273.15+sat));put(lab(1),1,'CAS','w');putC(lab(1),'TAS','w');putR(lab(1),'MACH ','w');put(row(1),0,String(casFromTas(tas,alt)),'g');putC(row(1),String(tas),'g');putR(row(1),mach.toFixed(2).replace(/^0/,'')+'~M~','g');
    put(lab(2),0,'PRES-ALT-BARO-ALT-DENS','w');const da=Math.round(alt+120*(sat-isa));put(row(2),0,String(alt),'g');putC(row(2),String(alt),'g');putR(row(2),String(da),'g');
    put(lab(3),1,'SAT','w');putC(lab(3),'ISA DEV','w');putR(lab(3),'TAT ','w');put(row(3),0,sg(sat),'g');putC(row(3),sg(Math.round(sat-isa)),'g');putR(row(3),sg(tat),'g');
    putR(lab(4),'VS ','w');putR(row(4),flying()?'0':'0','g');putR(row(6),'PROGRESS 3>','w')},
  lsk(s,i){if(s==='R'&&i===6)go('PROG',2)}};

/* --- SEARCH・SUSPEND・INTERCEPT --- */
PAGES.SRCH={draw(){title('SEARCH PATTERNS');['SQUARE','SECTOR','LADDER','PARALLEL'].forEach((t,k)=>put(row(k+1),0,'<'+t,'w'));put(row(6),0,'<CANCEL','w')},
  lsk(s,i){if(s!=='L')return;if(i===6){X.sr=null;return go('FPL',0)}const t=['SQUARE','SECTOR','LADDER','PARALLEL'][i-1];if(!t||!X.sr)return;Object.assign(X.sr,{t,dir:'R',sp:t==='PARALLEL'||t==='LADDER'?1:2,w:t==='SECTOR'?30:t==='PARALLEL'||t==='LADDER'?6:2,len:t==='SECTOR'?10:t==='SQUARE'?16:10,spd:90});go('SRCHD')}};
PAGES.SRCHD={draw(){const r=X.sr;if(!r||!r.t){F.page='SRCH';return PAGES.SRCH.draw()}title(r.t+' SEARCH');put(lab(1),1,'START POS','w');put(row(1),0,r.id,'w');put(lab(2),1,'TURN DIR','w');put(row(2),0,'<','w');put(row(2),1,'LEFT',r.dir==='L'?'g':'w');put(row(2),6,'RIGHT',r.dir==='R'?'g':'w');
    putR(lab(2),(r.t==='LADDER'||r.t==='PARALLEL'?'PTRN TRK':'INIT TRK')+' ','w');putR(row(2),cT(r.trk),'c');
    const lbl={SQUARE:['SPACE<--LEG-->INIT LEN','MAX RADIUS'],SECTOR:['RADIAL SPACE    ANGLE','RADIUS'],LADDER:['LEG SPACE  PTRN WIDTH','PTRN LENGTH'],PARALLEL:['LEG SPACE  PTRN WIDTH','PTRN LENGTH']}[r.t];
    put(lab(3),1,lbl[0],'w');put(row(3),0,r.t==='SECTOR'?(2*r.len*Math.sin(r.w*Math.PI/360)).toFixed(1)+'NM':r.sp.toFixed(1)+'NM','c');putR(row(3),r.t==='SECTOR'?r.w+'°':r.t==='SQUARE'?r.sp.toFixed(1)+'NM':r.w.toFixed(1)+'NM','c');
    put(lab(4),1,'SPEED','w');putR(lab(4),lbl[1]+' ','w');put(row(4),0,String(r.spd),'c');putR(row(4),r.len.toFixed(1)+'NM','c');put(row(6),0,'<CLEAR','w');putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){const r=X.sr;const sp=F.sp.trim().toUpperCase();const k=s+i;if(k==='L6'){X.sr=null;return go('FPL',0)}
    if(k==='R6'){keepAct(()=>{F.pat[r.id]=F.pat[r.id]||{};F.pat[r.id].srch={t:r.t,dir:r.dir,trk:r.trk,sp:r.sp,w:r.w,len:r.len}});X.sr=null;return go('FPL',0)}
    if(k==='L2'){r.dir=r.dir==='L'?'R':'L';return draw()}if(!sp)return;const v=+sp;
    if(k==='R2'){if(!(v>=0&&v<=360))return msg('INVALID ENTRY');r.trk=v%360}else if(k==='L3'&&r.t!=='SECTOR'){if(!(v>0&&v<=20))return msg('INVALID ENTRY');r.sp=v}
    else if(k==='R3'){if(r.t==='SECTOR'){if(!(v>=10&&v<=90))return msg('INVALID ENTRY');r.w=v}else if(r.t==='SQUARE'){if(!(v>0&&v<=20))return msg('INVALID ENTRY');r.sp=v}else{if(!(v>0&&v<=50))return msg('INVALID ENTRY');r.w=v}}
    else if(k==='R4'){if(!(v>0&&v<=99))return msg('INVALID ENTRY');r.len=v}else if(k==='L4'){if(!(v>=40&&v<=200))return msg('INVALID ENTRY');r.spd=v}else return msg('INVALID ENTRY');F.sp='';draw()}};
// 捜索パターンの点（磁方位→真方位は mv で）
function srchPts(S,o,v){const T=(o.trk+v+360)%360;const sg=o.dir==='L'?-1:1;const P=[];let p=S;
  if(o.t==='SQUARE'){let h=T,len=o.sp,k=0;while(P.length<40){p=dest(p,h,len);P.push(p);if(gc(S,p)>o.len)break;h=(h+90*sg+360)%360;k++;if(k%2===0)len+=o.sp}}
  else if(o.t==='SECTOR'){let h=T;for(let k=0;k<9;k++){p=dest(p,h,o.len);P.push(p);h=(h+120*sg+360)%360;if(k%3===2)h=(h+o.w*sg+360)%360}}
  // マニュアル 6-157〜6-163：幅は初期針路の線の左右に半分ずつ振る
  else if(o.t==='LADDER'){const n=Math.max(1,Math.ceil(o.len/o.sp));const R=(T+90*sg+360)%360,Lh=(T-90*sg+360)%360;
    p=dest(p,R,o.w/2);P.push(p);let side=-1;for(let k=0;k<n;k++){p=dest(p,T,o.sp);P.push(p);p=dest(p,side<0?Lh:R,o.w);P.push(p);side=-side}}
  else{const n=Math.max(1,Math.floor(o.w/o.sp));const R=(T+90*sg+360)%360,Lh=(T-90*sg+360)%360;
    p=dest(p,Lh,o.w/2);P.push(p);let dir=1;for(let k=0;k<=n;k++){p=dest(p,dir>0?T:(T+180)%360,o.len);P.push(p);if(k<n){p=dest(p,R,o.sp);P.push(p)}dir=-dir}}
  return P.slice(0,40)}
// INTERCEPT（マニュアル 11-4〜11-9）：FROM の fix から出る方位線と、TO の fix に入る方位線の交点に *RRxx を入れる
PAGES.INTC={draw(){const x=X.ic;if(!x){F.page='FPL';return PAGES.FPL.draw()}title('INTERCEPT');if(x.arc){const l=legs()[x.ti]||{};put(lab(1),1,'FROM '+(x.hdg?'PPOS':x.from),'w');put(row(1),0,(x.r1!=null?d3(x.r1):'---')+'° '+(x.hdg?'HDG SEL':'RAD/CRS')+(x.r1==null?'  OR HDG SEL>':''),x.r1!=null?'c':'w');
      put(lab(3),1,'TO '+x.to,'w');put(row(3),0,l.arc?l.arc.r.toFixed(1)+' NM ARC '+l.arc.nav:'ARC','g');put(row(6),0,'<CLEAR','w');if(x.r1!=null)putR(row(6),'ACTIVATE>','w');return}put(lab(1),1,'FROM '+x.from,'w');put(row(1),0,(x.r1!=null?d3(x.r1):'---')+'° RAD/CRS'+(x.r1==null?' OR HDG SEL>':''),x.r1!=null?'c':'w');
    put(lab(3),1,'TO '+x.to,'w');put(row(3),0,(x.r2!=null?d3(x.r2):'---')+'° RAD   OR   CRS '+(x.r2!=null?d3((x.r2+180)%360):'---')+'°',x.r2!=null?'c':'w');put(row(6),0,'<CLEAR','w');if(x.r1!=null&&x.r2!=null)putR(row(6),'ACTIVATE>','w')},
  lsk(s,i){const x=X.ic;const sp=F.sp.trim();const k=s+i;if(k==='L6'){X.ic=null;return go('FPL',0)}
    if(x.arc){const L=legs();const l=L[x.ti];if(k==='R6'&&x.r1!=null){const v=mv(activePlan());const a=x.hdg?F.pos:(L[x.fi]&&L[x.fi].pos);if(!a||!l||!l.arc)return msg('INVALID ENTRY');const p=arcIsect(a,(x.r1+v+360)%360,l.arc.c,l.arc.r);if(!p)return msg('NO CRS TO ARC INTERCEPT');
        let n=1;const used=Object.values(F.arcInt||{}).map(q=>q.id);while(used.includes('*INT'+String(n).padStart(2,'0')))n++;F.arcInt=Object.assign({},F.arcInt||{},{[l.id]:{id:'*INT'+String(n).padStart(2,'0'),p}});saveF();X.ic=null;const L2=legs();const q=L2.findIndex(o=>o.tmp==='arcint');if(x.hdg&&q>0){F.act=q;F.dto={i:q,from:F.pos.slice(),t:Date.now()}}return go('FPL',0)}
      if(k==='R1'&&x.r1==null){if(needPos())return;x.hdg=true;x.r1=Math.round(trackNow(L)||0);return draw()}if(k==='L1'&&sp){const n=+sp;if(!(n>=0&&n<=360))return msg('INVALID ENTRY');x.hdg=false;x.r1=n%360;F.sp='';return draw()}return}
    if(k==='R6'&&x.r1!=null&&x.r2!=null){const v=mv(activePlan());const L=legs();const a=L[x.fi]&&L[x.fi].pos,b=L[x.ti]&&L[x.ti].pos;if(!a||!b)return msg('INVALID ENTRY');const p=isect(a,(x.r1+v+360)%360,b,(x.r2+v+360)%360);if(!p)return msg('NO INTERCEPT');
      const l=L[x.ti];const id=tmpWpt('RR',p,'');F.page='FPL';if(l.seg==='ENR'&&l.ei!=null)edit(pl=>enrInsert(pl,l.ei,id));else if(!procPin(l,id))return msg('INVALID ENTRY');X.ic=null;return go('FPL',0)}
    if(k==='R1'&&x.r1==null){x.r1=Math.round(trackNow(legs())||0);return draw()}
    if(!sp)return;const n=+sp;if(!(n>=0&&n<=360))return msg('INVALID ENTRY');if(k==='L1')x.r1=n%360;else if(k==='L3')x.r2=n%360;else if(k==='R3')x.r2=(n+180)%360;else return;F.sp='';draw()}};

/* ====== 第3弾：マニュアルどおり（2026-12-22） ====== */
const CFG=()=>{F.cfg=F.cfg||{};const c=F.cfg;if(c.bank==null)c.bank=15;['auto','org','fkp'].forEach(k=>{if(c[k]==null)c[k]=false});if(c.spm==null)c.spm=true;if(c.tcm==null)c.tcm=c.tc===false?'OFF':'COLD';c.tc=c.tcm!=='OFF';c.out=c.out||{mcdu:true,prn:false,sto:true};return c};
// 真方位／磁方位の表示（MAINTENANCE 3/3）
function cT(m){return F.trueHdg?d3((m+mv(activePlan())+360)%360)+'T':d3(m)+'°'}
// 旋回率：バンク角（FLIGHT CONFIG の BANK FACTOR、手順は 20°）
function turnRate(to,gs){const b=to&&/SID|STAR|APP|MISS/.test(to.seg)?20:Math.max(1,CFG().bank);return Math.max(0.5,1091*Math.tan(b*Math.PI/180)/Math.max(40,gs))}

/* --- 速度コマンド（マニュアル 9-56〜9-62） --- */
function spdInfo(){const L=legs();const rem=remain(L,F.pos);const crzFt=lvlFt(PV.get('lvl'))||5000;const ph=phase(L,rem);const a=L[F.act];
  if(F.mot){const fi=L.findIndex(l=>l.motK==='FHAF');if(F.act<=fi){const w=windNow();return {m:'MOT SPD',v:Math.max(60,Math.round(60+(w?w.s:0)))}}return {m:'',v:null}}
  if(F.spdMan)return {m:'MAN SPD',v:F.spdMan};
  if(F.spdLatch)return {m:'LATCHED',v:F.spdLatch};
  if(F.spdGA&&a&&a.seg==='MISS')return {m:'GA SPD',v:+PV.get('ga')||80};
  const dst=ap(activePlan().route.dst);const firstApp=L.findIndex(l=>l.seg==='APP');
  const inApp=(a&&(a.seg==='APP'||a.seg==='MISS'))||(rem.tot!=null&&rem.tot<=(+PV.get('appd')||15)&&dst)||(firstApp>=F.act&&L[firstApp]&&L[firstApp].pos&&F.pos&&gc(F.pos,L[firstApp].pos)<=5);
  // 地点の速度制限：上昇中はその地点まで、巡航・降下中はその地点から先
  if(ph==='CLB'){for(let i=F.act;i<L.length;i++){const v=F.vc[L[i].id];if(v&&v.spd)return {m:'WPT SPD',v:+v.spd}}}
  else{for(let i=F.act-1;i>=1;i--){const v=F.vc[L[i].id];if(v&&v.spd)return {m:'WPT SPD',v:+v.spd}}const t=L[F.act];const v=t&&F.vc[t.id];if(v&&v.spd&&rem.to!=null&&rem.to/Math.max(1,gsNow())*60<=2)return {m:'WPT SPD',v:+v.spd}}
  if(inApp&&PV.get('app'))return {m:'APP SPD',v:+PV.get('app')};
  const o=L[0],d0=o&&o.pos&&F.pos?gc(o.pos,F.pos):99;if(flying()&&d0<4&&ph==='CLB')return {m:'DEP SPD',v:Math.min(+PV.get('clb')||120,200)};
  return {m:ph==='CLB'?'CLB SPD':ph==='DES'?'DES SPD':'CRZ SPD',v:+(ph==='CLB'?(PV.get('clb')||0):ph==='DES'?(PV.get('dsc')||0):(PV.get('crz')||casFromTas(+PV.get('tas')||120,crzFt)))||null}}
function windNow(){const w=String(PV.get('wind')||'').match(/^(\d{1,3})\/(\d{1,3})$/);return w?{d:+w[1],s:+w[2]}:null}

/* --- MOT（Mark on Target、マニュアル 6-166〜6-177） --- */
const MOTC=new WeakMap();
function motMerge(B){const M=F.mot;const c=MOTC.get(B);if(c&&c.v===M.v)return c.L;
  const v=mv(activePlan());const out=[{id:'PPOS',seg:'MOT',mot:1,pos:M.p0,alt:'',tmp:'mot'},{id:'(TURN)',seg:'MOT',mot:1,hidden:true,pos:M.tp,alt:'',tmp:'mot'},
    {id:'FHAF',seg:'MOT',mot:1,motK:'FHAF',pos:M.fhaf,alt:'250',tmp:'mot'},{id:'HOV',seg:'MOT',mot:1,motK:'HOV',pos:M.hov,alt:'50',tmp:'mot'},{id:M.id,seg:'MOT',mot:1,motK:'MOT',pos:M.p,alt:'50',tmp:'mot'},
    {id:M.sid,seg:'MOT',mot:1,motK:'SUS',discoBefore:true,pos:M.sus,alt:'',tmp:'mot'},...B.slice(M.act0)];
  for(let i=1;i<out.length;i++){const a=out[i-1].pos,b=out[i].pos;if(a&&b&&!out[i].arc){out[i]=Object.assign({},out[i],{d:gc(a,b),crs:magOf(crs(a,b),v)})}}
  out.slot=out.length;out.E=B.E;out.C=B.C;MOTC.set(B,{v:M.v,L:out});return out}
function motPush(){if(F.src!=='SIM'&&!F.pos)return msg('MOT NOT AVAILABLE');if(!F.pos||!flying())return msg('MOT NOT AVAILABLE');
  if(Math.abs(F.pos[0])>=89)return msg('MOT NOT AVAILABLE');if(gsNow()<60)return msg('MOT NOT AVAILABLE');
  const B=legsOf(activePlan());let act0=F.mot?F.mot.act0:F.act;const a=B[act0];
  if(!F.mot&&(!a||!(legOfs(B,act0)||a.seg==='TMP')||F.missAct))return msg('MOT NOT AVAILABLE');
  // 飛行番号（1〜9）と文字（A〜Z）
  const to=F.fs&&F.fs.to;if(F.motTo!==to){F.motTo=to;F.motF=((F.motF||0)%9)+1;F.motL=0}const id='MOT'+F.motF+String.fromCharCode(65+(F.motL%26));F.motL++;
  const p=F.pos.slice();const w=windNow();const fc=w&&w.s>0?w.d:((F.hdgT!=null?F.hdgT:0)+180)%360;// 最終進入は風に向かう（風なしは逆方位：推定）
  const hov=dest(dest(p,(fc+180)%360,0.0247),(fc+270)%360,0.0247);const fhaf=dest(hov,(fc+180)%360,0.63);const tp=dest(fhaf,(fc+180)%360,0.8);
  // SUS：今の区間に投影した点
  let sus=F.pos.slice();const fr=B[act0-1],tt=B[act0];if(fr&&tt&&fr.pos&&tt.pos){const lc=crs(fr.pos,tt.pos),df=gc(fr.pos,F.pos),bf=crs(fr.pos,F.pos);const al=Math.max(0,Math.min(gc(fr.pos,tt.pos),df*Math.cos((bf-lc)*Math.PI/180)));sus=dest(fr.pos,lc,al)}
  // HOLD・ORBIT 中なら、パターンを終える（fix は残す）
  if(F.hs){const l=B[F.hs.i];if(l)delete F.holds[l.id];F.hs=null;F.holdExit=false}if(F.os){const l=B[F.os.i];if(l&&F.pat[l.id])delete F.pat[l.id].orbit;F.os=null}
  pwAdd(id,[+p[0].toFixed(5),+p[1].toFixed(5)],'MOT',false);
  const srch=!!(a&&a.tmp==='srch');F.mot={v:Date.now(),id,p,p0:p,hov,fhaf,tp,sus,sid:'SUS'+String(F.motF).padStart(2,'0'),act0,srch,fc};F.motSus=null;F.susp=false;F.dto=null;F.vec=null;F.act=1;F.pg=0;F.dirMode=false;F.mod=null;saveF();go('FPL',0)}
function motCancel(tu){const M=F.mot;if(!M)return;F.mot=null;F.act=M.act0;F.tdI=null;
  if(tu){F.dto={i:M.act0,from:M.p.slice(),t:Date.now()};F.motSus=null}else F.motSus={sus:M.sus,srch:M.srch};saveF();draw()}
function motResume(){const s=F.motSus;F.motSus=null;F.dto={i:F.act,from:s&&s.srch?s.sus.slice():F.pos.slice(),t:Date.now()};draw()}
function motGs(L){const M=F.mot;const fi=L.findIndex(l=>l.motK==='FHAF'),hi=L.findIndex(l=>l.motK==='HOV');const g0=gsNow();
  if(F.act<=fi){const d=gc(F.pos,M.fhaf);return d<1.5?Math.max(60,Math.min(g0,60+(g0-60)*(d/1.5))):g0}
  if(F.act===hi){const d=gc(F.pos,M.hov);return Math.max(2,60*Math.min(1,d/0.63))}return 0}
// MOT 中の ACTIVE FLT PLAN（1L MOT MODE、2L〜5L waypoint、6L CANCEL）
function motFplDraw(L){const it=[];for(let i=F.act;i<L.length;i++){const l=L[i];if(l.hidden)continue;if(l.discoBefore)it.push({disco:true});it.push({i,l});if(l.seg==='MISS'&&!F.missAct)break}
  const n=1+Math.max(0,Math.ceil((it.length-4)/5));pages(n);title('ACTIVE FLT PLAN',F.pg,n);F._sl=[];
  const fi=L.findIndex(l=>l.motK==='FHAF');const sp=spdInfo();
  const k0=F.pg===0?0:4+(F.pg-1)*5,l0=F.pg===0?2:1;
  if(F.pg===0){put(row(1),0,'MOT MODE','g');if(sp.v!=null&&F.act<=fi){putR(lab(1),sp.m+' ','w');putR(row(1),String(sp.v),'c')}}
  for(let k=0;l0+k<=5;k++){const o=it[k0+k];if(!o)break;const ln=l0+k;F._sl[ln]=o;
    if(o.disco){putC(row(ln),'- DISCONTINUITY -','w');continue}
    legLine(ln,o.l,o.i,cumDist(L),{L});const l=o.l;const bf=F.act<=fi;
    if(l.motK==='FHAF')putR(row(ln),(bf?'60/':'')+'0250','c');else if(l.motK==='HOV')putR(row(ln),'3.0°/0050','c');else if(l.motK==='MOT')putR(row(ln),(bf?'0/':'')+'0050','c')}
  if(F.dirMode){put(lab(1),0,'----- ','w');put(lab(1),6,'DIRECT','b');return}
  put(row(6),0,'<CANCEL','w');const p6=fpl6(L);if(p6.r)putR(row(6),p6.r+'>','w');F._p6={l:'CANCEL MOT',r:p6.r}}
function motFplLsk(s,i,L){const sp=F.sp.trim().toUpperCase();
  if(i===6){if(s==='L')return motCancel(false);const t=F._p6&&F._p6.r;if(t==='ARRIVAL')return openArr();if(t==='PERF INIT')return go('PINIT',0);return}
  const o=(F._sl||[])[i];if(!o||o.disco)return sp?msg('INVALID ENTRY'):undefined;const l=o.l;
  if(F.dirMode&&s==='L'){if(l.motK==='FHAF')return msg('INVALID ENTRY');if(l.mot){F.act=o.i;F.dto={i:o.i,from:F.pos.slice(),t:Date.now()};F.dirMode=false;F.sp='';return draw()}
    const id=l.id;const M=F.mot;F.mot=null;F.act=M.act0;const B=legs();const k=B.findIndex((q,j)=>j>=M.act0&&q.id===id);F.dirMode=false;if(k<0)return draw();F.act=k;F.dto={i:k,from:F.pos.slice(),t:Date.now()};F.sp='';return draw()}
  if(!sp){F.sp=l.id;return draw()}return msg('INVALID ENTRY')}

/* --- CHANGE ACT LEG（マニュアル 9-19）：飛行中に TO の waypoint を消すと、確認してから次の waypoint へ直行 --- */
function calDraw(){title('ACTIVE FLT PLAN');const c=F.cal;putC(row(2),'DELETE '+c.id,'w');putC(row(3),'TO WAYPOINT WILL BE','w');putC(row(4),'REPLACED','w');put(row(6),0,'<CANCEL','w');putR(row(6),'CHANGE ACT LEG>','w')}
function calLsk(s,i){if(i!==6)return;const c=F.cal;F.cal=null;if(s==='L'){F.sp='';return draw()}
  if(c.proc)procDel(c.l);else edit(pl=>enrDelete(pl,c.ei));const L=legs();const k=Math.min(c.li,L.length-1);F.act=k;F.dto=F.pos?{i:k,from:F.pos.slice(),t:Date.now()}:null;draw()}

/* --- DME アークの区間（進入のアーク）とアークへの INTERCEPT（マニュアル 11-22〜11-28） --- */
const ARCL='ABCDEFGHIJKLMNOPQRSTUVWXYZ';
function arcInsert(out,x,pl){if(!x.arc||!pl)return;const nav=fixPos(x.arc[0]);if(!nav)return;const A=ap(pl.route.dst);const mvA=A&&A.mv!=null?A.mv:-8;
  const ii=out.findIndex(o=>o.seg==='APP'&&o.role==='IF');if(ii<1)return;const IF=out[ii];if(!IF.pos)return;const D=+x.arc[1];if(!(D>=2))return;
  const ifR=crs(nav,IF.pos);const dd=(a,b)=>Math.abs(((a-b+540)%360)-180);
  const cand=(x.arc[2]||[]).map(r=>({m:r,t:(r+mvA+360)%360})).filter(r=>dd(r.t,ifR)>=5&&dd(r.t,ifR)<=90).sort((a,b)=>dd(a.t,ifR)-dd(b.t,ifR))[0];if(!cand)return;
  const sgn=((ifR-cand.t+540)%360)-180>0?1:-1;const ai=(F.arcInt||{})[IF.id];
  const sp=ai?{id:ai.id,seg:'APP',via:IF.via,pos:ai.p,alt:'',tmp:'arcint'}:{id:'D'+d3(cand.m)+(ARCL[Math.round(D)-1]||'X'),seg:'APP',via:IF.via,pos:dest(nav,cand.t,D),alt:'',arcStart:true};
  // アークの手前の waypoint（中心の VOR など）からアークの始点まで
  out.splice(ii,0,sp);IF.arc={c:nav,r:D,dir:sgn>0?'R':'L',nav:x.arc[0]}}
function arcLen(l,a){const R=l.arc.r;const b1=crs(l.arc.c,a),b2=crs(l.arc.c,l.pos);let d=((b2-b1)*(l.arc.dir==='R'?1:-1)+720)%360;return R*d*Math.PI/180}
function arcGuide(st,to,nx,gs,dt){const c=to.arc.c,R=to.arc.r,sg=to.arc.dir==='R'?1:-1;const b=crs(c,st.pos),e=gc(c,st.pos)-R;
  const des=(b+sg*90+sg*Math.max(-45,Math.min(45,e*35))+360)%360;let diff=((des-st.hdg+540)%360)-180;const mx=turnRate(to,gs)*dt;st.hdg=(st.hdg+Math.max(-mx,Math.min(mx,diff))+360)%360;
  st.pos=dest(st.pos,st.hdg,gs*dt/3600);const be=crs(c,to.pos);const rem=sg*(((be-crs(c,st.pos)+540)%360)-180);
  let lead=0.08;if(nx&&nx.pos){const c2=crs(to.pos,nx.pos);const tg=(be+sg*90+360)%360;const dl=Math.abs(((c2-tg+540)%360)-180);const r=gs*57.2958/(3600*turnRate(to,gs));lead=Math.max(0.08,Math.min(r*Math.tan(Math.min(dl,150)*Math.PI/360),1))}
  return rem*Math.PI/180*R<=lead||gc(st.pos,to.pos)<0.05?'seq':''}
// アークへの INTERCEPT：FROM の waypoint からのラジアルとアークの交点
function arcIsect(a,brg,c,R){const k=Math.cos(a[0]*Math.PI/180);const ax=(a[1]-c[1])*60*k,ay=(a[0]-c[0])*60;const ux=Math.sin(brg*Math.PI/180),uy=Math.cos(brg*Math.PI/180);
  const bq=ax*ux+ay*uy,cq=ax*ax+ay*ay-R*R;const disc=bq*bq-cq;if(disc<0)return null;const ts=[-bq-Math.sqrt(disc),-bq+Math.sqrt(disc)].filter(t=>t>0.05);if(!ts.length)return null;const t=Math.min(...ts);return dest(a,brg,t)}

/* --- 極地（マニュアル 6-184） --- */
function polarChk(){if(!F.pos)return;const la=Math.abs(F.pos[0]);if(!F.polar&&la>89){F.polar=true;if(F.ofs){F.ofs='';F.ofsW=false}msg('ENTERING POLAR REGION')}else if(F.polar&&la<88){F.polar=false;msg('EXITING POLAR REGION')}}

/* --- FMS SETUP・FLIGHT CONFIG・FLIGHT SUMMARY OUTPUT・ENGINEER DATA・RETURN TO SERVICE・PARALLAX --- */
const onf=b=>b?'ON':'OFF';
PAGES.FCONF={draw(){pages(2);title('FLIGHT CONFIG',F.pg,2);const c=CFG();const alt=(ln,cur,nxt)=>{put(row(ln),0,cur,'g');putR(row(ln),'OR ~'+nxt+'~>','w')};
    if(F.pg===0){put(lab(1),1,'BANK FACTOR','w');put(row(1),0,c.bank+'° ~(1-15)~','g');put(lab(2),1,'FPL AUTO PAGE','w');alt(2,onf(c.auto),onf(!c.auto));put(lab(3),1,'ORG/DEST DISPLAY','w');alt(3,onf(c.org),onf(!c.org));put(lab(4),1,'SPECIAL MISSIONS','w');alt(4,onf(c.spm),onf(!c.spm))}
    else{put(lab(1),1,'FUNCTION KEY PAGING','w');alt(1,onf(c.fkp),onf(!c.fkp));const o=c.out;put(lab(2),1,'FLIGHT SUMMARY OUTPUT','w');put(row(2),0,[o.mcdu&&'MCDU',o.prn&&'PRINTER',o.sto&&'STORAGE'].filter(Boolean).join('/')||'NONE','g');putR(row(2),'OR>','w');
      put(lab(3),1,'TEMP COMP CONFIG','w');put(row(3),0,c.tcm==='HOTCOLD'?'HOT & COLD':c.tcm,'g');putR(row(3),'OR>','w');put(lab(4),1,'SBAS','w');alt(4,onf(c.sbas!==false),onf(c.sbas===false))}
    put(row(6),0,'<SETUP','w')},
  lsk(s,i){const c=CFG();const sp=F.sp.trim();if(s==='L'&&i===6)return go('SETUP');
    if(F.pg===0){if(s==='L'&&i===1){if(!sp)return;if(!/^\d{1,2}$/.test(sp)||+sp<1||+sp>15)return msg('INVALID ENTRY');c.bank=+sp;F.sp=''}else if(s==='R'&&i===2)c.auto=!c.auto;else if(s==='R'&&i===3)c.org=!c.org;else if(s==='R'&&i===4)c.spm=!c.spm;else return}
    else{if(s==='R'&&i===1)c.fkp=!c.fkp;else if(s==='R'&&i===2)return go('FSOUT');else if(s==='R'&&i===3)return go('TCCONF');else if(s==='R'&&i===4)c.sbas=c.sbas===false;else return}saveF();draw()}};
PAGES.FSOUT={draw(){title('FLIGHT SUMMARY OUTPUT');const o=CFG().out;putR(row(1),'RETURN>','w');const alt=(ln,lb,v)=>{put(lab(ln),1,lb,'w');put(row(ln),0,onf(v),'g');putR(row(ln),'OR ~'+onf(!v)+'~>','w')};alt(2,'MCDU',o.mcdu);alt(3,'PRINTER',o.prn);alt(4,'STORAGE',o.sto);
    put(lab(5),1,'FLTSUM STORAGE DEVICE','w');put(row(5),0,'LAN','g')},
  lsk(s,i){const o=CFG().out;if(s!=='R')return;if(i===1)return go('FCONF',1);if(i===2)o.mcdu=!o.mcdu;else if(i===3)o.prn=!o.prn;else if(i===4)o.sto=!o.sto;else return;saveF();draw()}};
// TEMP COMP CONFIG（マニュアル 9-38〜9-40）
PAGES.TCCONF={draw(){title('TEMP COMP CONFIG');const c=CFG();put(row(1),0,'<OFF'+(c.tcm==='OFF'?' (ACT)':''),'w');putR(row(1),'RETURN>','w');put(row(2),0,'<COLD'+(c.tcm==='COLD'?' (ACT)':''),'w','l');put(row(3),0,'<HOT & COLD'+(c.tcm==='HOTCOLD'?' (ACT)':''),'w')},
  lsk(s,i){const c=CFG();if(s==='R'&&i===1)return go('FCONF',1);if(s!=='L'||i>3)return;c.tcm=['OFF','COLD','HOTCOLD'][i-1];c.tc=c.tcm!=='OFF';saveF();draw()}};
PAGES.ENGR={draw(){title('ENGINEER DATA');const L=[['<DEBUG','NT DATA>'],['<DB VERIFY','DB HELP>'],['<CLEAR CDB','FPL WPTS>'],['<VN DATA','ZERO BITE>'],['<RM INDEX','QUERY INFO>']];L.forEach((x,k)=>{put(row(k+1),0,x[0],'w');putR(row(k+1),x[1],'w')})},
  lsk(s,i){const k=s+i;if(k==='R1')return go('NTDATA',0);if(k==='R3')return go('FPLWPT',0);if(k==='L4')return go('VNDATA',0);if(k==='L3'){if(F.opm==='DUAL'||F.opm==='INITIATED XFR')return msg('NOT AVAILABLE IN DUAL');X.cdb={};return go('CLRCDB')}
    if(k==='L2')return msg('DB VERIFY COMPLETE');if(k==='R4')return msg('BITE CLEARED');if(k==='L1'||k==='R2'||k==='L5'||k==='R5')return msg('NOT AVAILABLE')}};
PAGES.NTDATA={draw(){const o=closestNav(F.pos||(legs()[0]||{}).pos,10)||[];pages(Math.max(1,Math.ceil(o.length/5)));title('NT DATA',F.pg,F._pages);o.slice(F.pg*5,F.pg*5+5).forEach((c,k)=>{const q=navFreq(c.id,F.pos)||{};put(lab(k+1),1,c.id,'w');put(row(k+1),0,String(q.f||'---.--')+' '+(c.d!=null?nm(c.d)+'NM':''),'g')});putR(row(6),'RETURN>','w')},
  lsk(s,i){if(s==='R'&&i===6)go('ENGR')}};
PAGES.FPLWPT={draw(){const L=legs();pages(Math.max(1,L.length));title('FPL WPTS',F.pg,F._pages);const l=L[F.pg]||{};put(lab(1),1,'IDENT  SEG','w');put(row(1),0,pad(String(l.id||''),8)+(l.seg||''),'g');put(lab(2),1,'POSITION','w');put(row(2),0,l.pos?llTxt(l.pos):'--','g');
    put(lab(3),1,'CRS  DIST','w');put(row(3),0,(l.crs!=null?cT(l.crs):'---')+' '+(l.d!=null?nm(l.d):'--'),'g');put(lab(4),1,'ALT  VIA','w');put(row(4),0,String(l.alt||'-----')+' '+String(l.via||''),'g');if(l.arc)put(row(5),0,'ARC '+l.arc.nav+' '+l.arc.r.toFixed(1)+l.arc.dir,'g');putR(row(6),'RETURN>','w')},
  lsk(s,i){if(s==='R'&&i===6)go('ENGR')}};
PAGES.VNDATA={draw(){const L=legs().filter(l=>l.alt||(F.vc[l.id]||{}).alt);pages(Math.max(1,Math.ceil(L.length/5)));title('VN DATA',F.pg,F._pages);L.slice(F.pg*5,F.pg*5+5).forEach((l,k)=>{const v=F.vc[l.id]||{};put(lab(k+1),1,l.id,'w');put(row(k+1),0,String(v.alt||l.alt)+(v.spd?' '+v.spd+'KT':''),'g')});if(!L.length)putC(row(3),'NO VNAV DATA','w');putR(row(6),'RETURN>','w')},
  lsk(s,i){if(s==='R'&&i===6)go('ENGR')}};
PAGES.CLRCDB={draw(){const x=X.cdb||{};title('CLEAR CDB');if(x.conf){putC(row(2),'CONFIRM CLEAR','w');putC(row(3),x.conf,'w');put(row(6),0,'<NO','w');putR(row(6),'YES>','w');return}
    put(row(1),0,'<PILOT WAYPOINTS','w');put(row(2),0,'<FLIGHT PLANS','w');put(row(3),0,'<NOTAMS','w');putR(row(6),'RETURN>','w')},
  lsk(s,i){const x=X.cdb=X.cdb||{};if(x.conf){if(i!==6)return;if(s==='R'){if(x.conf==='PILOT WAYPOINTS'){Object.keys(F.pw).forEach(k=>{if(!F.pw[k].tmp)delete F.pw[k]});try{pwApply()}catch(e){}}else if(x.conf==='FLIGHT PLANS')F.fpls={};else F.notam=[];saveF();msg('CDB CLEARED')}x.conf=null;return draw()}
    if(s==='R'&&i===6)return go('ENGR');if(s==='L'&&i>=1&&i<=3){x.conf=['PILOT WAYPOINTS','FLIGHT PLANS','NOTAMS'][i-1];draw()}}};
PAGES.RTS={draw(){title('RETURN TO SERVICE');put(lab(1),3,'ID: EMU7.3','w');put(row(1),2,'FMS: EMULATOR','w','s');put(lab(2),1,'ACDB: 00000000-000-00','w');put(row(6),0,'<MAINTENANCE','w');putR(row(6),'NAV IDENT>','w')},
  lsk(s,i){if(i!==6)return;if(s==='L')return go('MAINT',2);go('IDENT')}};
PAGES.MCDUM={draw(){title('MCDU MAINTENANCE');put(row(1),0,'<MCDU STATUS','w');putR(row(5),'PARALLAX>','w');putR(row(6),'RETURN>','w')},
  lsk(s,i){if(s==='L'&&i===1)return go('MCDUST');if(s==='R'&&i===5){X.plxB=F.page;return go('PLX')}if(s==='R'&&i===6)go('MENU')}};
PAGES.PLX={draw(){title('PARALLAX ADJUST');put(row(1),0,'<UP','w','l');put(row(2),0,'<LEFT','w','l');putR(row(2),'RIGHT>','w','l');put(row(6),0,'<DOWN','w');putR(row(6),'RETURN>','w')},
  lsk(s,i){const p=F.plx=F.plx||{x:0,y:0};const k=s+i;if(k==='R6'){saveF();return go('MCDUM')}if(k==='L1')p.y=Math.max(-8,p.y-1);else if(k==='L6')p.y=Math.min(8,p.y+1);else if(k==='L2')p.x=Math.max(-8,p.x-1);else if(k==='R2')p.x=Math.min(8,p.x+1);else return;plxApply();draw()}};
// 同心ノブ（Primus EPIC 10-15）：RADIO ページの枠の値を変える。外側（大）＝上の桁、内側（小）＝下の桁
function knobTurn(ring,step){if(F.page!=='RADIO'){F.kro=(F.kro||0)+(ring==='o'?step*24:0);F.kri=(F.kri||0)+(ring==='i'?step*24:0);knobUI();return}
  const r=F.radio;const b=F.tbox||'com1';const wrap=(v,lo,hi)=>{const n=hi-lo;return ((v-lo)%n+n)%n+lo};
  if(b==='com1'||b==='com2'){let v=+r[b]||118;const mhz=Math.floor(v+1e-6),khz=Math.round((v-mhz)*1000);if(ring==='o')v=wrap(mhz+step,118,137)+khz/1000;else{let k2=khz+step*25;if(k2>=1000)k2-=1000;if(k2<0)k2+=1000;v=mhz+k2/1000}r[b]=v.toFixed(3)}
  else if(b==='nav1'||b==='nav2'){const n=b==='nav1'?1:2;let v=+r[b];if(!(v>=108))v=108;const mhz=Math.floor(v+1e-6),khz=Math.round((v-mhz)*100);if(ring==='o')v=wrap(mhz+step,108,118)+khz/100;else{let k2=khz+step*5;if(k2>=100)k2-=100;if(k2<0)k2+=100;v=mhz+k2/100}r[b]=v.toFixed(2);F['nav'+n]=navByFreq(v,F.pos)||''}
  else if(b==='adf'){let v=+r.adf||190;v=Math.max(190,Math.min(1799.5,v+(ring==='o'?step*10:step*0.5)));r.adf=v%1?v.toFixed(1):String(v)}
  else if(b==='xpdr'){const o=String(r.xpdr||'2000').padStart(4,'0');let hi=parseInt(o.slice(0,2),8),lo=parseInt(o.slice(2),8);if(ring==='o')hi=(hi+step+64)%64;else lo=(lo+step+64)%64;r.xpdr=hi.toString(8).padStart(2,'0')+lo.toString(8).padStart(2,'0')}
  if(ring==='o')F.kro=(F.kro||0)+step*24;else F.kri=(F.kri||0)+step*24;saveF();knobUI();draw()}
function knobUI(){const k=document.getElementById('fmsKnob');if(!k)return;k.querySelector('.ko').style.transform=`rotate(${F.kro||0}deg)`;k.querySelector('.ki').style.transform=`translate(-50%,-50%) rotate(${F.kri||0}deg)`;k.setAttribute('aria-valuetext',F.page==='RADIO'?(F.tbox||'com1').toUpperCase()+' '+(F.radio[F.tbox||'com1']||''):'RADIO ページで使う')}
// ノブの位置と大きさ（実機の写真：RADIO の右・BRT／DIM の下、7 列目からロッカーの右端までの幅。数字キーはノブの下から）
function knobLayout(){const k=document.getElementById('fmsKnob'),m=document.querySelector('#fms .fz-mcdu');if(!k||!m)return;const fk=m.querySelector('.fz-fk'),nu=m.querySelector('.fz-nu'),rock=m.querySelector('.fz-rock');if(!fk||!nu||!rock)return;
  const keys=fk.querySelectorAll(':scope > .k');const c7=keys[6],r2=keys[7];if(!c7||!r2)return;nu.style.paddingTop='0px';
  const M=m.getBoundingClientRect(),A=c7.getBoundingClientRect(),B=r2.getBoundingClientRect(),Rk=rock.getBoundingClientRect(),N=nu.getBoundingClientRect();
  const D=Math.round(Math.min(Rk.right-A.left,(Rk.right-A.left)));const top=B.top-M.top+m.scrollTop-2;const left=Rk.right-M.left-D;
  k.style.width=D+'px';k.style.height=D+'px';k.style.left=left+'px';k.style.top=top+'px';
  const bottom=B.top-2+D;nu.style.paddingTop=Math.max(0,Math.round(bottom+8-N.top))+'px'}
function knobInit(){const k=document.getElementById('fmsKnob');if(!k)return;let st=null;
  const ang=e=>{const b=k.getBoundingClientRect();return Math.atan2(e.clientY-(b.top+b.height/2),e.clientX-(b.left+b.width/2))*180/Math.PI};
  const ringOf=e=>{const b=k.getBoundingClientRect();const d=Math.hypot(e.clientX-(b.left+b.width/2),e.clientY-(b.top+b.height/2));return d<b.width*0.29?'i':'o'};
  k.addEventListener('pointerdown',e=>{e.preventDefault();st={a:ang(e),ring:ringOf(e),moved:false,acc:0,x:e.clientX};try{k.setPointerCapture(e.pointerId)}catch(x){}});
  k.addEventListener('pointermove',e=>{if(!st)return;let d=ang(e)-st.a;if(d>180)d-=360;if(d<-180)d+=360;st.a=ang(e);st.acc+=d;if(Math.abs(st.acc)>4)st.moved=true;while(st.acc>=24){knobTurn(st.ring,1);st.acc-=24}while(st.acc<=-24){knobTurn(st.ring,-1);st.acc+=24}});
  k.addEventListener('pointerup',e=>{if(st&&!st.moved){const b=k.getBoundingClientRect();knobTurn(st.ring,e.clientX<b.left+b.width/2?-1:1)}st=null});
  k.addEventListener('pointercancel',()=>{st=null});
  k.addEventListener('wheel',e=>{e.preventDefault();knobTurn(e.shiftKey?'i':ringOf(e),e.deltaY<0?1:-1)},{passive:false});
  knobLayout();setTimeout(knobLayout,50);window.addEventListener('resize',()=>knobLayout());try{new ResizeObserver(()=>knobLayout()).observe(document.querySelector('#fms .fz-mcdu'))}catch(x){}
  k.addEventListener('keydown',e=>{const m={ArrowUp:['o',1],ArrowDown:['o',-1],ArrowRight:['i',1],ArrowLeft:['i',-1]}[e.key];if(m){e.preventDefault();knobTurn(m[0],m[1])}});knobUI()}
function plxApply(){const el=document.getElementById('fmsScr');if(!el)return;const p=F.plx||{x:0,y:0};el.style.transform=p.x||p.y?`translate(${p.x*2}px,${p.y*2}px)`:'';el.style.filter=F.brt&&F.brt!==1?`brightness(${F.brt})`:''}
// DATA LOAD（クロスロード）と CONFIRM YES／NO（マニュアル 6-204〜6-207）
PAGES.DLX={draw(){const x=X.dlx||{};title('DATA LOAD');if(x.conf){putC(lab(1),'CONFIRM TRANSFER OF','w');putC(row(1),x.db,'w');putC(row(2),x.dir==='TO'?'FROM FMS 1':'FROM FMS 2','w');putC(lab(3),x.dir==='TO'?'TO FMS 2':'TO FMS 1','w');put(row(6),0,'<NO','w');putR(row(6),'YES>','w');return}
    putC(lab(1),'TRANSFER OF','w');putC(row(1),x.db||'','w');put(row(2),0,'<TO FMS 2','w');put(row(3),0,'<FR FMS 2','w');put(row(6),0,'<CLEAR','w');putR(row(6),'MAINTENANCE>','w')},
  lsk(s,i){const x=X.dlx=X.dlx||{};if(x.conf){if(i!==6)return;if(s==='R'){if(F.opm==='SINGLE'||!F.opm)msg('FMS 2 NOT AVAILABLE');else msg('XFR COMPLETE')}x.conf=false;return go('DLOAD')}
    if(s==='R'&&i===6)return go('MAINT',0);if(s==='L'&&i===6)return go('DLOAD');if(s==='L'&&(i===2||i===3)){x.dir=i===2?'TO':'FROM';x.conf=true;draw()}}};

// 代替飛行場までの経路（ALTERNATE FPL の VIA.TO）
function altRte(pl){const a=F.altR;return a&&a.k===pl.route.dst+'|'+pl.route.alt?a.rte:''}
// FPL AUTO PAGE（FLIGHT CONFIG）：5 行目に waypoint を入れると、少しして次のページへ
{const o=PAGES.FPL.lsk;PAGES.FPL.lsk=function(s,i){const r0=JSON.stringify(activePlan().route);const sp=F.sp.trim();const pg=F.pg;const r=o.call(this,s,i);
  if(CFG().auto&&s==='L'&&i===5&&sp&&!sp.startsWith('*')&&!/^[A-Z]{1,2}\d{1,3}(\.|$)/.test(sp)&&!F.mot&&JSON.stringify(activePlan().route)!==r0)setTimeout(()=>{if(F.page==='FPL'&&F.pg===pg){F.pg++;draw()}},600);return r}}

/* ---------- 位置・シミュレーション ---------- */
function remain(L,p){const o={to:null,next:null,tot:null,xtk:null};const l=L[F.act];if(!l||!l.pos)return o;
  const from=F.dto&&F.dto.i===F.act?F.dto.from:(L[F.act-1]&&L[F.act-1].pos);
  o.to=p?gc(p,l.pos):l.d;let tot=o.to||0;for(let i=F.act+1;i<L.length;i++){if(L[i].seg==='MISS'&&!F.missAct)break;if(i===F.act+1)o.next=(o.to||0)+(L[i].d||0);tot+=L[i].d||0}o.tot=tot;
  if(p&&l.arc&&!(F.dto&&F.dto.i===F.act)){const e=gc(l.arc.c,p)-l.arc.r;o.xtk=l.arc.dir==='R'?-e:e}else if(p&&from&&!F.hs&&!F.os){const d13=gc(from,p),b13=crs(from,p),b12=crs(from,l.pos);o.xtk=d13*Math.sin((b13-b12)*Math.PI/180)}else if(F.hs||F.os)o.xtk=0;return o}
let burned=0;
// エミュレーター操作：前の地点へ戻る（今の区間の出発の地点。そこにいればさらに一つ前の区間へ）／次の地点へ進む（次の地点に置いて、その次へ向かう）
function wpJump(n){const L=legs();if(!L.length||!L[0].pos){msg('NO FLIGHT PLAN');return}if(!F.posOk&&!F.pos){F.posOk=true}
  const ok=i=>i>=1&&i<L.length&&L[i].pos&&(L[i].seg!=='MISS'||F.missAct);let act=Math.max(1,Math.min(F.act||1,L.length-1));
  if(n<0){let from=act-1;while(from>0&&!L[from].pos)from--;if(F.pos&&L[from]&&L[from].pos&&gc(F.pos,L[from].pos)<0.2&&act>1){act--;from=act-1;while(from>0&&!L[from].pos)from--}if(!L[from]||!L[from].pos){msg('NO PREVIOUS WPT');return}F.pos=L[from].pos.slice();F.act=act}
  else{let to=act;if(!ok(to)){msg('END OF FLT PLAN');return}let nx=to+1;while(nx<L.length&&!ok(nx))nx++;if(nx>=L.length){msg('END OF FLT PLAN');return}F.pos=L[to].pos.slice();F.act=nx;F.seqT=F.seqT||{};F.seqT[L[to].id]=Date.now()}
  F.dto=null;F.vec=null;F.hs=null;F.os=null;F.susp=false;F.motSus=null;F.turnR=0;const t=L[F.act];F.hdgT=t&&t.pos?crs(F.pos,t.pos):F.hdgT;F.lastPos=F.pos.slice();
  if(F.ap){const P=vPath(L);if(P){F.ap.alt=P.altAt(P.flown);F.ap.vs=0;if(F.ap.ver==='ALT')F.ap.altHold=F.ap.alt}}
  saveF();draw();try{mapDraw()}catch(e){}}
function simStart(){if(F.src!=='SIM')return;if(!F.pos){const L=legs();if(L[0]&&L[0].pos)F.pos=L[0].pos.slice()}F.sim.run=true;clearInterval(F.sim.timer);F.sim.timer=setInterval(simTick,500)}
function simStop(){F.sim.run=false;clearInterval(F.sim.timer);F.sim.timer=null}
function simReset(){simStop();F.ap=null;if(F.dc){F.dc.nav="FMS2";F.dc.prv=""}const L=legs();F.pos=L[0]&&L[0].pos?L[0].pos.slice():null;F.act=Math.min(1,Math.max(0,L.length-1));F.dto=null;F.vec=null;F.seqT={};F.hs=null;F.os=null;F.hdgT=null;F.holdExit=false;F.missAct=false;F.altAct=false;F.ofs='';F.ofsW=false;F.fs=null;F.mot=null;F.motSus=null;F.spdLatch=null;F.spdGA=false;F.polar=false;F.cal=null;burned=0;draw()}
function simTick(){const L=legs();if(!F.pos||!L[F.act]||!L[F.act].pos){simStop();draw();return}const _h0=F.hdgT;
  try{rnpChk(L)}catch(e){}
  let tsec=0.5*F.sim.x;const gs=F.mot?motGs(L):gsNow();F.fs=F.fs||{air:0,gnd:0};if(!F.fs.to||F.fs.land){F.fs={to:Date.now(),land:null,air:0,gnd:0}}F.fs.gnd+=gs*tsec/3600;F.fs.air+=(+PV.get('tas')||gs)*tsec/3600;burned+=(+PV.get('ff')||0)/3600*0.5*F.sim.x;
  while(tsec>0){const dt=Math.min(1,tsec);tsec-=dt;const step=gs*dt/3600;
    if(F.ap){apStep(L,dt);if(F.ap.lat!=='NAV'&&F.ap.lat!=='LOC'){apTurn(dt);F.pos=dest(F.pos,F.hdgT||0,step);continue}}
    if(F.hs){const g=holdOf(L,F.hs.i);if(!g){F.hs=null;continue}const s1=F.hs.s+step;
      if(s1>=g.per&&F.holdExit){F.pos=L[F.hs.i].pos.slice();F.hdgT=crs(g.P(g.per-0.05),g.P(0));delete F.holds[L[F.hs.i].id];saveF();F.hs=null;F.holdExit=false;if(!advance(L))break;continue}
      F.hs.s=s1%g.per;F.pos=g.P(F.hs.s);F.hdgT=crs(F.pos,g.P(F.hs.s+0.05));continue}
    if(F.os){const l=L[F.os.i];const ob=l&&F.pat[l.id]&&F.pat[l.id].orbit;if(!ob){F.os=null;continue}const sg=ob.dir==='CW'?1:-1;
      F.os.ang=(F.os.ang+sg*step/ob.r*180/Math.PI+360)%360;F.pos=dest(l.pos,F.os.ang,ob.r);F.hdgT=(F.os.ang+sg*90+360)%360;continue}
    if(F.susp||F.motSus){F.pos=dest(F.pos,F.hdgT||0,step);continue}
    if(F.mot){const l=L[F.act];if(l&&l.motK==='HOV'){const d=gc(F.pos,l.pos);if(d<0.012){F.mot.hover=true;break}const h=crs(F.pos,l.pos);F.hdgT=h;F.pos=dest(F.pos,h,Math.min(d,step));continue}if(l&&(l.motK==='MOT'||l.motK==='SUS'))break}
    const to=L[F.act];if(!to||!to.pos)break;
    const ob=!to.tmp&&F.pat[to.id]&&F.pat[to.id].orbit;if(ob&&gc(F.pos,to.pos)<=ob.r+0.02){F.os={i:F.act,ang:crs(to.pos,F.pos)};continue}
    if(F.hdgT==null){const o0=L[0];const rw=o0&&o0.ap&&/^RW/.test(o0.id)?rwyOf(o0.ap,o0.id.slice(2)):null;F.hdgT=rw&&F.act===1?rw.b:crs(F.pos,to.pos)}
    const st={pos:F.pos,hdg:F.hdgT,act:F.act,from:F.dto&&F.dto.i===F.act?F.dto.from:null,td:F.tdI===F.act};
    const LG=F.ofs&&legOfs(L,F.act)?ofsLegs(L):L;if(F.ofs&&!F.ofsW&&ofsEnds(L,F.act)){const rr=remain(LG,F.pos);if(rr.to!=null&&rr.to/gs*60<=2){F.ofsW=true;msg('OFFSET CANCEL NEXT WPT')}}
    {const l=L[F.act];if(l&&l.seg==='APP'&&!F._lpvMsg){const c=minSel(activePlan());if(c&&(c.k==='LPV'||c.k==='LP')){const fi=L.findIndex((q,k)=>k>=F.act&&q.role==='FAF');if(fi>=0&&raimAt(Date.now()+300000,raimS().prnD,'D'+activePlan().route.dst)==='NO'){F._lpvMsg=true;msg('PREDICT LPV UNAVAIL')}}}}
    const r=guide(st,LG,gs,dt);F.pos=st.pos;F.hdgT=st.hdg;if(st.td)F.tdI=F.act;
    if(r==='seq'){if(F.ofs&&ofsEnds(L,F.act)){F.ofs='';F.ofsW=false}if(F.dto&&F.dto.i===F.act)F.dto=null;const l=L[F.act];if(F.pat[l.id]&&F.pat[l.id].sus&&!l.tmp){F.susp=true;continue}if(F.holds[l.id]&&!F.hs&&!l.tmp){F.hs={i:F.act,s:0};F.pos=l.pos.slice();continue}if(!advance(L))break}}
  if(_h0!=null&&F.hdgT!=null){const dh=((F.hdgT-_h0+540)%360)-180;F.turnR=dh/(0.5*F.sim.x)}else F.turnR=0;
  polarChk();F.lastPos=F.pos&&F.pos.slice();if(Math.random()<0.05)saveF();draw()}
function advance(L){const n=L[F.act+1];F.seqT=F.seqT||{};{const l=L[F.act];if(l&&l.alt&&!F.mot&&/STAR|APP/.test(l.seg)&&!L.slice(F.act+1).some(q=>q.alt&&/STAR|APP/.test(q.seg)&&q.role!=='MAPt'&&!/^RW/.test(q.id))){const si=spdInfo();const cas=casFromTas(gsNow(),+String(l.alt).replace(/\D/g,'')||0);if(si.v!=null&&si.v>cas+5)F.spdLatch=Math.round(cas)}}if(L[F.act])F.seqT[L[F.act].id]=Date.now();if(n&&(n.seg!=='MISS'||F.missAct)){F.act++;F.vec=null;return true}simStop();if(F.fs)F.fs.land=Date.now();if(CFG().out.mcdu)setTimeout(()=>{if(F.open&&F.fs&&F.fs.land)go('FLTSUM')},15000);if(F.raim){F.raim.prnD=['','','',''];F.raim.prnP=['','','','']}F._lpvMsg=false;msg(L[F.act]&&L[F.act].role==='MAPt'?'MAP REACHED':'END OF FLT PLAN');return false}
function srcApply(){if(F.src==='GPS'){simStop();if(!F.gpsW&&navigator.geolocation){F.gpsW=navigator.geolocation.watchPosition(g=>{F.gpsPos=[g.coords.latitude,g.coords.longitude];F.pos=F.gpsPos.slice();F.gpsGs=g.coords.speed!=null?g.coords.speed*1.94384:null;gpsSeq();draw()},()=>msg('NO GPS'),{enableHighAccuracy:true,maximumAge:2000})}}
  else if(F.gpsW!=null){navigator.geolocation.clearWatch(F.gpsW);F.gpsW=null}}
function gpsSeq(){const L=legs();const l=L[F.act];if(!l||!l.pos||!F.pos)return;const n=L[F.act+1];if(gc(F.pos,l.pos)<0.5||(n&&n.pos&&gc(F.pos,n.pos)<gc(l.pos,n.pos)&&gc(F.pos,l.pos)<3)){if(F.dto&&F.dto.i===F.act)F.dto=null;if(n&&(n.seg!=='MISS'||F.missAct))F.act++}}

/* ---------- キー入力 ---------- */
const PROCP=['DSURF','SIDS','DTRANS','DPROC','REVIEW','ARR','ASURF','APPR','ATRANS','STAR','STRANS'];
function go(p,pg){if(p!=='FPL')F.dirMode=false;if(!PROCP.includes(p)&&F.mod&&PROCP.includes(F.page))F.mod=null;F.page=p;F.pg=pg||0;draw()}
function key(k){logKey(k);
  // CLR：今のメッセージを消して、積み上がっている次のメッセージを出す（Primus EPIC 13-4）
  if(F.flash&&(k==='CLR'||k==='CLRL')){F.flash=k==='CLRL'?null:((F.mq||[]).shift()||null);if(k==='CLRL')F.mq=[];return draw()}if(F.flash&&k==='DEL'){return}F.flash=null;
  if(k.startsWith('LSK')){const s=k[3],i=+k[4];if(!pageOk())return draw();const P=PAGES[F.page];const d0=F._dn||0,sp0=F.sp;if(P&&P.lsk)P.lsk(s,i);
    // 何も起きなかった入力は黙って捨てない（実機と同じく INVALID ENTRY）
    if((F._dn||0)===d0&&sp0.trim()&&F.sp===sp0&&!F.flash)msg('INVALID ENTRY');return}
  if(k==='DLK'){F.dirMode=false;F.mod=null;return go('DLK')}
  const fk={FPL:'FPL',PROG:'PROG',PERF:'PERFX',NAV:'NAVX',MENU:'MENU',RADIO:'RADIO'};
  if(fk[k]){F.dirMode=false;if(F.mod){F.mod=null}if(CFG().fkp&&F.page===fk[k]){F.pg++;return draw()}return go(fk[k],0)}
  switch(k){
    case 'DIR':F.mod=null;F.dirMode=true;if(F.page!=='FPL')go('FPL',0);else draw();return;
    case 'NEXT':F.pg++;draw();return;
    case 'PREV':F.pg--;draw();return;
    case 'CLR':if(F.sp.startsWith('*'))F.sp='';else F.sp=F.sp.slice(0,-1);return draw();
    case 'CLRL':F.sp='';return draw();
    case 'DEL':if(!F.sp)F.sp='*DELETE*';else if(F.sp.endsWith('-'))F.sp='';return draw();
    case 'SP':if(F.sp.startsWith('*'))return;F.sp=(F.sp+' ').slice(0,W);return draw();
    case '+/-':if(F.sp.startsWith('*'))F.sp='';if(F.sp.endsWith('-'))F.sp=F.sp.slice(0,-1)+'+';else if(F.sp.endsWith('+'))F.sp=F.sp.slice(0,-1)+'-';else F.sp+='-';F.sp=F.sp.slice(0,W);return draw();
    case 'BLANK':return;
    case 'BRT':F.brt=Math.min(1.3,+((F.brt||1)+0.1).toFixed(2));F.brtT=Date.now();setTimeout(()=>{if(F.open)draw()},2600);saveF();return draw();
    case 'DIM':F.brt=Math.max(0.3,+((F.brt||1)-0.1).toFixed(2));F.brtT=Date.now();setTimeout(()=>{if(F.open)draw()},2600);saveF();return draw();
    default:if(F.sp.startsWith('*'))F.sp='';F.sp=(F.sp+k).slice(0,W);draw()}}
function logKey(k){const now=Date.now();if(!F.t0)F.t0=now;F.log.push({t:now,k,p:F.page+(F.pg?' '+(F.pg+1):''),sp:F.sp});if(F.log.length>2000)F.log.shift();logDraw()}
const KN={LSKL1:'LSK 1L',LSKL2:'LSK 2L',LSKL3:'LSK 3L',LSKL4:'LSK 4L',LSKL5:'LSK 5L',LSKL6:'LSK 6L',LSKR1:'LSK 1R',LSKR2:'LSK 2R',LSKR3:'LSK 3R',LSKR4:'LSK 4R',LSKR5:'LSK 5R',LSKR6:'LSK 6R',CLRL:'CLR(長押し)'};
function logDraw(){const el=document.getElementById('fmsLog');if(!el||el.hidden)return;const t0=F.t0||Date.now();
  el.querySelector('.fz-lg').innerHTML=F.log.slice(-400).map(x=>{const s=Math.round((x.t-t0)/1000);return `<div><span>${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}</span><b>${esc(KN[x.k]||x.k)}</b><i>${esc(x.p)}${x.sp?' ／ '+esc(x.sp):''}</i></div>`}).join('')||'<p>まだ操作がありません。</p>';
  el.querySelector('.fz-lg').scrollTop=1e9;el.querySelector('.fz-cnt').textContent=F.log.length+' 操作'}

/* ---------- 描画 ---------- */
// ページに必要な前提（パターンの fix など）がないときは ACTIVE FLT PLAN に戻す
const NEED={ORBIT:()=>F.pp,RADIAL:()=>F.pp,PCDR:()=>F.pp,HOLD:()=>F.hp,INTC:()=>X.ic,DTRANS:()=>{const A=ap(plan().route.dep);return A&&plan().proc.sid},STRANS:()=>{const A=ap(plan().route.dst);return A&&plan().proc.star},WINDT:()=>X.wtid&&legs().some(l=>l.id===X.wtid),PWPT:()=>X.pw};
function pageOk(){const n=NEED[F.page];if(n&&!n()){F.page='FPL';F.pg=0;return false}return true}
function draw(){F._dn=(F._dn||0)+1;if(!F.open)return;blank();pageOk();const P=PAGES[F.page]||PAGES.FPL;try{P.draw()}catch(e){console.error(e);put(2,0,'PAGE ERROR','a')}try{plxApply()}catch(e){}
  const sp=F.flash||F.sp;put(13,0,pad(sp,W),'w');
  // BRT／DIM を押したときの明るさのバー（マニュアル 3-7：スクラッチパッドに表示）
  if(F.brtT&&Date.now()-F.brtT<2500){const n=Math.round(((F.brt||1)-0.3)/0.1);put(13,0,pad('',W),'w');putC(13,'●'.repeat(n)+'○'.repeat(10-n),'g')}// スクラッチパッドのメッセージは白（実機）
  const html=SCR.map((r,ri)=>{let h='',cur=null,cz=null,buf='';const sm=r.s;
    const flush=()=>{if(!buf)return;const zc=(cz===1&&!sm)?'zs':(cz===2&&sm)?'zl':'';h+=`<span class="k${cur}">${zc?[...buf].map(ch=>ch===' '?' ':`<i class="${zc}">${esc(ch)}</i>`).join(''):esc(buf)}</span>`;buf=''};
    const tri=ri>=1&&ri<=12?{[0]:r.c[0]==='<'&&/[A-Z0-9]/.test(r.c[1]||'')?'l':'',[W-1]:r.c[W-1]==='>'&&/[A-Z0-9]/.test(r.c[W-2]||'')?'r':''}:{};
    for(let i=0;i<W;i++){if(tri[i]){flush();h+=`<span class="k${r.k[i]}"><i class="tri ${tri[i]}">${esc(r.c[i])}</i></span>`;cur=null;cz=null;continue}const z=r.z?r.z[i]:0;if(r.k[i]!==cur||z!==cz){flush();cur=r.k[i];cz=z}buf+=r.c[i]}flush();return `<div class="ln${sm?' sm':''}${ri===13?' spd':''}">${h}</div>`}).join('');
  $('fmsScr').innerHTML=html;lskAlign();
  const lb=$('fmsLink');if(lb){lb.textContent=F.link?'計画：アプリと連動':'計画：練習用';lb.classList.toggle('on',!F.link)}
  simUI();mapDraw();}
// 画面の幅いっぱいに 24 文字が入るよう、文字の大きさを合わせる
function fitScr(){const sc=$('fmsScr');if(!sc)return;sc.style.fontSize='';const cs=getComputedStyle(sc);const avail=sc.clientWidth-parseFloat(cs.paddingLeft)-parseFloat(cs.paddingRight);
  const m=document.createElement('span');m.textContent='M'.repeat(W);m.style.cssText='position:absolute;visibility:hidden;white-space:pre;letter-spacing:.02em';sc.appendChild(m);const mw=m.getBoundingClientRect().width;m.remove();
  if(mw>0&&avail>0){const fs=Math.max(11,Math.min(44,parseFloat(cs.fontSize)*avail/mw*0.985));sc.style.fontSize=fs.toFixed(2)+'px';
    // 小さい文字の行も 24 文字の升目（大きい文字と同じ幅）に並べる（実機の画面）
    const a=document.createElement('span');a.textContent='M'.repeat(W);a.style.cssText='position:absolute;visibility:hidden;white-space:pre;letter-spacing:.02em';sc.appendChild(a);const bw=a.getBoundingClientRect().width;a.style.fontSize='.78em';a.style.letterSpacing='0';const sw=a.getBoundingClientRect().width;a.remove();if(bw>0&&sw>0)sc.style.setProperty('--smls',((bw-sw)/W).toFixed(3)+'px')}}
function simUI(){const r=$('fmsRun');if(!r)return;r.textContent=F.sim.run?'■ 停止':'▶ 開始';r.classList.toggle('on',F.sim.run);r.disabled=F.src!=='SIM';
  document.querySelectorAll('#fmsSrc button').forEach(b=>b.classList.toggle('on',b.dataset.s===F.src));document.querySelectorAll('#fmsRate button').forEach(b=>{b.classList.toggle('on',+b.dataset.x===F.sim.x);b.disabled=F.src!=='SIM'});
  const g=$('fmsGs');if(document.activeElement!==g){g.value=F.sim.gs||'';g.placeholder=String(Math.round(+PV.get('tas')||120))}
  const L=legs();const t=L[F.act];const rem=remain(L,F.pos);$('fmsSt').textContent=(F.src==='SIM'?(F.sim.run?'飛行中 ×'+F.sim.x:'停止中'):'端末の GPS')+'　TO '+(t?t.id:'----')+(rem.to!=null?' '+nm(rem.to)+'NM':'')+'　GS '+Math.round(gsNow())+'kt';
  {const q=$('fmsQRun');if(q){q.textContent=F.sim.run?'■':'▶';q.classList.toggle('on',F.sim.run);q.disabled=F.src!=='SIM';const x=$('fmsQRate');x.textContent='×'+F.sim.x;x.disabled=F.src!=='SIM'}}}
function lskAlign(){const sc=$('fmsScr');if(!sc)return;const ln=sc.children;document.querySelectorAll('#fms .fz-lsks').forEach(col=>{const cb=col.getBoundingClientRect();
  col.querySelectorAll('.lsk').forEach((b,i)=>{const el=ln[(i+1)*2];if(!el)return;const r=el.getBoundingClientRect();const h=Math.max(30,Math.min(46,r.height*1.9));b.style.top=(r.top+r.height/2-cb.top-h/2)+'px';b.style.height=h+'px'})})}
/* ---------- MFD 風の地図 ---------- */
const MPV={};const RSTEP=[2.5,5,10,20,40,80,160];
function rngTxt(v){return v>=10?String(Math.round(v)):v>=1?String(Math.round(v*10)/10):v.toFixed(2)}
// 計画表示（北が上）の拡大・縮小と移動。ARC 表示は距離の段を切り替える
function planZoom(f){if(!MPV.c)return;F.pv={c:(F.pv&&F.pv.c)||MPV.c,r:Math.max(1,Math.min(640,(F.pv?F.pv.r:MPV.r)/f))};mapDraw()}
function planPan(dx,dy){if(!MPV.c||!MPV.sc)return;const c=(F.pv&&F.pv.c)||MPV.c;F.pv={c:[c[0]+dy/(60*MPV.sc),c[1]-dx/(60*MPV.sc*MPV.k)],r:F.pv?F.pv.r:MPV.r};mapDraw()}
function arcStep(d){let i=RSTEP.indexOf(F.rng);if(i<0)i=RSTEP.findIndex(r=>r>=F.rng);if(i<0)i=3;i=Math.max(0,Math.min(RSTEP.length-1,i+d));F.rng=RSTEP[i];saveF();mapDraw()}
function mapGest(sv){if(sv._g)return;sv._g=1;sv.style.touchAction='none';const pts=new Map();let last=null,pinch=null,acc=1;
  const isPlan=()=>F.view==='plan'||!F.pos;
  sv.addEventListener('pointerdown',e=>{try{sv.setPointerCapture(e.pointerId)}catch(x){}pts.set(e.pointerId,[e.clientX,e.clientY]);if(pts.size===1)last=[e.clientX,e.clientY];if(pts.size===2){const [a,b]=[...pts.values()];pinch=Math.hypot(a[0]-b[0],a[1]-b[1]);acc=1}});
  sv.addEventListener('pointermove',e=>{if(!pts.has(e.pointerId))return;pts.set(e.pointerId,[e.clientX,e.clientY]);
    if(pts.size>=2&&pinch){const [a,b]=[...pts.values()];const d=Math.hypot(a[0]-b[0],a[1]-b[1]);const f=d/pinch;
      if(isPlan()){if(Math.abs(f-1)>0.02){planZoom(f);pinch=d}}else{acc=f;if(acc>1.5){arcStep(-1);pinch=d}else if(acc<0.67){arcStep(1);pinch=d}}return}
    if(pts.size===1&&last&&isPlan()){const dx=e.clientX-last[0],dy=e.clientY-last[1];if(Math.abs(dx)+Math.abs(dy)>1){planPan(dx,dy);last=[e.clientX,e.clientY]}}});
  const up=e=>{pts.delete(e.pointerId);if(pts.size<2)pinch=null;if(pts.size===1)last=[...pts.values()][0];if(!pts.size)last=null};
  sv.addEventListener('pointerup',up);sv.addEventListener('pointercancel',up);
  sv.addEventListener('wheel',e=>{e.preventDefault();if(isPlan())planZoom(e.deltaY<0?1.25:0.8);else arcStep(e.deltaY<0?-1:1)},{passive:false});
  sv.addEventListener('dblclick',()=>{if(isPlan()){F.pv=null;mapDraw()}})}

/* --- 地図の無線施設・飛行場の記号（Primus EPIC パイロットガイド 6-97・6-98） ---
   無線施設：自機に近い 10 局（緑、識別符号は右）。飛行場・ヘリポート：近い 10 か所（シアン）。飛行計画の waypoint になっているものは重ねて描かない */
let NVS=null;
const MO=()=>{F.mapOpt=F.mapOpt||{};const o=F.mapOpt;['nav','apt','ids'].forEach(k=>{if(o[k]==null)o[k]=true});return o};
function navSet(){if(NVS)return NVS;const G={};(typeof AIPX!=='undefined'&&AIPX.nav||[]).forEach(x=>{const id=x[0];if(!id||x[2]==null)return;const q=[+x[2],+x[3]];let g=(G[id]=G[id]||[]).find(o=>gc(o.p,q)<1.5);if(!g){g={id,p:q,t:{}};G[id].push(g)}g.t[x[1]]=1});
  const out=[];Object.values(G).forEach(a=>a.forEach(g=>{const t=g.t;const vor=t.VOR||t['VOR/DME']||t.VORTAC,dme=t.DME||t.TACAN||t['VOR/DME']||t.VORTAC;out.push({id:g.id,p:g.p,k:vor&&dme?'VD':vor?'V':dme?'D':(t.NDB?'N':'VD')})}));
  navaids().forEach(([k,v])=>{if(!out.some(o=>o.id===k&&gc(o.p,[v[0],v[1]])<1.5))out.push({id:k,p:[v[0],v[1]],k:'VD',est:1})});NVS=out;return out}
function symNav(k,x,y,r){const f=n=>n.toFixed(1);const dot=`<circle cx="${f(x)}" cy="${f(y)}" r="${f(Math.max(1.2,r*0.13))}" class="sy-dot"/>`;
  const hex=(rr)=>{let d='';for(let i=0;i<6;i++){const a=(i*60+30)*Math.PI/180;d+=(i?'L':'M')+f(x+rr*Math.cos(a))+','+f(y+rr*Math.sin(a))}return d+'Z'};
  const dme=(rr)=>{let d='';for(let i=0;i<3;i++){const a=(i*120+90)*Math.PI/180,b=a+Math.PI/3,c2=a-Math.PI/3;d+=`M${f(x+rr*0.55*Math.cos(c2))},${f(y+rr*0.55*Math.sin(c2))}Q${f(x+rr*1.15*Math.cos(a))},${f(y+rr*1.15*Math.sin(a))} ${f(x+rr*0.55*Math.cos(b))},${f(y+rr*0.55*Math.sin(b))}`}
    for(let i=0;i<3;i++){const a=(i*120+150)*Math.PI/180;d+=`M${f(x+rr*0.55*Math.cos(a-Math.PI/3))},${f(y+rr*0.55*Math.sin(a-Math.PI/3))}Q${f(x+rr*0.42*Math.cos(a))},${f(y+rr*0.42*Math.sin(a))} ${f(x+rr*0.55*Math.cos(a+Math.PI/3))},${f(y+rr*0.55*Math.sin(a+Math.PI/3))}`}return d};
  if(k==='V')return `<path d="${hex(r*0.62)}" class="sy-nv"/>`+dot;
  if(k==='D')return `<path d="${dme(r)}" class="sy-nv"/>`+dot;
  if(k==='N'){let t='';[0,90,180,270].forEach(a=>{const q=a*Math.PI/180;t+=`M${f(x+r*0.55*Math.cos(q))},${f(y+r*0.55*Math.sin(q))}L${f(x+r*0.95*Math.cos(q))},${f(y+r*0.95*Math.sin(q))}`});return `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r*0.7)}" class="sy-nv"/><path d="${t}" class="sy-nv"/>`+dot}
  return `<path d="${dme(r)}" class="sy-nv"/><path d="${hex(r*0.48)}" class="sy-nv"/>`+dot}
function symApt(heli,x,y,r){const f=n=>n.toFixed(1);if(heli)return `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r*0.75)}" class="sy-hp"/><text x="${f(x)}" y="${f(y)}" class="sy-ht" font-size="${f(r*1.05)}" text-anchor="middle" dominant-baseline="central">H</text>`;
  let t='';[0,90,180,270].forEach(a=>{const q=a*Math.PI/180;t+=`M${f(x+r*0.55*Math.cos(q))},${f(y+r*0.55*Math.sin(q))}L${f(x+r*0.95*Math.cos(q))},${f(y+r*0.95*Math.sin(q))}`});
  return `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r*0.55)}" class="sy-ap"/><path d="${t}" class="sy-ap"/>`}
function mapSyms(A,P,ctr,r,fsz,vis){if(!ctr)return '';const wp=new Set();A.forEach(l=>{if(l.pos){wp.add(l.id);if(l.ap)wp.add(l.ap)}});let s='';const used=[];
  A.forEach(l=>{if(l.pos&&!l.hidden){const q=P(l.pos);used.push([q[0]+8,q[1]+fsz*0.35,(l.id.length+1)*fsz*0.62]);if(l.alt)used.push([q[0]+8,q[1]+fsz*1.4,6*fsz*0.62])}});
  // 識別符号の置き場所：右→右下→左→左下の順に、ほかの文字と重ならない所
  const lab=(q,id)=>{const wd=id.length*fsz*0.62;const C=[[q[0]+r+3,q[1]+fsz*0.35,'start'],[q[0]+r+3,q[1]+fsz*1.35,'start'],[q[0]-r-3,q[1]+fsz*0.35,'end'],[q[0]-r-3,q[1]+fsz*1.35,'end']];
    const hit=(x0,x1,y)=>used.some(u=>Math.abs(u[1]-y)<fsz*0.9&&!(x1<u[0]||x0>u[0]+u[2]));let pick=C[0];for(const c of C){const x0=c[2]==='end'?c[0]-wd:c[0];if(!hit(x0,x0+wd,c[1])){pick=c;break}}
    const x0=pick[2]==='end'?pick[0]-wd:pick[0];used.push([x0,pick[1],wd]);return `x="${pick[0].toFixed(1)}" y="${pick[1].toFixed(1)}" text-anchor="${pick[2]}"`};
  const mo=MO();(mo.apt?Object.keys(DB):[]).filter(k=>DB[k].p&&!wp.has(k)).map(k=>({k,d:gc(ctr,DB[k].p)})).sort((a,b)=>a.d-b.d).slice(0,10).forEach(o=>{const q=P(DB[o.k].p);if(!vis(q))return;const heli=/HELI|ヘリポート/i.test(DB[o.k].n||'');s+=symApt(heli,q[0],q[1],r)+(mo.ids?`<text ${lab(q,o.k)} class="sy-apl" font-size="${fsz}">${esc(o.k)}</text>`:'')});
  (mo.nav?navSet():[]).filter(o=>!wp.has(o.id)).map(o=>({o,d:gc(ctr,o.p)})).sort((a,b)=>a.d-b.d).slice(0,10).forEach(({o})=>{const q=P(o.p);if(!vis(q))return;s+=symNav(o.k,q[0],q[1],r)+(mo.ids?`<text ${lab(q,o.id)} class="sy-nvl" font-size="${fsz}">${esc(o.id)}</text>`:'')});
  return s}
function mapDraw(){const sv=$('fmsMap');if(!sv)return;const box=sv.getBoundingClientRect();const w=box.width||400,h=box.height||400;sv.setAttribute('viewBox',`0 0 ${w} ${h}`);
  if(F.hideMap){sv.innerHTML=`<text x="${w/2}" y="${h/2}" text-anchor="middle" class="mt">地図を隠しています（審査・訓練）</text>`;return}
  sv.classList.toggle('arc',F.view!=='plan'&&!!F.pos);
  if(F.view!=='plan'&&F.pos)return arcDraw(sv,w,h);
  const A=legs();const Lm=F.mod?legsOf(F.mod):null;
  let c=F.pos||(A.find(l=>l.pos)||{}).pos||(ap(activePlan().route.dep)||{}).p;
  if(F.view==='plan'&&F.pv&&F.pv.c){c=F.pv.c;F.rng=F.pv.r}
  else if(F.view==='plan'){const pts=(Lm||A).filter(l=>l.pos&&l.seg!=='MISS').map(l=>l.pos);if(pts.length>1){const la=pts.map(q=>q[0]),lo=pts.map(q=>q[1]);c=[(Math.min(...la)+Math.max(...la))/2,(Math.min(...lo)+Math.max(...lo))/2];
    const ext=Math.max(...pts.map(q=>gc(c,q)));F.rng=[5,10,20,40,80,160,320].find(r=>r*0.95>=ext)||320}}if(!c){sv.innerHTML=`<text x="${w/2}" y="${h/2}" text-anchor="middle" class="mt">FLT PLAN なし</text>`;return}
  const cx=w/2,cy=F.pos&&F.view!=='plan'?h*0.62:h/2;const sc=(Math.min(w,h)*0.42)/F.rng;const k=Math.cos(c[0]*Math.PI/180);MPV.c=c;MPV.sc=sc;MPV.k=k;MPV.r=F.rng;
  const P=p=>[cx+(p[1]-c[1])*60*k*sc,cy-(p[0]-c[0])*60*sc];const pt=q=>q[0].toFixed(1)+','+q[1].toFixed(1);
  let s='';
  [1,0.5].forEach(f=>{s+=`<circle cx="${cx}" cy="${cy}" r="${F.rng*f*sc}" class="rr"/>`;s+=`<text x="${cx+F.rng*f*sc*0.71+3}" y="${cy-F.rng*f*sc*0.71-3}" class="rl">${rngTxt(F.rng*f)}</text>`});
  {const sp0=staticPath(A);if(sp0){const k=missIdx(A,sp0);s+=`<path d="${pathD(sp0.pts,P,0,k)}" class="fp"/>`;if(k<sp0.pts.length-1)s+=`<path d="${pathD(sp0.pts,P,k,sp0.pts.length-1)}" class="ms"/>`}}
  s+=patShapes(A,P,'hl','hl on');s+=vMarks(A,P,'vt',12);
  // 代替飛行場
  const pl=activePlan();if(CFG().org)[pl.route.dep,pl.route.dst].forEach(id=>{const A=ap(id);if(A&&A.p){const q=P(A.p);s+=`<circle cx="${q[0].toFixed(1)}" cy="${q[1].toFixed(1)}" r="7" fill="none" stroke="#6cf" stroke-width="1.5"/><text x="${(q[0]+9).toFixed(1)}" y="${(q[1]-7).toFixed(1)}" class="fl">${id}</text>`}});const ba=ap(pl.route.dst),aa=ap(pl.route.alt);if(ba&&aa){const a=P(ba.p),b=P(aa.p);s+=`<path d="M${pt(a)}L${pt(b)}" class="ms"/><text x="${b[0]+8}" y="${b[1]+4}" class="fl mi">${esc(pl.route.alt)}</text>`}
  if(Lm){let e='';Lm.forEach(l=>{if(!l.pos||l.seg==='MISS')return;e+=(e?'L':'M')+pt(P(l.pos))});if(e)s+=`<path d="${e}" class="md"/>`}
  // 待機経路
  const act=F.act;
  if(!F.hs&&!F.os&&A[act]&&A[act].pos&&(F.pos||A[act-1])){const pp=predPath(A);if(pp){const e=pp.seq[act]!=null?pp.seq[act]:pp.pts.length-1;s+=`<path d="${pathD(pp.pts,P,0,e)}" class="ac"/>`}}
  s+=mapSyms(Lm||A,P,F.pos||c,9,11,q=>q[0]>-20&&q[0]<w+20&&q[1]>-20&&q[1]<h+20);
  (Lm||A).forEach((l,i)=>{if(!l.pos||l.hidden||(l.tmp==='srch'&&l.id!=='SP001'))return;const q=P(l.pos);if(q[0]<-40||q[0]>w+40||q[1]<-40||q[1]>h+40)return;const on=!Lm&&i===act;const mi=l.seg==='MISS'&&!F.missAct;
    if(/^RW/.test(l.id)||l.ap)s+=`<circle cx="${q[0]}" cy="${q[1]}" r="5" class="apt${on?' on':''}"/>`;
    else s+=`<path d="M${q[0]},${q[1]-6}L${q[0]+5.5},${q[1]+4}L${q[0]-5.5},${q[1]+4}Z" class="fx${on?' on':''}${mi?' mi':''}"/>`;
    const alt=(F.vc[l.id]&&F.vc[l.id].alt)||l.alt;
    if(MO().ids)s+=`<text x="${q[0]+8}" y="${q[1]+4}" class="fl${on?' on':''}${mi?' mi':''}">${esc(l.id)}${alt?`<tspan class="fa" x="${q[0]+8}" dy="12">${esc(alt)}</tspan>`:''}</text>`});
  if(F.pos){const q=P(F.pos);let tr=0;const l=A[F.act];if(F.hdgT!=null&&flying())tr=F.hdgT;else if(l&&l.pos)tr=crs(F.pos,l.pos);s+=`<g transform="translate(${q[0]},${q[1]}) rotate(${tr})"><path d="M0,-11L7,8L0,4L-7,8Z" class="own"/></g>`}
  if(F.ofs){const O=ofsLegs(A).filter((l,i)=>i>=F.act-1&&l.pos&&(legOfs(A,i)||legOfs(A,i+1)));if(O.length>1)s+=`<path d="M${O.map(l=>pt(P(l.pos))).join('L')}" fill="none" stroke="#ff4fd8" stroke-width="2" stroke-dasharray="8 6"/>`}
  s+=`<text x="10" y="18" class="mt">${F.mod?'選択中（ACTIVATE 前）は水色の破線':'ACTIVE'}・北が上・${rngTxt(F.rng)}NM${F.view==='plan'?(F.pv?'・手動（全体で戻す）':'・計画全体'):''}${F.link?'':'・練習用の計画'}</text>`;
  if(F.src==='SIM'&&F.sim.run){const t=A[F.act];const rr=remain(A,F.pos);s+=`<text x="10" y="38" class="mt" style="fill:#3fe36b">飛行中 ×${F.sim.x}（×1 は実際の速さ：${Math.round(gsNow())}kt）${t?' → '+esc(t.id)+(rr.to!=null?' '+rr.to.toFixed(1)+'NM':''):''}</text>`}
  sv.innerHTML=s}

/* ---------- MFD の ARC 表示（実機の地図画面に似せた機首方位が上の表示） ---------- */
function arcDraw(sv,w,h){const A=legs();const pl=activePlan();const v=mv(pl);const own=F.pos;
  // 機首（ここでは対地の進路）
  let trT=0;const to=A[F.act];if(F.hdgT!=null&&flying())trT=F.hdgT;else if(F.hs){const g=holdOf(A,F.hs.i);if(g){trT=crs(g.P(F.hs.s),g.P(F.hs.s+0.05))}}else if(to&&to.pos&&gc(own,to.pos)>0.05)trT=crs(own,to.pos);else if(to&&to.crs!=null)trT=to.crs+v;
  if(F._trT!=null&&gc(own,to&&to.pos||own)<0.05)trT=F._trT;F._trT=trT;
  const hdg=Math.round(magOf(trT,v))%360||360;
  const top=Math.max(54,h*0.1);const R=Math.min(w*0.46,(h-top-30)*0.78,h*0.72);const cx=w/2,cy=top+16+R;const sc=R/F.rng;const k=Math.cos(own[0]*Math.PI/180);
  const rot=trT*Math.PI/180;const cs=Math.cos(rot),sn=Math.sin(rot);
  const P=p=>{const dx=(p[1]-own[1])*60*k,dy=(p[0]-own[0])*60;const x=dx*cs-dy*sn,y=dx*sn+dy*cs;return [cx+x*sc,cy-y*sc]};const pt=q=>q[0].toFixed(1)+','+q[1].toFixed(1);
  const fs=Math.max(12,Math.min(22,R*0.075));let s=`<defs><clipPath id="fzClip"><circle cx="${cx}" cy="${cy}" r="${R}"/></clipPath></defs>`;
  // 方位の目盛り
  const deg2=a=>{const r=a*Math.PI/180;return [Math.sin(r),-Math.cos(r)]};
  let tk='';for(let d=0;d<360;d+=5){const rel=((d-hdg+540)%360)-180;if(Math.abs(rel)>98)continue;const [ux,uy]=deg2(rel);const l=d%10===0?R*0.07:R*0.04;
    tk+=`M${(cx+ux*R).toFixed(1)},${(cy+uy*R).toFixed(1)}L${(cx+ux*(R-l)).toFixed(1)},${(cy+uy*(R-l)).toFixed(1)}`;
    if(d%30===0){const lb={0:'N',90:'E',180:'S',270:'W'}[d]||String(d/10);const rr=R-l-fs*0.9;s+=`<text x="${cx+ux*rr}" y="${cy+uy*rr}" class="ac-n" font-size="${fs*1.15}" text-anchor="middle" dominant-baseline="central" transform="rotate(${rel} ${cx+ux*rr} ${cy+uy*rr})">${lb}</text>`}}
  const a0=deg2(-98),a1=deg2(98);s+=`<path d="M${cx+a0[0]*R},${cy+a0[1]*R}A${R},${R} 0 1 1 ${cx+a1[0]*R},${cy+a1[1]*R}" class="ac-arc"/><path d="${tk}" class="ac-tk"/>`;
  // 半分の距離の輪
  s+=`<circle cx="${cx}" cy="${cy}" r="${R/2}" class="ac-ring"/><text x="${cx+R/2+6}" y="${cy}" class="ac-rl" font-size="${fs*1.1}" dominant-baseline="central">[${(F.rng/2).toFixed(1)}]</text>`;
  // 経路
  let g='';const from=F.dto&&F.dto.i===F.act?F.dto.from:(A[F.act-1]&&A[F.act-1].pos);
  if(F.ofs){const O=ofsLegs(A).filter((l,i)=>i>=F.act-1&&l.pos&&(legOfs(A,i)||legOfs(A,i+1)));if(O.length>1)g+=`<path d="M${O.map(l=>P(l.pos).map(v=>v.toFixed(1)).join(',')).join('L')}" fill="none" stroke="#ff4fd8" stroke-width="2" stroke-dasharray="8 6"/>`}
  {const pp=predPath(A);if(pp){const e=F.hs||F.os?0:(pp.seq[F.act]!=null?pp.seq[F.act]:pp.pts.length-1);const k=missIdx(A,pp);
    if(e>0)g+=`<path d="${pathD(pp.pts,P,0,e)}" class="ac-act"/>`;g+=`<path d="${pathD(pp.pts,P,e,Math.max(e,k))}" class="ac-fp"/>`;if(k<pp.pts.length-1)g+=`<path d="${pathD(pp.pts,P,Math.max(e,k),pp.pts.length-1)}" class="ac-ms"/>`}}
  g+=patShapes(A,P,'ac-fp','ac-act');
  if(F.dto&&F.dto.i===F.act){const q=P(F.dto.from);g+=`<text x="${q[0]+fs*0.7}" y="${q[1]-fs*0.2}" class="ac-am" font-size="${fs*1.2}">${F.vec&&F.vec.i===F.act?'VECTORS':'DIRECT'}</text>`}
  // TOC・TOD
  const rem=remain(A,own);g+=vMarks(A,P,'ac-tx',fs);
  g+=mapSyms(A,P,own,fs*0.75,fs*1.0,q=>Math.hypot(q[0]-cx,q[1]-cy)<=R*1.02);
  // waypoint（4 つ角の星）
  const star=(x,y,r)=>`M${x},${y-r}L${x+r*0.28},${y-r*0.28}L${x+r},${y}L${x+r*0.28},${y+r*0.28}L${x},${y+r}L${x-r*0.28},${y+r*0.28}L${x-r},${y}L${x-r*0.28},${y-r*0.28}Z`;
  A.forEach((l,i)=>{if(!l.pos||l.hidden||(l.tmp==='srch'&&l.id!=='SP001'&&i!==F.act)||(i<F.act&&!(i===F.act-1&&!F.dto)))return;if(l.seg==='MISS'&&!F.missAct&&false)return;const q=P(l.pos);if(Math.hypot(q[0]-cx,q[1]-cy)>R*1.02)return;const on=i===F.act;const c=on?'ac-mg':(i===F.act-1&&flying()?'ac-am':(l.seg==='MISS'&&!F.missAct?'ac-cy':'ac-wt'));
    const r=fs*0.75;if(/^RW/.test(l.id)&&l.ap){const rw=rwyOf(l.ap,l.id.slice(2));const q2=rw&&rw.t?P(dest(rw.t,rw.b,(rw.l||2000)/1852)):null;g+=q2?`<path d="M${pt(q)}L${pt(q2)}" class="ac-rw ${c}"/>`:'';g+=`<circle cx="${q[0]}" cy="${q[1]}" r="${r*0.7}" class="ac-sym ${c}"/>`}
    else g+=`<path d="${star(q[0],q[1],r)}" class="ac-sym ${c}"/>`+(foMark(l)?`<circle cx="${q[0]}" cy="${q[1]}" r="${r*1.25}" class="ac-sym ${c}"/>`:'');
    if(MO().ids)g+=`<text x="${q[0]+r+3}" y="${q[1]-r*0.6}" class="${c}" font-size="${fs*1.15}">${esc(l.id)}</text>`});
  s+=`<g clip-path="url(#fzClip)">${g}</g>`;
  // 自機（ヘリコプター）
  const hs=fs*1.3;s+=`<g transform="translate(${cx},${cy})" class="ac-own"><path d="M${-hs},${-hs}L${hs},${hs}M${hs},${-hs}L${-hs},${hs}M0,${-hs*1.3}L0,${hs*1.3}"/><ellipse cx="0" cy="${-hs*0.2}" rx="${hs*0.28}" ry="${hs*0.5}" class="ac-body"/><path d="M${-hs*0.4},${hs*1.1}L${hs*0.4},${hs*1.1}"/></g>`;
  // 機首方位の窓
  const bw=fs*2.9,bh=fs*1.7,by=cy-R-bh-fs*0.5;s+=`<path d="M${cx-bw/2},${by}L${cx+bw/2},${by}L${cx+bw/2},${by+bh}L${cx+fs*0.4},${by+bh}L${cx},${by+bh+fs*0.5}L${cx-fs*0.4},${by+bh}L${cx-bw/2},${by+bh}Z" class="ac-hbox"/><text x="${cx}" y="${by+bh/2}" class="ac-hd" font-size="${fs*1.55}" text-anchor="middle" dominant-baseline="central">${String(hdg).padStart(3,'0')}</text>`;
  // 左上：航法の元と希望進路（DTK）、右上：TO waypoint の ETE・距離
  const dtk=to&&to.pos&&from?Math.round(magOf(crs(from,to.pos),v))%360:null;const L=fs*1.05;
  s+=`<text x="${fs}" y="${fs*1.9}" class="ac-mg" font-size="${fs*1.6}">FMS2</text>`;if(dtk!=null)s+=`<text x="${fs*1.2}" y="${fs*3.6}" class="ac-mg" font-size="${fs*1.6}">${String(dtk||360).padStart(3,'0')}</text>`;
  if(to&&rem.to!=null){const m=rem.to/gsNow()*60;const ete=m<60?String(Math.round(m)).padStart(2,'0'):Math.floor(m/60)+'+'+String(Math.round(m%60)).padStart(2,'0');const x=w-fs*0.8;
    s+=`<text x="${x}" y="${fs*2}" text-anchor="end" font-size="${fs*1.4}"><tspan class="ac-mg">${ete}</tspan><tspan class="ac-wtx"> ETE</tspan></text>`;
    s+=`<text x="${x}" y="${fs*3.7}" text-anchor="end" font-size="${fs*1.4}"><tspan class="ac-mg">${nm(rem.to)}</tspan><tspan class="ac-wtx"> NM</tspan></text>`;
    s+=`<text x="${x}" y="${fs*5.4}" text-anchor="end" font-size="${fs*1.4}" class="ac-mg">${esc(to.hidden?((A.slice(F.act+1).find(q=>!q.hidden)||{}).id||''):to.id)}</text>`}
  // 右下：FMS の横のずれ（XTK）
  if(rem.xtk!=null){const bx=w-fs*7.6,by2=h-fs*3.6;s+=`<path d="M${bx},${by2}L${bx+fs*1.6},${by2}M${bx+fs*4.4},${by2}L${w-fs*0.6},${by2}L${w-fs*0.6},${h-fs*0.4}M${bx},${by2}L${bx},${h-fs*0.4}" class="ac-box"/><text x="${bx+fs*3}" y="${by2}" class="ac-wtx" font-size="${fs*0.95}" text-anchor="middle" dominant-baseline="central">FMS</text>
    <text x="${w-fs*1.2}" y="${h-fs*1.3}" text-anchor="end" font-size="${fs*1.5}"><tspan class="ac-mg">${Math.abs(rem.xtk).toFixed(2)}</tspan><tspan class="ac-wtx">${rem.xtk>0?'R':'L'}</tspan></text>`}
  s+=`<text x="${fs*0.7}" y="${h-fs*0.6}" class="mt" font-size="${Math.max(11,fs*0.7)}">${F.mod?'選択中は ACTIVATE 後に表示':''}${F.link?'':'練習用の計画'}</text>`;
  if(F.mod){const Lm=legsOf(F.mod);let e='';Lm.forEach(l=>{if(!l.pos||l.seg==='MISS')return;e+=(e?'L':'M')+pt(P(l.pos))});if(e)s=s.replace('</g>',`<path d="${e}" class="md"/></g>`)}
  sv.innerHTML=s}

/* ---------- 画面の組み立て ---------- */
function build(){if(document.getElementById('fms'))return;
  const K=(k,t,c)=>`<button type="button" class="k ${c||''}" data-k="${k}">${['N','S','E','W','PREV','NEXT'].includes(k)?`<span class="bx">${t}</span>`:t}</button>`;/* 実機は N・S・E・W・PREV・NEXT の文字が白い枠で囲まれている */const B=()=>`<button type="button" class="k bl" data-k="BLANK" aria-label="（なし）" tabindex="-1"></button>`;
  const lsk=s=>[1,2,3,4,5,6].map(i=>`<button type="button" class="lsk" data-k="LSK${s}${i}" aria-label="LSK ${i}${s}"></button>`).join('');
  const alpha='ABCDEFGHIJKLMNOPQR'.split('').map(c=>K(c,c,'al')).join('')+'<span></span>'+'STUVW'.split('').map(c=>K(c,c,'al')).join('')+'<span></span>'+['X','Y','Z'].map(c=>K(c,c,'al')).join('')+K('DEL','DEL','al fn2')+K('CLR','CLR','al fn2');
  const num=['1','2','3','4','5','6','7','8','9'].map(c=>K(c,c,'nu')).join('')+K('SP','SP','nu')+K('0','0','nu')+K('.','•','nu');
  const el=document.createElement('div');el.id='fms';el.hidden=true;el.setAttribute('role','dialog');el.setAttribute('aria-label','FMS エミュレーター');
  el.innerHTML=`<div class="fz-bar"><b>FMS エミュレーター</b><small>Honeywell FMS（AW139）パイロットガイドの画面に合わせた練習用</small><span class="sp"></span>
    <button type="button" id="fmsLink"></button><button type="button" id="fmsLogB">操作ログ</button><button type="button" id="fmsHide">地図を隠す</button><button type="button" id="fmsFly">飛行モードで見る</button><button type="button" id="fmsClose">閉じる</button></div>
  <div class="fz-body"><div class="fz-mcdu"><div class="fz-bez"><div class="fz-lsks l">${lsk('L')}</div><div class="fz-scr" id="fmsScr" aria-live="polite"></div><div class="fz-lsks r">${lsk('R')}</div></div>
    <div class="fz-fk">${K('PERF','PERF')}${K('NAV','NAV')}${K('PREV','PREV')}${K('FPL','FPL')}${K('PROG','PROG')}${K('DIR','DIR')}${B()}
      ${K('MENU','MENU')}${K('DLK','DLK')}${K('NEXT','NEXT')}${B()}${B()}${K('RADIO','RADIO')}<div class="fz-rock" role="group" aria-label="画面の明るさ（BRT／DIM）"><button type="button" class="k rk" data-k="BRT">BRT</button><button type="button" class="k rk" data-k="DIM">DIM</button></div></div>
    <div class="fz-kp"><div class="fz-alg">${alpha}</div><div class="fz-nu"><div class="fz-nug">${num}</div><div class="fz-spc">${K('+/-','+/−','nu')}${K('/','/','nu')}</div></div></div><div class="fz-knob" id="fmsKnob" role="slider" tabindex="0" aria-label="同心ノブ（RADIO ページの枠の値を変える。外側：上の桁、内側：下の桁）" aria-valuetext=""><div class="ko"></div><div class="ki"></div></div></div>
    <div class="fz-right"><div class="fz-mfd"><svg id="fmsMap" aria-label="FMS の経路の地図"></svg><div class="fz-rng"><button type="button" data-r="-" aria-label="縮小">−</button><button type="button" data-r="+" aria-label="拡大">＋</button><button type="button" data-r="v" id="fmsView" aria-label="ARC 表示／計画全体（北が上）">PLAN</button><button type="button" data-r="f" aria-label="計画全体を表示">全体</button><button type="button" id="fmsMapM" aria-haspopup="true" aria-expanded="false" aria-label="地図の表示の入／切（無線施設・飛行場・識別符号）">MAP</button><span class="fz-qk" aria-label="模擬飛行（実機にはない）"><button type="button" id="fmsQRun" aria-label="模擬飛行の開始・停止">▶</button><button type="button" id="fmsQRate" aria-label="模擬飛行の倍速">×1</button></span></div><div class="fz-mapm" id="fmsMapMenu" hidden role="menu" aria-label="地図の表示"><b>MAP</b><button type="button" data-m="nav" role="menuitemcheckbox">NAVAIDS</button><button type="button" data-m="apt" role="menuitemcheckbox">AIRPORTS</button><button type="button" data-m="ids" role="menuitemcheckbox">IDENTS</button></div></div>
    <div class="fz-sim" aria-label="エミュレーターの操作（実機にはない欄）"><div class="fz-sh" id="fmsSimH"><b>エミュレーター操作</b><small>実機にはない欄です</small><i class="fz-tg" aria-hidden="true">▾ 開く</i></div>
      <div class="fz-sr"><div class="fz-seg" id="fmsSrc"><button type="button" data-s="SIM">模擬飛行</button><button type="button" data-s="GPS">端末の GPS</button></div>
        <button type="button" id="fmsRun" class="fz-run">▶ 開始</button>
        <div class="fz-seg" id="fmsRate">${[1,4,16,64,128,256].map(x=>`<button type="button" data-x="${x}">×${x}</button>`).join('')}</div></div>
      <div class="fz-sr" aria-label="誘導パネル（模擬）"><button type="button" id="fmsMot" title="Mark on Target：今の位置を目標として記録し、戻る経路を作る">MOT</button><button type="button" id="fmsGa" title="ゴーアラウンド（MOT 中はトランジションアップ）">GA／TU</button><label class="fz-gs">手動速度 <input id="fmsMan" type="number" inputmode="numeric" min="40" max="200" step="5" placeholder="自動"> kt</label></div>
      <div class="fz-sr"><label class="fz-gs">対地速度 <input id="fmsGs" type="number" inputmode="numeric" min="30" max="300" step="5"> kt</label>
        <button type="button" id="fmsRst">出発地に戻す</button><button type="button" id="fmsMsgB">メッセージ</button><button type="button" id="fmsHelpB">操作のヒント</button><button type="button" id="fmsWpB" title="今の区間の出発の地点へ（もう一度押すとさらに前へ）">◀ 前の地点</button><button type="button" id="fmsWpF" title="次の地点まで進んで、その次へ向かう">次の地点 ▶</button></div>
      <div class="fz-st" id="fmsSt"></div></div></div>
    <div class="fz-log" id="fmsLog" hidden><div class="fz-lh"><b>操作ログ</b><span class="fz-cnt"></span><button type="button" id="fmsLogCp">コピー</button><button type="button" id="fmsLogClr">消す</button><button type="button" id="fmsLogX">閉じる</button></div><div class="fz-lg"></div></div></div>`;
  document.body.appendChild(el);
  let lp=null;
  el.addEventListener('pointerdown',e=>{const b=e.target.closest('[data-k]');if(!b)return;b.classList.add('dn');if(b.dataset.k==='CLR'){lp=setTimeout(()=>{lp='done';key('CLRL')},600)}});
  el.addEventListener('pointerup',e=>{const b=e.target.closest('[data-k]');document.querySelectorAll('#fms .dn').forEach(x=>x.classList.remove('dn'));if(!b)return;if(b.dataset.k==='CLR'){if(lp==='done'){lp=null;return}clearTimeout(lp);lp=null}key(b.dataset.k)});
  el.addEventListener('pointercancel',()=>{clearTimeout(lp);lp=null});
  el.addEventListener('contextmenu',e=>{if(e.target.closest('.fz-mcdu'))e.preventDefault()});
  el.querySelector('.fz-rng').onclick=e=>{const b=e.target.closest('button');if(!b||!b.dataset.r)return;// ▶・×n（同じ列の模擬飛行ボタン）は縮尺を変えない
    if(b.dataset.r==='v'){F.view=F.view==='plan'?'own':'plan';b.textContent=F.view==='plan'?'ARC':'PLAN';mapDraw();return}
    if(b.dataset.r==='f'){F.view='plan';F.pv=null;$('fmsView').textContent='ARC';mapDraw();return}
    if(F.view==='plan'||!F.pos){planZoom(b.dataset.r==='+'?2:0.5);return}arcStep(b.dataset.r==='+'?-1:1)};
  mapGest($('fmsMap'));
  $('fmsClose').onclick=()=>close();
  $('fmsLink').onclick=toggleLink;
  $('fmsHide').onclick=()=>{F.hideMap=!F.hideMap;saveF();$('fmsHide').classList.toggle('on',F.hideMap);mapDraw()};
  $('fmsFly').onclick=()=>{if(window.FM&&window.FM.on){close(true);return}if(!F.link){toast('練習用の計画は飛行モードに出ません。「計画：練習用」を押して連動に戻すと出ます','bad');return}close(true);if(window.fmOpen)window.fmOpen()};
  $('fmsLogB').onclick=()=>{const L=$('fmsLog');L.hidden=!L.hidden;logDraw()};
  $('fmsLogX').onclick=()=>{$('fmsLog').hidden=true};
  $('fmsLogClr').onclick=()=>{F.log=[];F.t0=null;logDraw()};
  $('fmsLogCp').onclick=()=>{const t0=F.t0||0;const t=F.log.map(x=>{const s=Math.round((x.t-t0)/1000);return `${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}\t${KN[x.k]||x.k}\t${x.p}\t${x.sp||''}`}).join('\n');
    try{navigator.clipboard.writeText(t).then(()=>toast('操作ログをコピーしました'))}catch(e){}};
  $('fmsSrc').onclick=e=>{const b=e.target.closest('button');if(!b||!b.dataset.s)return;F.src=b.dataset.s;saveF();srcApply();if(F.src==='SIM'&&!F.pos){const L=legs();if(L[0]&&L[0].pos)F.pos=L[0].pos.slice()}draw()};
  $('fmsRun').onclick=()=>{if(F.src!=='SIM')return toast('端末の GPS で動いています。模擬飛行に切り替えると開始できます','bad');if(!F.sim.run&&!F.posOk){msg('NO PRESENT POSITION');toast('POSITION INIT（NAV IDENT の 6R）で位置を LOAD してから開始します','bad');draw();return}F.sim.run?simStop():simStart();draw()};
  $('fmsQRun').onclick=()=>$('fmsRun').click();knobInit();
  {const mb=$('fmsMapM'),mm=$('fmsMapMenu');const sync=()=>{const o=MO();mm.querySelectorAll('button').forEach(b=>{const on=!!o[b.dataset.m];b.setAttribute('aria-checked',on);b.classList.toggle('on',on)})};
    // MAP：押すと地図（無線施設・飛行場・識別符号）の入／切。長押しで個別に選ぶメニュー
    const mOn=()=>{const o=MO();return o.nav||o.apt||o.ids};const mSync=()=>mb.classList.toggle('on',mOn());mSync();let lp=null,lpd=false;
    mb.addEventListener('pointerdown',()=>{lpd=false;lp=setTimeout(()=>{lpd=true;mm.hidden=false;mb.setAttribute('aria-expanded','true');sync()},550)});['pointerup','pointerleave','pointercancel'].forEach(ev=>mb.addEventListener(ev,()=>clearTimeout(lp)));
    mb.onclick=e=>{e.stopPropagation();if(lpd){lpd=false;return}const o=MO();const v=!mOn();o.nav=o.apt=o.ids=v;saveF();mm.hidden=true;mSync();sync();mapDraw()};
    mm.onclick=e=>{const b=e.target.closest('button');if(!b||!b.dataset.m)return;const o=MO();o[b.dataset.m]=!o[b.dataset.m];saveF();sync();mSync();mapDraw()};
    document.addEventListener('pointerdown',e=>{if(!mm.hidden&&!mm.contains(e.target)&&e.target!==mb){mm.hidden=true;mb.setAttribute('aria-expanded','false')}})}
  $('fmsMot').onclick=()=>{motPush();draw()};$('fmsGa').onclick=()=>{if(F.mot)return motCancel(true);const L=legs();if(L.some(l=>l.seg==='MISS')&&!F.missAct){F.missAct=true;F.spdGA=true;draw()}else msg('INVALID ENTRY')};
  $('fmsMan').onchange=e=>{const v=+e.target.value;F.spdMan=v>=40&&v<=200?v:null;if(!F.spdMan)e.target.value='';draw()};
  $('fmsSimH').onclick=()=>{const p=el.querySelector('.fz-sim');const o=p.classList.toggle('open');p.querySelector('.fz-tg').textContent=o?'▴ 閉じる':'▾ 開く'};
  const fzSz=()=>{const sc=el.querySelector('.fz-bez'),br=el.querySelector('.fz-bar');if(sc)el.style.setProperty('--fzScrH',sc.offsetHeight+'px');if(br)el.style.setProperty('--fzBarH',br.offsetHeight+'px')};fzSz();addEventListener('resize',()=>setTimeout(fzSz,50));setTimeout(fzSz,300);
  $('fmsQRate').onclick=()=>{const X=[1,4,16,64,128,256];F.sim.x=X[(X.indexOf(F.sim.x)+1)%X.length];draw()};
  $('fmsRate').onclick=e=>{const b=e.target.closest('button');if(!b||!b.dataset.x)return;F.sim.x=+b.dataset.x;draw()};
  $('fmsGs').onchange=e=>{const v=+e.target.value;if(v>=30&&v<=300)F.sim.gs=v;else{F.sim.gs=null;e.target.value=''}draw()};
  $('fmsRst').onclick=()=>{simReset()};$('fmsWpB').onclick=()=>{wpJump(-1)};$('fmsWpF').onclick=()=>{wpJump(1)};$('fmsMsgB').onclick=()=>go('MSG');$('fmsHelpB').onclick=()=>go('HELP');
  document.addEventListener('keydown',e=>{if(e.target&&e.target.id==='fmsGs')return;if(!F.open||e.metaKey||e.ctrlKey||e.altKey)return;const k=e.key;
    if(/^[a-zA-Z0-9]$/.test(k)){key(k.toUpperCase());e.preventDefault()}else if(k==='.'||k==='/'){key(k);e.preventDefault()}else if(k===' '){key('SP');e.preventDefault()}else if(k==='-'){key('+/-');e.preventDefault()}
    else if(k==='Backspace'){key('CLR');e.preventDefault()}else if(k==='Delete'){key('DEL');e.preventDefault()}else if(k==='PageDown'){key('NEXT');e.preventDefault()}else if(k==='PageUp'){key('PREV');e.preventDefault()}else if(k==='Escape'){close()}});
  addEventListener('resize',()=>{if(F.open){fitScr();lskAlign();mapDraw()}});}
function pgReady(){if(window.PGEO)return;if(window.fmPgLoad)window.fmPgLoad();let n=0;const t=setInterval(()=>{if(window.PGEO||++n>40){clearInterval(t);if(window.PGEO)draw()}},250)}
function open(){pwApply();build();pgReady();F.open=true;$('fms').hidden=false;{const fb=$('fmsFly');if(fb){const on=window.FM&&window.FM.on;fb.textContent=on?(document.getElementById('fm')&&document.getElementById('fm').classList.contains('ck')?'PFD に戻る':'飛行モードに戻る'):'飛行モードで見る';fb.classList.toggle('on',!!on)}}setTimeout(()=>{try{knobLayout()}catch(e){}},30);document.documentElement.classList.add('fms-on');$('fmsHide').classList.toggle('on',F.hideMap);srcApply();fitScr();if(!F.posOk){F.page='IDENT';F.pg=0}
  if(!F.pos&&F.src==='SIM'){const L=legs();if(L[0]&&L[0].pos)F.pos=L[0].pos.slice();F.act=Math.min(1,Math.max(0,L.length-1))}draw()}
function close(keep){if(!keep&&window.FM&&window.FM.on)keep=true;F.open=false;if(F.pos){F.lastPos=F.pos.slice();saveF()}if(keep)return void((()=>{const e=$('fms');if(e)e.hidden=true;document.documentElement.classList.remove('fms-on')})());simStop();if(F.gpsW!=null){navigator.geolocation.clearWatch(F.gpsW);F.gpsW=null}const e=$('fms');if(e)e.hidden=true;document.documentElement.classList.remove('fms-on')}
/* ---------- コックピット表示（飛行モード）用：シミュレーターの状態を PFD・HSI 用にまとめる ----------
   シミュレーターは横の動きだけなので、高度は「計画の縦断面をそのまま飛んだら」の値（推定）：
   上昇は S.perf.roc、降下は降下角（PV ang）。STAR・進入の高度制限は「次の制限高度まで早めに降りて水平」（ステップダウン）、
   最終進入（FAF→滑走路末端＋50ft）は降下角のパス。TEMP COMP を ACTIVATE していれば補正後の高度を使う。 */
function vPath(L){const sp=staticPath(L);if(!sp||sp.pts.length<2)return null;const pts=sp.pts;const cum=[0];for(let k=1;k<pts.length;k++)cum[k]=cum[k-1]+gc(pts[k-1],pts[k]);
  const legD=i=>sp.seq[i]!=null?cum[sp.seq[i]]:null;const pl=activePlan();const A=ap(pl.route.dep),B=ap(pl.route.dst);const crz=lvlFt(PV.get('lvl'))||5000;const gs=+PV.get('tas')||120;
  const roc=+S.perf.roc||1000;const ang=+(PV.get('ang')||3);const k1=roc*60/gs,k2=6076*Math.tan(ang*Math.PI/180);const e0=A?A.e||0:0;
  const num=l=>{const v=(F.vc[l.id]&&F.vc[l.id].alt)||l.alt;if(!v)return null;const m=String(v).match(/^(FL)?(\d+)([AB])?/);return m?{a:m[1]?+m[2]*100:+m[2],t:m[3]||''}:null};
  const cons=[];let endD=null,endA=null,mi=-1;
  for(let i=1;i<L.length;i++){const l=L[i];if(l.seg==='MISS'){mi=i;break}const d=legD(i);if(d==null)continue;
    if(/^RW\d/.test(l.id)&&B){const r=B.rw.find(q=>'RW'+q.id===l.id);const ta=(F.vc[l.id]&&F.vc[l.id].alt)?num(l).a:Math.round((r&&r.te!=null?r.te:(B.e||0))+50);endD=d;endA=ta;continue}
    if(!/STAR|APP/.test(l.seg))continue;const n=num(l);if(n&&n.a<crz)cons.push({d,a:n.a,t:n.t,i,role:l.role})}
  if(endD==null&&B){const last=(mi>0?mi:L.length)-1;const d=legD(last);if(d!=null){endD=d;endA=(B.e||0)+50}}
  const anc=cons.filter(c=>c.t!=='A');if(endD!=null)anc.push({d:endD,a:endA,t:''});
  const late=x=>{let v=Infinity;for(const c of anc)if(c.d>=x-1e-6)v=Math.min(v,c.a+(c.d-x)*k2);return v};
  const seq=cons.slice();if(endD!=null)seq.push({d:endD,a:endA,t:'',end:1});
  const tod=(()=>{const t=seq[0];if(!t)return null;return Math.max(0,t.d-(crz-t.a)/k2)})();
  const des=x=>{if(tod==null||x<=tod)return Math.min(crz,late(x));let d0=tod,a0=crz;
    for(const c of seq){if(c.d<=d0)continue;const fl=c.t==='B'?-Infinity:c.a;const at=y=>Math.min(late(y),Math.max(fl,a0-(y-d0)*k2));if(c.d>=x)return at(x);a0=at(c.d);d0=c.d}return Math.min(late(x),a0)};
  let maA=null;if(mi>0)for(let i=mi;i<L.length;i++){const n=num(L[i]);if(n){maA=Math.max(maA||0,n.a)}}
  const altAt=x=>{if(endD!=null&&x>endD+0.01)return Math.min(maA||crz,endA+(x-endD)*k1);return Math.max(Math.min(e0,endA!=null?endA:e0),Math.min(crz,e0+x*k1,des(x)))};
  let flown=0;if(F.pos&&L[F.act]&&L[F.act].pos&&legD(F.act)!=null)flown=Math.max(0,legD(F.act)-gc(F.pos,L[F.act].pos));
  return {altAt,cons,endD,endA,maA,crz,flown,legD,k1,k2,e0,tod,seq:sp.seq,n:pts.length}}
/* ---------- AFCS ガイダンスパネル（IFR のモード：STBY・HDG・NAV・VNAV・IAS・VS・ALT・ALTA・APP・DCL）----------
   パネルを初めて押したとき、そのときの表示（VNAV・APP で計画どおり）から引き継ぐ。以後、高度・昇降率・速度は状態として積分する。
   モードの名前・切り替えの条件は FMS パイロットガイド 9 章（VNAV・VGP・VGP DCL）。書いていない所（ALT・VS・ALTA の昇降率など）は推定。 */
const casS=a=>Math.pow(1-6.8756e-6*(a||0),4.2559);
const tasFromCas=(c,a)=>c/Math.sqrt(casS(a));
function apInit(){if(F.ap)return F.ap;const c=cockpit();if(!c.on)return null;
  F.ap={alt:c.altTrue!=null?c.altTrue:(c.alt||0),vs:c.vs||0,lat:c.lat==='HDG'?'HDG':'NAV',latA:'',ver:c.ver==='VGP'?c.ver:'VNAV',verA:c.verA==='VGP'?'VGP':'',pit:'IAS',dcl:0,
    src:DC().nav==='FMS2'?'FMS':DC().nav==='FMS1'?'FMSX':'LOC',hdgB:Math.round(c.hdg||0),altSel:c.altSel!=null?c.altSel:Math.round((c.alt||0)/100)*100,altHold:c.altTrue!=null?c.altTrue:(c.alt||0),vsSel:Math.round((c.vs||0)/100)*100,iasSel:c.ias||100,side:'R'};
  if(c._legNav){const D=DC();D.nav=c._legNav;D.prv='';if(D.crs==null)D.crs=finalCrs();Object.assign(F.ap,{src:'LOC',lat:'LOC',ver:c.ver==='GS'?'GS':'VS'})}
  else if(c._legPrv){const D=DC();D.prv=c._legPrv;if(D.crs==null)D.crs=finalCrs();Object.assign(F.ap,{latA:'LOC',verA:c.verA==='GS'?'GS':''})}
  return F.ap}
function apTurn(dt){const a=F.ap;const tgt=a.lat==='HDG'?(a.hdgB+mv(activePlan())+360)%360:(F.hdgT||0);const cur=F.hdgT||0;const e=((tgt-cur+540)%360)-180;const r=Math.max(-3*dt,Math.min(3*dt,e));F.hdgT=(cur+r+360)%360}
// VGP の ARM 条件「MAP までの角度がある」：このアプリのデータに公示の降下角がないので、直線進入（名前に RWY）で FAF に高度がある進入を「角度あり」とする（推定）
function vgpAngOk(L,pl){const fi=L.findIndex(l=>l.role==='FAF');return fi>0&&!!L[fi].alt&&/RWY/.test(pl.proc.app||'')}
function apArmOk(L){const pl=activePlan();if(!pl.proc.app)return 'NO APPROACH';const a=L[F.act];const fi=L.findIndex(l=>l.role==='FAF');if(fi<0)return 'NO FAF';if(!vgpAngOk(L,pl))return 'NO VNAV ANGLE';
  const rem=remain(L,F.pos);if(rem.tot!=null&&rem.tot>30)return 'NOT WITHIN 30NM';return ''}
function apKey(k){if(!apInit())return 'FMS の飛行中（シミュレーター）だけ使えます';const a=F.ap;const L=legs();const pl=activePlan();const at=appType(pl.proc.app||'');const locApp=/^(ILS|LOC|LDA)/.test(at);const ils=/^ILS/.test(at);
  const vgpOff=()=>{if(a.ver==='VGP'||a.ver==='GS'){a.ver='VS';a.vsSel=Math.round(a.vs/100)*100}};
  switch(k){
    case 'STBY':Object.assign(a,{lat:'',latA:'',ver:'',verA:'',pit:'',dcl:0});return 'STBY：上位モードを全部解除';
    case 'HDG':if(a.lat==='HDG'){a.lat='';return 'HDG 解除'}vgpOff();a.lat='HDG';if(a.hdgB==null)a.hdgB=Math.round(((F.hdgT||0)-mv(pl)+360)%360);return '';
    case 'NAV':if(a.lat==='NAV'||a.lat==='LOC'||a.latA==='LOC'){a.lat=a.lat==='HDG'?'HDG':'';a.latA='';return 'NAV 解除'}vgpOff();if(a.src==='LOC'){if(!locApp)return 'VOR モードはこのエミュレーターでは未対応（DC の LNAV でナビソースを FMS に）';if(a.lat!=='HDG')a.lat='HDG';a.latA='LOC';return ''}a.lat='NAV';a.latA='';return '';
    case 'VNAV':if(a.ver==='VNAV'){a.ver='';return 'VNAV 解除'}if(a.src==='LOC')return 'VNAV はナビソースが FMS のときだけ';if(a.lat!=='NAV')return 'VNAV は LNAV（NAV）を入れてから';a.ver='VNAV';a.verA=a.verA==='ALTA'?'':a.verA;return '';
    case 'IAS':if(a.pit==='IAS'){a.pit='';a.dcl=0;return 'IAS 解除'}a.pit='IAS';a.iasSel=Math.round(casFromTas(gsNow(),a.alt));if(a.dcl===2)a.dcl=0;return '';
    case 'VS':if(a.ver==='VS'){a.ver='';a.verA=a.verA==='ALTA'?'':a.verA;return 'VS 解除'}a.ver='VS';a.vsSel=Math.round(a.vs/100)*100;if(Math.abs(a.altSel-a.alt)>50)a.verA='ALTA';return '';
    case 'ALT':if(a.ver==='ALT'){a.ver='';return 'ALT 解除'}a.ver='ALT';a.altHold=Math.round(a.alt);if(a.verA==='ALTA')a.verA='';return '';
    case 'ALTA':if(a.ver==='ALTA'||a.verA==='ALTA'){if(a.ver==='ALTA')a.ver='';a.verA=a.verA==='ALTA'?'':a.verA;return 'ALTA 解除'}if(Math.abs(a.altSel-a.alt)<=50)return '選択高度が今の高度と同じです';
      if(a.ver==='VS'&&Math.sign(a.vsSel)===Math.sign(a.altSel-a.alt))a.verA='ALTA';else{vgpOff();a.ver='ALTA'}if(a.dcl===2)a.dcl=0;return '';
    case 'APP':{if(a.verA==='VGP'||a.verA==='GS'||a.ver==='VGP'||a.ver==='GS'||a.latA==='LOC'||a.lat==='LOC'){if(a.ver==='VGP'||a.ver==='GS'){a.ver='VS';a.vsSel=Math.round(a.vs/100)*100}if(a.lat==='LOC')a.lat='HDG';a.verA='';a.latA='';a.dcl=0;return 'APP 解除'}
      // ナビソース FMS：VGP（ローカライザーでない進入だけ。マニュアル 9 章の ARM 条件）。LOC2：LOC と、ILS なら GS
      if(a.src!=='LOC'){if(locApp){const pv=DC().prv;if(pv){a.latA='LOC';a.verA=ils?'GS':'';return ils?'':'LOC のみ（グライドスロープなし）：縦は VS・ALT で'}
          msg('VGP UNAVAILABLE');return 'VGP は使えません：'+appType(pl.proc.app)+' はローカライザーの進入です。DC の PRV で LOC を予告してから APP（捕捉で LOC に切り替わる）か、DC の NAV でナビソースを LOC にしてから APP'}
        const e=apArmOk(L);if(e){msg('VGP UNAVAILABLE');return 'VGP を入れられません（'+e+'）'}a.verA='VGP';if(a.lat!=='NAV')a.latA='LNAV';return ''}
      if(!locApp)return 'LOC の進入が入っていません（DC の LNAV でナビソースを FMS に戻してください）';if(a.lat!=='LOC'){if(a.lat!=='HDG')a.lat='HDG';a.latA='LOC'}a.verA=ils?'GS':'';return ils?'':'LOC のみ（グライドスロープなし）：縦は VS・ALT で'}
    case 'DCL':{if(a.dcl){a.dcl=0;return 'DCL 解除'}if(locApp||a.src==='LOC')return 'DCL は FMS の進入（VGP）だけ（ナビソース FMS）';const e=apArmOk(L);if(e){msg('VGP UNAVAILABLE');return 'DCL を入れられません（'+e+'）'}
      a.verA=a.ver==='VGP'?'':'VGP';if(a.lat!=='NAV'){a.lat='HDG';a.latA='LNAV'}a.pit='IAS';a.iasSel=Math.round(casFromTas(gsNow(),a.alt));a.dcl=a.ver==='VGP'?2:1;return PV.get('app')&&PV.get('appf')?'':'DCL：APPROACH SPEED の INIT SPEED・FINAL SPEED が入っていないので、速度は今のまま'}
    case 'PFD':a.side=a.side==='R'?'L':'R';return '';}
  return k+'：このエミュレーターでは未対応（IFR のモードだけ）'}
function apSet(f,dv){if(!apInit())return;const a=F.ap;const pl=activePlan();
  if(f==='hdg'){a.hdgB=dv==='sync'?Math.round(((F.hdgT||0)-mv(pl)+360)%360):((Math.round(a.hdgB+dv)-1+360)%360)+1}
  else if(f==='alt'){a.altSel=dv==='sync'?Math.round(a.alt/100)*100:Math.max(0,Math.min(20000,a.altSel+dv));if(a.ver==='VS'&&Math.abs(a.altSel-a.alt)>50&&Math.sign(a.vsSel)===Math.sign(a.altSel-a.alt))a.verA='ALTA'}
  else if(f==='vs'){a.vsSel=dv==='sync'?Math.round(a.vs/100)*100:Math.max(-3000,Math.min(3000,a.vsSel+dv))}
  else if(f==='ias'){a.iasSel=dv==='sync'?Math.round(casFromTas(gsNow(),a.alt)):Math.max(40,Math.min(165,a.iasSel+dv))}}
function apStep(L,dt){const a=F.ap;const P=vPath(L);const d=P?P.flown:0;const gs=gsNow();const pa=P?P.altAt(d):a.alt;const slope=P?(P.altAt(d+0.2)-pa)/0.2*gs/60:0;const roc=+S.perf.roc||1000;
  const fi=L.findIndex(l=>l.role==='FAF');const dF=fi>0&&P?P.legD(fi):null;const pl=activePlan();const ils=/^(ILS|LOC|LDA)/.test(appType(pl.proc.app||''));
  const cl=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));let vc=0;
  // 最終進入のパス（VGP・GS）：FAF より手前は FAF の高さから降下角で延長した直線（グライドスロープと同じ考え）
  const pfA=x=>dF!=null&&x<dF?P.altAt(dF)+(dF-x)*P.k2:pa;const pf=P?pfA(d):pa;const slF=P?(dF!=null&&d<dF?-P.k2*gs/60:slope):0;
  // VGP・GS の捕捉：LNAV（LOC）中、FAF が次の地点か FAF まで 5NM 以内、パスが下りてきて機体の高さになったら
  if((a.verA==='VGP'||a.verA==='GS')&&(a.lat==='NAV'||a.lat==='LOC')&&dF!=null&&(F.act>=fi||dF-d<5)&&pf<=a.alt+20&&pf>=a.alt-150&&slF<0){a.ver=a.verA;a.verA='';if(a.dcl===1)a.dcl=2}
  // LOC の捕捉：最終進入のコース（FAF→滑走路末端）から横 1NM 以内、末端の手前 25NM 以内、向きが 100° 以内（推定）。捕捉したら FMS の地点を FAF（過ぎていれば末端）に合わせる
  if(a.latA==='LOC'&&(a.src==='LOC'||DC().prv)&&fi>0){const ri=L.findIndex((l,i)=>i>fi&&(/^RW\d/.test(l.id)||l.role==='MAPt'));if(ri>0&&L[fi].pos&&L[ri].pos&&F.pos){const thr=L[ri].pos,fc=crs(L[fi].pos,thr);const d13=gc(thr,F.pos),b13=crs(thr,F.pos);const rel=(b13-fc-180)*Math.PI/180;
      const along=d13*Math.cos(rel),xt=d13*Math.sin(rel),hd=Math.abs(((F.hdgT||0)-fc+540)%360-180);
      if(Math.abs(xt)<1&&along>0.3&&along<25&&hd<100){if(a.src!=='LOC'){const D=DC();D.nav=D.prv||'LOC2';D.prv='';a.src='LOC';if(D.crs==null)D.crs=finalCrs()}a.lat='LOC';a.latA='';const past=along<gc(L[fi].pos,thr);F.act=past?ri:fi;F.dto={i:F.act,from:dest(thr,(fc+180)%360,along+8),t:Date.now()};F.hdgT=F.hdgT}}}
  if(a.latA==='LNAV'&&a.lat==='HDG'&&dF!=null&&(F.act>=fi-1||dF-d<8)){a.lat='NAV';a.latA=''}
  switch(a.ver){
    case 'ALT':vc=cl((a.altHold-a.alt)*2,-500,500);break;
    case 'VS':vc=a.vsSel;break;
    case 'ALTA':vc=cl((a.altSel-a.alt)*2,-1000,1000);break;
    // VNAV：上昇は選択高度まで（VFLCH）、降下はパスに乗ってから選択高度まで（VPATH）。パスより下ならパスが来るまで水平（VALT。「できるだけ高く」）
    case 'VNAV':{let t,sl=0;if(slope>0){t=Math.min(pa,a.altSel);sl=t===pa?slope:0}else if(pa<a.alt-20){t=Math.min(a.alt,Math.max(pa,a.altSel));sl=t===pa?slope:0}else t=a.alt+(pa>a.alt&&slope===0?Math.min(pa,a.altSel)-a.alt:0);vc=cl(sl+(t-a.alt)*3,-1500,roc);break}
    case 'VGP':case 'GS':vc=cl(slF+(pf-a.alt)*3,-1500,500);break;
    default:vc=0}
  // ALTA：選択高度に近づいたら ALT（捕捉）
  if((a.ver==='ALTA'||(a.verA==='ALTA'&&a.ver==='VS'))&&Math.abs(a.altSel-a.alt)<Math.max(30,Math.abs(a.vs)/10)){a.ver='ALT';a.altHold=a.altSel;a.verA=''}
  a.cmd=a.ver?cl((vc-a.vs)/500,-1,1):null;a.vs+=cl(vc-a.vs,-300*dt,300*dt);a.alt+=a.vs*dt/60;if(a.alt<0){a.alt=0;a.vs=0}
  // 速度：IAS（DCL のときは INIT SPEED → FINAL SPEED、0.8kt/秒）
  let tc=null;if(a.pit==='IAS'){tc=a.iasSel;if(a.dcl===2){const iv=+PV.get('app')||a.iasSel,fv=+PV.get('appf')||iv,fd=+(PV.get('appfd')||0.5);const rem=remain(L,F.pos);const togo=rem.tot!=null?rem.tot:99;
      const dd=(iv+fv)/2*((iv-fv)/0.8)/3600;tc=togo<=fd+dd?fv+(iv-fv)*Math.max(0,(togo-fd)/Math.max(dd,0.01)):iv;a.dclT=Math.round(tc)}}
  if(tc!=null){const cur=casFromTas(gsNow(),a.alt);const rate=a.dcl===2?0.8:1.5;const nc=cur+cl(tc-cur,-rate*dt,rate*dt);a.tas=Math.round(tasFromCas(nc,a.alt)*10)/10}}
function apFill(o,L,P,d,ils,inFin){const a=F.ap;o.alt=Math.round(a.alt);o.vs=Math.abs(a.vs)<50?0:Math.round(a.vs);o.ias=casFromTas(gsNow(),a.alt);o.pitch=Math.atan(o.vs/(Math.max(30,gsNow())*101.27))*180/Math.PI;
  const v=a.ver==='VNAV'?(o.vs>100?'VFLCH':o.vs<-100?'VPATH':'VALT'):a.ver;o.ver=v||'';o.verA=a.verA||'';o.lat=a.lat==='NAV'?'LNAV':(a.lat||'');o.latA=a.latA||'';o.pit=a.dcl===2?'DCL':(a.pit||'');
  if(a.dcl===1)o.verA=(o.verA?o.verA+' ':'')+'DCL';o.altSel=a.altSel;o.hdgB=a.hdgB;o.vsSel=a.ver==='VS'?a.vsSel:null;o.spdRef=a.pit==='IAS'?(a.dcl===2&&a.dclT?a.dclT:a.iasSel):null;o.side=a.side;o.ap=1;
  o.panel={lat:a.lat==='LOC'?'APP':a.lat,ver:a.ver==='VGP'||a.ver==='GS'?'APP':a.ver,app:!!(a.verA==='VGP'||a.verA==='GS'||a.ver==='VGP'||a.ver==='GS'||a.latA==='LOC'||a.lat==='LOC'),ias:a.pit==='IAS',dcl:!!a.dcl,altaA:a.verA==='ALTA'};
  if(P&&(a.ver==='VGP'||a.ver==='GS'||((a.verA==='VGP'&&a.lat==='NAV')||(a.verA==='GS'&&a.lat==='LOC')))){{const L2=legs();const fi2=L2.findIndex(l=>l.role==='FAF');const dF2=fi2>0?P.legD(fi2):null;const pf2=dF2!=null&&d<dF2?P.altAt(dF2)+(dF2-d)*P.k2:P.altAt(d);o.vdev=Math.round(a.alt-pf2)}}else if(a.verA==='VGP'||a.verA==='GS')o.vdevNo=1
  if(P){const L2=legs();const fi2=L2.findIndex(l=>l.role==='FAF');const dF2=fi2>0?P.legD(fi2):null;const pf2=dF2!=null&&d<dF2?P.altAt(dF2)+(dF2-d)*P.k2:P.altAt(d);o._gpDev=Math.round(a.alt-pf2)}
  if(a.ver==='ALT'||a.ver==='VS'||a.ver==='ALTA'||a.ver===''){/* VNAV 以外：計画の縦断面からの高さの差は出さない */}}
/* ---------- DC（ディスプレイコントローラー）・RIC（リモートインスツルメントコントローラー）：PRIMUS EPIC AW139 パイロットガイド 4 章 ----------
   この席は 2 番側（FMS の地図が FMS2）。オンサイド＝2、クロスサイド＝1。副操縦士側の PFD は FMS1 を選んでいるものとする（推定。同じソースならアンバー：表 5-14）。
   DC：○BRG（OFF→VOR1→ADF1→DF→FMS1→OFF）・◇BRG（OFF→VOR2→FMS2→OFF。ADF2 はオプションで未装備）・NAV（オンサイド VOR/LOC→クロスサイド→オンサイド）・
       PRV（FMS のとき VOR/LOC を予告：OFF→オンサイド→クロスサイド→OFF。APP で捕捉したら予告のソースに切り替わる）・LNAV（オンサイド FMS→クロスサイド→オンサイド）・
       HSI（FULL⇔ARC。HOV は未対応）・MAP（ARC＋FMS の地図）・WX/TERR（未装備：NO WX/TAWS INSTALL を 5 秒）・ALT SEL（1 クリック 50ft）・BARO
   RIC：COURSE（PUSH DIR：VOR 局へ直行のコース）・DH（最初のひと回しで 200ft、1 クリック 10ft、20ft 未満で消える。PUSH TEST：電波高度計のテスト）・HEADING（PUSH SYNC） */
function DC(){if(!F.dc)F.dc={nav:'FMS2',prv:'',brg1:'OFF',brg2:'OFF',hsi:'FULL',map:false,mapR:10,baro:null,baroT:0,dh:null,crs:null,note:'',noteT:0,raT:0};return F.dc}
const isLocF=f=>{const v=+f;return v>=108&&v<112&&Math.round(v*10)%2===1};
function navLbl(n){if(n.startsWith('FMS'))return n;const side=n.slice(-1);const pl=activePlan();const at=appType(pl.proc.app||'');const fq=F.radio&&F.radio['nav'+side];
  return (/^(ILS|LOC|LDA)/.test(at)&&(!fq||fq==='---.--'||isLocF(fq))?'LOC':'VOR')+side}
function finalCrs(){const L=legs();const fi=L.findIndex(l=>l.role==='FAF');const ri=L.findIndex((l,i)=>i>fi&&(/^RW\d/.test(l.id)||l.role==='MAPt'));const v=mv(activePlan());
  if(fi>0&&ri>0&&L[fi].pos&&L[ri].pos)return Math.round((crs(L[fi].pos,L[ri].pos)-v+360)%360)||360;return F.hdgT!=null?Math.round((F.hdgT-v+360)%360):360}
function dcNote(t){const d=DC();d.note=t;d.noteT=Date.now()}
function dcSrc(n){const d=DC();const old=d.nav;if(old===n)return '';const toF=n.startsWith('FMS'),fromF=old.startsWith('FMS');
  if(F.ap||flying()){apInit()}d.nav=n;if(!toF){d.prv='';if(d.crs==null)d.crs=finalCrs()}
  const a=F.ap;if(a){a.src=n==='FMS2'?'FMS':n==='FMS1'?'FMSX':'LOC';
    if(toF!==fromF){const pl=activePlan();const lt=a.lat==='NAV'||a.lat==='LOC';if(lt){a.lat='HDG';a.hdgB=Math.round(((F.hdgT||0)-mv(pl)+360)%360)}a.latA='';
      if(a.ver==='VNAV'||a.ver==='VGP'||a.ver==='GS'){a.ver='VS';a.vsSel=Math.round(a.vs/100)*100}if(a.verA==='VGP'||a.verA==='GS')a.verA='';a.dcl=0;return lt?'横は HDG に変わりました':''}}return ''}
function dcKey(k){const d=DC();
  switch(k){
    case 'BRG1':{const s=['OFF','VOR1','ADF1','DF','FMS1'];d.brg1=s[(s.indexOf(d.brg1)+1)%s.length];return ''}
    case 'BRG2':{const s=['OFF','VOR2','FMS2'];d.brg2=s[(s.indexOf(d.brg2)+1)%s.length];return ''}
    case 'NAV':{const n=d.nav==='LOC2'||d.nav==='VOR2'?'LOC1':'LOC2';const r=dcSrc(n);return 'ナビソース '+navLbl(n)+(r?'。'+r:'')}
    case 'LNAV':{const n=d.nav==='FMS2'?'FMS1':'FMS2';const r=dcSrc(n);return 'ナビソース '+n+(n==='FMS1'?'（クロスサイド）':'')+(r?'。'+r:'')}
    case 'PRV':{if(!d.nav.startsWith('FMS'))return 'PRV はナビソースが FMS のときだけ';d.prv=d.prv===''?'LOC2':d.prv==='LOC2'?'LOC1':'';if(d.prv&&d.crs==null)d.crs=finalCrs();return d.prv?'予告 '+navLbl(d.prv):'予告 OFF'}
    case 'HSI':d.hsi=d.hsi==='FULL'?'ARC':'FULL';if(d.hsi==='FULL')d.map=false;return '';
    case 'MAP':if(d.map){d.map=false}else{d.map=true;d.hsi='ARC'}return '';
    case 'WX':dcNote('NO WX/TAWS INSTALL');return '';
    case 'PUSH_DIR':{if(!/^VOR/.test(navLbl(d.nav)))return '';const st=NAV.F[F['nav'+d.nav.slice(-1)]];if(st&&F.pos)d.crs=Math.round((crs(F.pos,[st[0],st[1]])-mv(activePlan())+360)%360)||360;return ''}
    case 'PUSH_TEST':d.raT=Date.now();return '';
    case 'PUSH_SYNC':apSet('hdg','sync');return '';
  }return ''}
function dcKnob(k,n){const d=DC();
  if(k==='ALT')return apSet('alt',50*n);
  if(k==='HDG')return apSet('hdg',n);
  if(k==='CRS'){if(d.crs==null)d.crs=finalCrs();d.crs=((d.crs+n-1)%360+360)%360+1;return}
  if(k==='DH'){if(d.dh==null){d.dh=200;return}d.dh=Math.max(0,Math.min(2500,d.dh+10*n));if(d.dh<20)d.dh=null;return}
  if(k==='BARO'){if(d.baro==null)d.baro=qnhNow()||29.92;d.baro=Math.round((d.baro+0.01*n)*100)/100;d.baroT=Date.now();return}
  if(k==='RNG'){const s=[5,10,20,40];d.mapR=s[(s.indexOf(d.mapR)+(n>0?1:s.length-1))%s.length]}}
function qnhNow(){try{const pl=activePlan();for(const ic of [pl.route.dst,pl.route.dep]){if(!ic)continue;const m=wxFor(ic).metar;if(!m||!m.raw)continue;const q=m.raw.match(/\sQ(\d{4})\b/),aa=m.raw.match(/\sA(\d{4})\b/);if(q||aa)return aa?+aa[1]/100:Math.round(+q[1]/33.8639*100)/100}}catch(e){}return null}
function dcFill(o,L,pl){const d0=DC();const d=F.ap?d0:Object.assign({},d0,{nav:o._legNav||d0.nav,prv:d0.prv||o._legPrv||''});const v=mv(pl);const a=F.ap;const at=appType(pl.proc.app||'');
  o.dc={nav:d.nav,prv:d.prv,brg1:d.brg1,brg2:d.brg2,hsi:d.hsi,map:d.map,mapR:d.mapR,dh:d.dh,note:Date.now()-d.noteT<5000?d.note:'',raTest:Date.now()-d.raT<5000,baroChg:Date.now()-d.baroT<6000};
  o.src2=navLbl(d.nav);o.prvLbl=d.prv?navLbl(d.prv):'';o.hdgT=F.hdgT;o.dcCrs=d.crs;
  // 気圧：実際の QNH（METAR）と DC の BARO の差の分、表示高度がずれる（1hPa＝27.3ft。推定）
  const q=qnhNow()||29.92;if(d0.baro==null)d0.baro=q;d.baro=d0.baro;o.baro=d.baro;if(o.alt!=null){o.altTrue=o.alt;o.alt=Math.round(o.alt+(d.baro-q)*33.8639*27.3)}
  // 結合しているか（表 5-14・コースポインター）：FMS は LNAV（MOT）、VOR/LOC は LOC モード
  const lat=a?a.lat:(o.lat==='LNAV'?'NAV':o.lat);const isF=d.nav.startsWith('FMS');o.coupled=isF?lat==='NAV':lat==='LOC';
  o.srcCol=d.nav==='FMS1'?'a':o.coupled?'m':'c';o.hdgEng=lat==='HDG';o.altaFD=!!(a&&(a.ver==='ALTA'||a.verA==='ALTA'));o.altRef=a&&a.ver==='ALT'?Math.round(a.altHold+(o.alt-(o.altTrue!=null?o.altTrue:o.alt))):null;
  // CDI：FMS は横ずれ（1 ドット＝RNP の半分。推定）、LOC は最終進入コースからの角度（1 ドット＝1.25°。推定）、VOR は選択コースとラジアルの差（1 ドット＝5°）
  o.cdi=null;o.cdiFlag=false;
  if(isF){if(o.xtk!=null){const sc=(o.rnp||1)/2;o.cdi=-o.xtk/sc}}
  else{const lb=navLbl(d.nav);o.crs=d.crs!=null?d.crs:finalCrs();
    if(lb.startsWith('LOC')){const fi=L.findIndex(l=>l.role==='FAF');const ri=L.findIndex((l,i)=>i>fi&&(/^RW\d/.test(l.id)||l.role==='MAPt'));
      if(fi>0&&ri>0&&F.pos){const thr=L[ri].pos,fc=crs(L[fi].pos,thr);const d13=gc(thr,F.pos),rel=(crs(thr,F.pos)-fc-180)*Math.PI/180;const al=d13*Math.cos(rel),xt=d13*Math.sin(rel);
        if(al>0.1&&al<25&&Math.abs(rel)<35*Math.PI/180){o.cdi=-Math.atan2(xt,al)*180/Math.PI/1.25;o.locAl=al;o.wpt='';}else o.cdiFlag=true}else o.cdiFlag=true}
    else{const st=NAV.F[F['nav'+d.nav.slice(-1)]];if(st&&F.pos){const rad=(crs([st[0],st[1]],F.pos)-v+360)%360;const df=((rad-o.crs+540)%360)-180;const to=Math.abs(df)>90;
        const dev=to?(((rad+180)-o.crs+540)%360)-180:-df;o.cdi=dev/5;o.toFrom=to?'TO':'FROM';o.wpt=F['nav'+d.nav.slice(-1)];o.dist=gc(F.pos,[st[0],st[1]])}else o.cdiFlag=true}}
  if(o.cdi!=null)o.cdi=Math.max(-2.4,Math.min(2.4,o.cdi));
  // GS のずれ（ドット：1 ドット＝0.35°。推定）
  if((a?(a.ver==='GS'||a.verA==='GS'):(o.ver==='GS'||o.verA==='GS'))&&o.locAl&&o.vdev!=null){o.vdevDots=Math.max(-2.4,Math.min(2.4,Math.atan2(o.vdev,o.locAl*6076)*180/Math.PI/0.35))}
  // FMS の表示（PI の下：パイロットガイド 5 章）：APP（FMS がナビソース・非精密進入・FAF の 2NM 手前から MAP・DGR なし）、OFST（オフセット。APP が優先）、MSG（CDU のメッセージ。最初の 6 秒は反転）、DGR（位置のセンサーなし）
  {const dgr=flying()&&!gpsMode();const app=isF&&!!pl.proc.app&&!o._locApp&&o._dF!=null&&o._d>=o._dF-2&&(o._endD==null||o._d<=o._endD+0.05)&&!dgr;
    o.fmsAnn={app,ofst:!app&&!!F.ofs,msg:!!F.flash,msgNew:!!(F.flash&&F.msgs[0]&&Date.now()-F.msgs[0].at<6000),dgr}}
  // LP/LPV の GNSS 進入モード（PFD の右上。「進入方式飛行中の手順」4-8 の図）：進入を入れたら ARMED（黒地に白）、FAF の 2NM 手前からで、かつインバウンドコースの ±10° 以内で ACTIVE（緑の枠）、
  //  SBAS が使えない（PREDICT LPV UNAVAIL・位置のセンサーなし）ときはアンバー（LPV なら縦のずれの目盛りにアンバーの ×：FMS マニュアル 7-6）。ACTIVE になったら MAPt まで続く
  //  ACTIVE の縦のずれは角度（FMS マニュアル 7-6）：フルスケール（2 ドット）＝GPA の 1/4 の角度。ただし 150m〜15m に収める（推定：ICAO の LPV の感度）。針の中の文字は L
  {const c=isF&&pl.proc.app&&!o._locApp?minSel(pl):null;const appSeg=L.some((l,i)=>i<=F.act&&l.seg==='APP')||(o._dF!=null&&o._d>=o._dF-2);
    if(c&&(c.k==='LPV'||c.k==='LP')&&o._dF!=null&&appSeg&&(o._endD==null||o._d<=o._endD+0.05)){
      const fail=!!F._lpvMsg||(flying()&&!gpsMode());const near=o._d>=o._dF-2;const fc=finalCrs();const tk=o.hdg!=null?o.hdg:fc;const dc=Math.abs(((tk-fc)%360+540)%360-180);
      if(near&&(dc<=10||F._lpvAct===activePlan().proc.app))F._lpvAct=activePlan().proc.app;else if(!near)F._lpvAct=null;
      const st=fail?'fail':F._lpvAct?'act':'arm';const lp={k:c.k,st};
      if(st==='act'&&c.k==='LPV'){const f=fasOf(pl);const g=f&&+f.gpa?+f.gpa:3;const dft=Math.max(0.03,(o._endD!=null?o._endD-o._d:1))*6076;
        const fs=Math.max(49,Math.min(492,Math.tan(g/4*Math.PI/180)*dft));lp.dots=Math.max(-2.4,Math.min(2.4,(o._gpDev!=null?o._gpDev:(o.vdev||0))/(fs/2)))}
      o.lpv=lp}else F._lpvAct=null}
  // DME の距離（PFD の左下：1 側は白、2 側は緑。実機の写真から）。手で合わせていなければ近くの局（自動同調）。DME の有無は区別しない（推定）
  {const c=closestNav(F.pos,1)[0];o.dme=[F.nav1||(c&&c.id),F.nav2||(c&&c.id)].map(id=>{const st=id&&(NAV.F[id]||(navaids().find(q=>q[0]===id)||[])[1]);if(!st||!F.pos)return null;const dd=gc(F.pos,[st[0],st[1]]);return dd<=199.9?{id,d:dd}:null})}
  // 方位ポインター
  const brg=s=>{if(s==='OFF')return null;if(/^VOR/.test(s)){const st=NAV.F[F['nav'+s.slice(-1)]];return st&&F.pos?{l:s,b:(crs(F.pos,[st[0],st[1]])-v+360)%360}:{l:s,b:null}}
    if(/^FMS/.test(s)){const t=L[F.act];return t&&t.pos&&F.pos?{l:s,b:(crs(F.pos,t.pos)-v+360)%360}:{l:s,b:null}}return {l:s,b:null}};
  o.brg1=brg(d.brg1);o.brg2=brg(d.brg2);
  // ARC＋MAP：FMS の地点（自機からの真方位と距離）
  if(d.map&&F.pos){o.mapPts=[];for(let i=Math.max(0,F.act-1);i<Math.min(L.length,F.act+8);i++){const l=L[i];if(!l.pos)continue;o.mapPts.push({id:l.id,b:crs(F.pos,l.pos),d:gc(F.pos,l.pos),act:i===F.act,miss:l.seg==='MISS'})}}
  // 電波高度：近くの飛行場の標高から出した目安（2500ft 未満だけ。推定）
  {const near=[pl.route.dst,pl.route.dep].map(ic=>ap(ic)).filter(Boolean).find(A=>F.pos&&A.p&&gc(F.pos,A.p)<15);if(near&&o.altTrue!=null){const ra=o.altTrue-(near.e||0);if(ra<2500)o.ra=Math.max(0,ra<250?Math.round(ra):Math.round(ra/10)*10)}}
}
function cockpit(){const L=legs();const pl=activePlan();const v=mv(pl);const on=!!(F.pos&&L.length>1&&(F.sim.run||flying()));
  const o={on,src:F.src,run:!!F.sim.run,radio:Object.assign({},F.radio),rnp:null};if(!on)return o;
  const P=vPath(L);const rem=remain(L,F.pos);const tas=gsNow();const d=P?P.flown:0;
  const alt=P?Math.round(P.altAt(d)):null;const vs=P?Math.round((P.altAt(d+0.2)-P.altAt(d))/0.2*tas/60):0;
  o.alt=alt;o.vs=Math.abs(vs)<50?0:vs;o.tas=Math.round(tas);o.ias=alt!=null?casFromTas(tas,alt):Math.round(tas);o.gs=Math.round(tas);
  {const w=windNow();if(w){o.wind=w}}
  o.hdg=F.hdgT!=null?((F.hdgT-v)%360+360)%360:null;
  const tr=F.turnR||0;o.bank=Math.max(-30,Math.min(30,Math.atan(tas*0.5144*tr*Math.PI/180/9.81)*180/Math.PI));
  o.pitch=Math.atan(o.vs/(Math.max(30,tas)*101.27))*180/Math.PI;
  const a=L[F.act];const from=F.dto&&F.dto.i===F.act?F.dto.from:(L[F.act-1]&&L[F.act-1].pos);
  o.wpt=a?a.id:'';o.dist=rem.to;o.ete=rem.to!=null&&tas>0?rem.to/tas*60:null;o.xtk=rem.xtk;o.rnp=rnpNow(L);
  o.crs=a&&a.pos&&from?((crs(from,a.pos)-v)%360+360)%360:o.hdg;
  {const si=spdInfo();o.spdRef=si&&si.v!=null?si.v:o.ias}
  // FMA（推定）：ピッチ軸 IAS、コレクティブ軸 VS／ALT／VGP（ILS は GS）、ロール軸 LNAV（ILS の最終は LOC）、HDG（ベクター）
  const fi=L.findIndex(l=>l.role==='FAF');const ils=/^(ILS|LOC|LDA)/.test(appType(pl.proc.app||''));const gsA=/^ILS/.test(appType(pl.proc.app||''));const dF=fi>0&&P?P.legD(fi):null;
  const inFin=dF!=null&&d>=dF-0.05&&(!P.endD||d<=P.endD+0.01);const inApp=a&&a.seg==='APP';const miss=a&&a.seg==='MISS';
  o.lat=F.vec&&F.vec.i===F.act?'HDG':'LNAV';o.latA='';o.pit='IAS';
  // パネルを触っていないとき：VNAV と APP を入れて計画どおり飛んでいるものとして表示（VFLCH 上昇・VPATH 降下・VALT 水平。マニュアル 9 章）
  if(miss){o.ver='GA';o.verA='';o.altSel=P&&P.maA?P.maA:null}
  else if(inFin){o.ver=ils?'VPATH':'VGP';o.verA='';o.altSel=P&&P.maA?P.maA:null}
  else{const climbing=o.vs>0,desc=o.vs<0;const nxt=P?P.cons.find(c=>c.d>d+0.05):null;
    o.ver=climbing?'VFLCH':desc?'VPATH':'VALT';o.verA=inApp&&fi>F.act-1&&!ils?'VGP':'';
    o.altSel=climbing?P.crz:(nxt&&nxt.a<=alt?nxt.a:alt)}
  // ローカライザーの進入は FMS では最終進入を飛べない（FMS パイロットガイド 6 章）：計画どおりの表示では、FAF の手前は PRV で LOC2 を予告して LOC・GS を ARM、最終は LOC2 で LOC・GS（LOC・LDA だけなら VS）
  if(ils&&!miss){if(inFin){o.lat='LOC';o.latA='';o.ver=gsA?'GS':'VS';o.verA='';o._legNav='LOC2'}else if(inApp&&fi>F.act-1){o.latA='LOC';o.verA=gsA?'GS':'';o._legPrv='LOC2'}}
  else if(!ils&&o.verA==='VGP'&&!vgpAngOk(L,pl))o.verA='';
  if(!ils&&inFin&&o.ver==='VGP'&&!vgpAngOk(L,pl))o.ver='VPATH';
  o._d=d;o._dF=dF;o._endD=P?P.endD:null;o._locApp=ils;
  o.panel={lat:o.lat==='LOC'?'APP':'NAV',ver:o.ver==='GS'?'APP':'VNAV',app:!!o.verA||inFin||!!o.latA,ias:true};
  if(F.ap)apFill(o,L,P,d,ils,inFin);
  // 外気温・気圧：到着地（なければ出発地）の METAR から。外気温は 2°C／1000ft で高度分を下げた目安（推定）
  try{for(const ic of [pl.route.dst,pl.route.dep]){if(!ic)continue;const m=wxFor(ic).metar;if(!m||!m.raw)continue;const t=tempOf(m.raw);const E=ap(ic);if(t!=null&&o.oat==null&&alt!=null)o.oat=Math.round(t-2*(alt-(E?E.e||0:0))/1000);
    const q=m.raw.match(/\sQ(\d{4})\b/),aa=m.raw.match(/\sA(\d{4})\b/);if(!o.qnh&&(q||aa))o.qnh=(aa?(+aa[1]/100):(+q[1]/33.8639)).toFixed(2)+' IN';if(o.oat!=null&&o.qnh)break}}catch(e){}
  // VNAV のパスのずれ（V の針）：FMS がナビソースで、降下に入ってから（TOD 以降）最終進入の前まで。1 ドット 250ft（パイロットガイド 5 章 表 5-9）
  if(P&&P.tod!=null&&d>=P.tod-0.3&&!inFin&&!miss){const vnavOn=F.ap?F.ap.ver==='VNAV':true;if(vnavOn||!F.ap)o.vpDev=Math.round((o.alt!=null?o.alt:0)-P.altAt(d))}
  // コレクティブのキュー（3 キューの FD）：コレクティブ軸のモードがあるとき。指令が 0 で自機の記号の高さ（推定：昇降率の指令差 ±500fpm で端まで）
  o.cue=F.ap?(F.ap.ver?(F.ap.cmd||0):null):0;
  if(o.vdev==null)o.vdev=0;dcFill(o,L,pl);return o}
window.fmsVPath=()=>vPath(legs());window.fmsDc=k=>{try{const r=dcKey(k);draw();return r}catch(e){return String(e)}};window.fmsKnob=(k,n)=>{try{dcKnob(k,n)}catch(e){}};window.fmsDcState=()=>DC();window.fmsAp=k=>{try{const r=apKey(k);draw();return r}catch(e){return String(e)}};window.fmsApSet=(f,v)=>{try{apSet(f,v)}catch(e){}};window.fmsApState=()=>F.ap;window.fmsCockpit=()=>{try{return cockpit()}catch(e){return {on:false,err:String(e)}}};
window.fmsOpen=open;window.fmsClose=k=>close(k);window.fmsLegs=()=>legs();window.fmsDbg={entriesFor:(a,b)=>entriesFor(a,b),tick:()=>simTick(),simStop:()=>simStop(),reset:()=>simReset(),PV,PAGES,go,key,X,F:()=>F,draw:()=>mapDraw()};
function addBtn(){const fb=document.getElementById('fmBtn');if(!fb||document.getElementById('fmsBtn'))return;const b=document.createElement('button');b.className='sub';b.id='fmsBtn';b.type='button';b.innerHTML='<svg class="hic" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h8M8 15h3M14 15h2"/></svg><span class="bl">FMS</span>';b.title='FMS エミュレーター（練習・ブリーフィング用）';// FMS は飛行モードの中の FMS に一本化：飛行モードを開いて、その上（下のバーを残して）に FMS を開く
  b.onclick=()=>{if(window.fmOpen){window.fmOpen();setTimeout(()=>{open();window.dispatchEvent(new Event('resize'))},60)}else open()};fb.parentNode.insertBefore(b,fb.nextSibling)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',addBtn);else addBtn();setTimeout(addBtn,800);
})();
