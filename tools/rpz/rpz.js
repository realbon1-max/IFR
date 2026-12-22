/* ============================================================
   ルートの組み立て（経路タブの上に固定するピースの帯と「次に決めるもの」）
   出発 → 滑走路 → SID → 航空路 → STAR → 進入 → 目的地 の決まり具合と、
   前後がつながっていない所を色で示す。ピースを押すとその選択欄へ行く。
   ============================================================ */
(function(){
'use strict';
const PANES=['dep','enr','arr','alt'];
const short=s=>String(s||'').replace(/-RNAV$/,'').replace(/ DEPARTURE| ARRIVAL/,'').replace(/\s+/g,'');
const appS=n=>String(n||'').replace(/ or (LOC|LDA|NDB|VOR)( [A-Z])?/,'').replace(/\s*\(.*\)/,'').replace(/RWY\s*/,'').replace(/\s+/g,'');
const pl=a=>{let d=0;for(let i=1;i<a.length;i++)if(a[i-1]&&a[i])d+=gc(a[i-1],a[i]);return d};
const fp=f=>{try{return fixPos(f)}catch(e){return null}};
// 公示直行経路か航空路で直接つながっているか
function linked(a,b){if(!a||!b)return false;if(a===b)return true;try{const D=window.DIR||(typeof DIR!=='undefined'?DIR:null);if(D&&((D[a]||[]).some(d=>d.to===b)||(D[b]||[]).some(d=>d.to===a)))return true}catch(e){}
  try{const R=(typeof NAV!=='undefined'&&NAV.R)||{};for(const k in R){const P=R[k].p;if(P.includes(a)&&P.includes(b))return true}}catch(e){}return false}

// 今の計画の状態を調べる
function state(){const P=procSel();const R=S.route;const A=ap(R.dep),B=ap(R.dst);let C=null;try{C=routeCalc()}catch(e){}
  const vfrD=R.depMode==='vfr',vfrA=R.arrRule==='vfr';const pts=(C&&C.r&&C.r.pts)||[];
  const sidFx=C&&C.sid?[...(C.sid.ent||[]),...(C.sid.trn||[])]:[];
  const starOn=!!(P.star&&P.arrMode==='star');const starFx=starOn&&C&&C.arr?(C.arr.fixes||[]):[];
  const x=B&&(B.iac||[]).find(q=>q.n===P.app);
  let appFx=[];if(x){const G=window.PGEO&&PGEO[R.dst]&&PGEO[R.dst]['APP|'+x.n];if(G&&G.F)appFx=G.F.map(f=>f[0]);else if(C&&C.arr&&C.arr.appFix)appFx=C.arr.appFix.filter(f=>f[1]!=='MA').map(f=>f[0])}
  const p={};
  p.dep={k:'dep',t:'出発',v:R.dep||'',ok:!!A,go:'route'};
  p.rw={k:'rw',t:'滑走路',v:vfrD?'VFR':(P.drw||''),ok:vfrD||!!P.drw,go:'dep',sel:'[data-p="drw"]',auto:!vfrD&&P.drw&&!P.drwManual};
  p.sid={k:'sid',t:'SID',v:vfrD?'VFR':P.sid?short(P.sid):(P.sidNo?'なし':''),ok:vfrD||!!P.sid||!!P.sidNo,none:!P.sid&&!!P.sidNo,go:'dep',sel:'[data-p="sid"]'};
  p.enr={k:'enr',t:'航空路',v:pts.length?(pts.length<=2?pts.join('-'):pts[0]+'…'+pts[pts.length-1]):'',ok:pts.length>0,go:'enr',sel:'#rteSug'};
  p.star={k:'star',t:'STAR',v:vfrA?'VFR':starOn?short(P.star):(P.arrMode==='vec'?'誘導':P.arrMode==='full'||P.starNo?'なし':''),ok:vfrA||starOn||P.arrMode!=='star'||!!P.starNo,none:!starOn,go:'arr',sel:'[data-p="star"]'};
  p.app={k:'app',t:'進入',v:vfrA?'VFR':x?appS(x.n):'',ok:vfrA||!!x,go:'arr',sel:'[data-p="app"]'};
  p.dst={k:'dst',t:'目的',v:R.dst||'',ok:!!B,go:'route'};
  // つながりの確認
  const gaps=[];
  const sidEnd=C&&C.sid&&C.sid.sidEnd||'';
  // SID の出口から、出発地側へ戻る経路（例：HAPPO TWO で北の HAPPO へ出たあと、松本の MBE から航空路を始める）
  const back=(()=>{if(vfrD||!P.sid||!sidEnd||!pts.length||sidEnd===pts[0]||pts.includes(sidEnd)||!A)return false;const se=fp(sidEnd),r1=fp(pts[0]);if(!se||!r1)return false;
    return gc(se,r1)>5&&gc(A.p,r1)<gc(A.p,se)*0.6})();
  if(back){const a=fp(sidEnd),b=fp(pts[0]);gaps.push({at:'sid',back:true,a,b,from:sidEnd,to:pts[0],d:a&&b?gc(a,b):null,msg:'SID の出口から、出発地側へ戻る経路になっています。この SID に合う航空路を選んでください'});p.sid.bad=p.enr.bad=true}
  else if(!vfrD&&P.sid&&sidEnd&&pts.length&&sidEnd!==pts[0]&&!pts.includes(sidEnd)&&!linked(sidEnd,pts[0])){const a=fp(sidEnd),b=fp(pts[0]);gaps.push({at:'sid',a,b,from:sidEnd,to:pts[0],d:a&&b?gc(a,b):null,msg:'SID の出口から航空路の最初の fix まで、公示されていない直行になっています'});p.sid.bad=p.enr.bad=true}
  const last=pts[pts.length-1];let stE=null;try{const E=entriesFor(B.star||[],P.star);stE=[...E.rw,...E.tr][P.starE||0]}catch(e){}const st0=stE&&stE[1]&&stE[1][0];
  if(!vfrA&&starOn&&st0&&last&&st0!==last&&!pts.includes(st0)&&!linked(last,st0)){const a=fp(last),b=fp(st0);gaps.push({at:'star',a,b,from:last,to:st0,d:a&&b?gc(a,b):null,msg:'航空路の最後の fix から STAR の入口まで、公示されていない直行になっています'});p.enr.bad=p.star.bad=true}
  const starEnd=starFx[starFx.length-1];
  if(!vfrA&&starOn&&x&&starEnd&&appFx.length&&!appFx.includes(starEnd)&&!(C.arr.appFix||[]).some(f=>f[0]===starEnd)){const a=fp(starEnd),b=fp(appFx[0]);gaps.push({at:'app',a,b,from:starEnd,to:appFx[0],d:a&&b?gc(a,b):null,msg:'STAR の終わりが進入方式の fix につながっていません'});p.star.bad=p.app.bad=true}
  // 距離の帯（出発〜SID出口／航空路／STAR／進入）
  const depP=A&&A.p,dstP=B&&B.p;const seg=[];
  const sidPts=[depP,...sidFx.map(fp)].filter(Boolean);const enrPts=pts.map(fp).filter(Boolean);const starPts=starFx.map(fp).filter(Boolean);const appPts=appFx.map(fp).filter(Boolean);
  const lenOr=(a,fb)=>a.length>1?pl(a):fb;
  if(A&&B){const tot=gc(depP,dstP)||1;
    seg.push({k:'sid',ok:p.rw.ok&&p.sid.ok,d:sidPts.length>1?pl(sidPts):tot*0.12});
    if(sidPts.length&&enrPts.length&&p.sid.bad)seg.push({k:'gap',bad:true,d:gc(sidPts[sidPts.length-1],enrPts[0])});
    seg.push({k:'enr',ok:p.enr.ok,d:enrPts.length>1?pl(enrPts):(enrPts.length?tot*0.1:tot*0.5)});
    if(p.enr.bad&&p.star.bad&&enrPts.length&&starPts.length)seg.push({k:'gap',bad:true,d:gc(enrPts[enrPts.length-1],starPts[0])});
    seg.push({k:'star',ok:p.star.ok,none:p.star.none&&p.star.ok,d:starPts.length>1?pl(starPts):tot*0.15});
    seg.push({k:'app',ok:p.app.ok,d:appPts.length>1?pl(appPts):tot*0.1})}
  const tot=C&&C.tot?C.tot:null;
  return {p,gaps,seg,tot,C,P,A,B}}

/* ---------- 帯（固定）と「次に決めるもの」 ---------- */
function stripHTML(st){const order=['dep','rw','sid','enr','star','app','dst'];const n=order.filter(k=>st.p[k].ok&&!st.p[k].bad).length;
  const pc=k=>{const o=st.p[k];const cls=o.bad?'bad':o.ok?(o.none?'none':'ok'):'miss';const ic=o.bad?'!':o.ok?'✓':'＋';
    return `<button type="button" class="rpz-pc ${cls}" data-rpz="${k}" aria-label="${o.t}：${o.bad?'つながっていない':o.ok?(o.v||'決定'):'未選択'}"><span class="rpz-t"><i aria-hidden="true">${ic}</i>${o.t}</span><span class="rpz-v">${esc(o.ok||o.bad?(o.v||'—'):'未選択')}</span></button>`};
  const sum=st.seg.reduce((a,s)=>a+(s.d||0),0)||1;
  const bar=st.seg.map(s=>`<i class="rpz-sg ${s.bad?'bad':s.ok?(s.none?'none':'ok'):'miss'}" style="flex:${Math.max(0.04,(s.d||0)/sum).toFixed(3)}"></i>`).join('');
  return `<div class="rpz-h"><b>ルートの組み立て</b><span class="rpz-n${n===7?' done':''}">${n} / 7</span>${st.tot?`<span class="rpz-d">約${Math.round(st.tot)}NM</span>`:''}<button type="button" class="rpz-mapb" data-rpzmap="1" aria-label="航空路図で経路を見る">🗺 航空路図</button></div>
    <div class="rpz-row">${order.map(pc).join('')}</div>${st.seg.length?`<div class="rpz-bar" aria-hidden="true">${bar}</div>`:''}`}
function opt(label,sub,act,extra){return `<button type="button" class="rpz-op" data-rpzact="${esc(act)}"${extra||''}><b>${esc(label)}</b>${sub?`<small>${esc(sub)}</small>`:''}</button>`}
function nextHTML(st,inMap){const p=st.p,P=st.P;const R=S.route;
  // つながりの問題を先に
  if(st.gaps.length){const g=st.gaps[0];let ops='';
    if(g.back){try{RZ.sug=(sugCompute().opts||[]).filter(o=>o.sid===P.sid).slice(0,2)}catch(e){RZ.sug=[]}
      ops=RZ.sug.map((o,i)=>opt(o.rte,(o.starN?o.starN+'・':'')+'約'+Math.round(o.tot)+'NM','sugsid|'+i)).join('')+opt('おすすめルートを探す','SID と STAR をつなぐ案','sug')+opt('航空路を直す','航空路タブ','go|enr|#rteIn')+opt('SID を選び直す','出発タブ','go|dep|[data-p="sid"]')}
    else if(g.at==='sid'){try{RZ.sid=recSid().slice(0,2)}catch(e){RZ.sid=[]}let tOp='';try{const E=entriesFor(st.A.sid||[],P.sid);E.tr.forEach((t,k)=>{const te=t[1][t[1].length-1];if(!tOp&&te===g.to)tOp=opt(te+' トランジションを使う',t[1].join(' → '),'sidt|'+k)})}catch(e){}ops=tOp+RZ.sid.filter(o=>o.end===(routeCalc().r.pts||[])[0]).map((o,i)=>opt(o.name,(o.why||[]).slice(-1)[0]||'','sid|'+RZ.sid.indexOf(o))).join('')+opt('SID を選び直す','出発タブ','go|dep|[data-p="sid"]')+opt('おすすめルートを探す','SID と STAR をつなぐ案','sug')+opt('航空路を直す','航空路タブ','go|enr|#rteIn')}
    else if(g.at==='star'){try{RZ.star=recStar().slice(0,3)}catch(e){RZ.star=[]}const last=g.from;ops=RZ.star.filter(o=>o.start===last).slice(0,2).map(o=>opt(o.name,o.start+' から','star|'+RZ.star.indexOf(o))).join('')+opt('STAR を選び直す','到着タブ','go|arr|[data-p="star"]')+opt('おすすめルートを探す','SID と STAR をつなぐ案','sug')+opt('航空路を直す','航空路タブ','go|enr|#rteIn')}
    else{try{RZ.app=recApp().filter(o=>!o.ex).slice(0,3)}catch(e){RZ.app=[]}ops=RZ.app.slice(0,2).map((o,i)=>opt(appS(o.x.n),(o.why||[])[0]||'','app|'+i)).join('')+opt('進入方式を選び直す','到着タブ','go|arr|[data-p="app"]')}
    return card('つながっていない所があります'+(st.gaps.length>1?`（あと ${st.gaps.length-1} か所）`:''),`${g.from} → ${g.to}${g.d!=null?`（直線 ${Math.round(g.d)}NM）`:''}`,g.msg,ops,true)}
  if(!p.dep.ok||!p.dst.ok)return card('次に決めるもの：'+(!p.dep.ok?'出発飛行場':'目的飛行場'),'','上の「出発」「目的」の欄で飛行場を選んでください。',opt('ルートの入力へ','','go|route|'),false);
  if(!p.rw.ok){let ev=[];try{ev=rwyEval(R.dep,windsFor(R.dep,utc(R.etd)))}catch(e){}RZ.rw=ev.filter(e=>e.ok!==false).slice(0,3);
    return card('次に決めるもの：離陸滑走路','',ev.length&&ev[0].ok!=null?'風に合う順です。':'風の情報がないので、滑走路の一覧です。',RZ.rw.map((e,i)=>opt('RWY'+e.r.id,e.ok==null?'':(e.minH>=0?'向かい風'+e.minH:'背風'+(-e.minH))+'kt・横風'+e.worstX+'kt','rw|'+i)).join(''),false)}
  if(!p.sid.ok){try{RZ.sid=recSid().slice(0,2)}catch(e){RZ.sid=[]}
    return card('次に決めるもの：SID','RWY'+P.drw,'風・航空路とのつながり・目的地までの距離で選んだ候補です。',RZ.sid.map((o,i)=>opt(o.name,(o.why||[]).filter(w=>/つながる|約/.test(w)).join('・'),'sid|'+i)).join('')+opt('SID を使わない','レーダー誘導・直行','sidno'),false)}
  if(!p.enr.ok)return inMap?card('次に決めるもの：航空路','','上の地図で航空路の線をタップして組み立てるか、おすすめルートを探してください。',opt('おすすめルートを探す','航空路タブ','sug'),false):card('次に決めるもの：航空路','','おすすめルートを探すと、航空路の案が出ます。',opt('おすすめルートを探す','航空路タブ','sug')+opt('自分で入力する','航空路タブ','go|enr|#rteIn')+opt('地図で組み立てる','航空路図','map'),false);
  if(!p.star.ok){try{RZ.star=recStar().slice(0,2)}catch(e){RZ.star=[]}const last=(routeCalc().r.pts||[]).slice(-1)[0];
    return card('次に決めるもの：STAR',last?last+' から':'','航空路の最後の fix とのつながりと、着陸までの距離で選んだ候補です。',RZ.star.map((o,i)=>opt(o.name,(o.why||[]).filter(w=>/始まる|約/.test(w)).join('・'),'star|'+i)).join('')+opt('STAR を使わない','IAF へ直行','starno'),false)}
  if(!p.app.ok){try{RZ.app=recApp().filter(o=>!o.ex).slice(0,2)}catch(e){RZ.app=[]}
    return card('次に決めるもの：進入方式','','到着時刻の風・天気、機体の装備、ミニマで選んだ候補です。',RZ.app.map((o,i)=>opt(appS(o.x.n),(o.why||[])[0]||'','app|'+i)).join('')+opt('一覧から選ぶ','到着タブ','go|arr|[data-p="app"]'),false)}
  return `<div class="rpz-card done"><b>ルートができました</b><span>${st.tot?`約${Math.round(st.tot)}NM`:''}</span><div class="rpz-ops">${opt('飛行計画のひな形','','go|fpl|')}${opt('FMS に入れて確かめる','','fms')}</div></div>`}
function card(ttl,sub,note,ops,bad){return `<div class="rpz-card${bad?' bad':''}"><div class="rpz-ct"><b>${esc(ttl)}</b>${sub?`<span>${esc(sub)}</span>`:''}</div>${note?`<p>${esc(note)}</p>`:''}<div class="rpz-ops">${ops}</div></div>`}
const RZ={};
function goTo(pane,sel){if(pane&&$('p-'+pane))show(pane);setTimeout(()=>{const el=sel?document.querySelector('#p-'+pane+' '+sel)||document.querySelector(sel):null;
  const tgt=el||$('rpzNext');if(!tgt)return;const top=tgt.getBoundingClientRect().top+scrollY-stickH()-12;scrollTo({top,behavior:'smooth'});if(el&&el.focus&&/SELECT|INPUT|TEXTAREA/.test(el.tagName))setTimeout(()=>el.focus({preventScroll:true}),350)},60)}
function stickH(){let h=0;['header.top','#tabs','#rpz'].forEach(q=>{const e=document.querySelector(q);if(e&&getComputedStyle(e).position==='sticky')h=Math.max(h,e.getBoundingClientRect().bottom)});return h}
function done(msg){if(typeof MAP!=='undefined'&&MAP)MAP.key='';save();renderAll();if(msg)toast(msg)}
function act(a){const [k,i,s2]=a.split('|');const P=procSel();
  if(k==='go')return goTo(i,s2);
  if(k==='map')return mvOpen();
  if(k==='undo'){const b=$('rteUndo');if(b){b.click();if(MV.open)setTimeout(()=>render(),50)}return}
  if(k==='fms'){if(window.fmsOpen)window.fmsOpen();return}
  if(k==='sug'){goTo('enr','#rteSug');setTimeout(()=>{const b=$('sugGo');if(b)b.click()},120);return}
  if(k==='rw'){const e=RZ.rw[+i];if(!e)return;P.drw=e.r.id;P.drwManual=1;P.sidE=0;try{plViewReset('drw')}catch(x){}return done('離陸滑走路を RWY'+e.r.id+' にしました')}
  if(k==='sid'){const o=RZ.sid[+i];if(!o)return;P.sid=o.sid;P.sidT=o.sidT;P.sidE=0;P.sidNo=0;if(o.rw)P.drw=o.rw;try{const C=routeCalc();if(!(C.r.pts||[]).length&&o.end)S.route.rte=o.end}catch(x){}try{plViewReset('sid')}catch(x){}return done('SID を「'+o.name+'」にしました')}
  if(k==='sugsid'){const o=(RZ.sug||[])[+i];if(!o)return;S.route.rte=o.rte;if(o.star){P.star=o.star;P.starE=o.starE;P.arrMode='star';P.starNo=0}S.plView={};const el=$('rteIn');if(el)el.value=o.rte;return done('航空路を「'+o.rte+'」にしました')}
  if(k==='sidt'){P.sidT=+i;try{plViewReset('sidT')}catch(x){}return done('トランジションを設定しました')}
  if(k==='sidno'){P.sid='';P.sidT=-1;P.sidE=0;P.sidNo=1;return done('SID を使わないことにしました')}
  if(k==='star'){const o=RZ.star[+i];if(!o)return;P.star=o.star;P.starE=o.starE;P.arrMode='star';P.starNo=0;try{plViewReset('star')}catch(x){}return done('STAR を「'+o.name+'」にしました')}
  if(k==='starno'){P.star='';P.starE=0;P.arrMode='full';P.starNo=1;try{plViewReset('arrMode')}catch(x){}return done('STAR を使わないことにしました')}
  if(k==='app'){const o=RZ.app[+i];if(!o)return;P.app=o.x.n;try{plViewReset('app')}catch(x){}return done('進入方式を「'+o.x.n+'」にしました')}}
function render(){const box=$('rpz'),nx=$('rpzNext');if(!box||!nx)return;const on=PANES.includes(S.tab);box.hidden=nx.hidden=!on;
  if(!on&&!MV.open)return;
  let st;try{st=state()}catch(e){console.error(e);box.hidden=nx.hidden=true;return}
  if(on){box.innerHTML=stripHTML(st);nx.innerHTML=nextHTML(st);place()}
  if(MV.open)mvRender(st)}

/* ---------- 航空路図で見る（全画面） ---------- */
const MV={open:false};
function mvEl(){let o=$('rpzMap');if(o)return o;o=document.createElement('div');o.id='rpzMap';o.className='rpzmv';o.hidden=true;o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');o.setAttribute('aria-label','航空路図で経路を見る');
  o.innerHTML='<div class="rpzmv-h"><div class="rpzmv-top"><b>航空路図</b><span class="rpzmv-st"></span><button type="button" class="rpzmv-set" aria-expanded="false">設定</button><button type="button" class="rpzmv-x" aria-label="閉じる">✕ 閉じる</button></div><div class="rpzmv-strip"></div></div><div class="rpzmv-body"></div><div class="rpzmv-f"></div>';
  document.body.appendChild(o);
  o.querySelector('.rpzmv-x').onclick=mvClose;
  o.querySelector('.rpzmv-set').onclick=e=>{const on=o.classList.toggle('setopen');e.currentTarget.setAttribute('aria-expanded',on);mvSize()};
  o.addEventListener('click',e=>{const pc=e.target.closest('[data-rpz]');if(pc){const st=state();const q=st.p[pc.dataset.rpz];mvClose();if(!q)return;if(!q.ok||q.bad){goTo(PANES.includes(S.tab)?null:'enr','#rpzNext');return}goTo(q.go,q.sel);return}
    const op=e.target.closest('[data-rpzact]');if(op){const a=op.dataset.rpzact;if(/^(go|sug|fms)/.test(a))mvClose();act(a)}});
  addEventListener('keydown',e=>{if(e.key==='Escape'&&MV.open)mvClose()});
  addEventListener('resize',()=>{if(MV.open)mvSize()});
  return o}
function mvOpen(){const o=mvEl();MV.open=true;MV.y=scrollY;o.hidden=false;document.documentElement.classList.add('rpzmv-lock');
  if(!$('mapBox')){try{renderAll()}catch(e){}}
  render();setTimeout(()=>{mvSize();mvFit()},30)}
function mvClose(){const o=$('rpzMap');MV.open=false;const mb=$('mapBox');const home=$('rteMap');if(mb&&home&&!home.contains(mb))home.appendChild(mb);
  if(o){o.hidden=true;o.classList.remove('setopen')}document.documentElement.classList.remove('rpzmv-lock');
  const sv=$('mapSvg');if(sv)sv.style.height='';try{MAP&&MAP.apply&&MAP.apply()}catch(e){}if(MV.y!=null)scrollTo(0,MV.y);render()}
function mvRender(st){const o=mvEl();const body=o.querySelector('.rpzmv-body');const mb=$('mapBox');
  if(mb&&mb.parentNode!==body){body.querySelectorAll('#mapBox').forEach(x=>{if(x!==mb)x.remove()});body.appendChild(mb);if(MV.vb&&MAP){MAP.vb=MV.vb;MV.vb=null}setTimeout(mvSize,0)}
  o.querySelector('.rpzmv-strip').innerHTML=stripHTML(st).replace(/<button type="button" class="rpz-mapb"[^>]*>[^<]*<\/button>/,'');
  const miss=['rw','sid','enr','star','app'].filter(k=>!st.p[k].ok).map(k=>st.p[k].t);
  o.querySelector('.rpzmv-st').textContent=st.gaps.length?'未接続 '+st.gaps.length+' か所':miss.length?'未選択：'+miss.join('・'):'ルートができました';
  o.querySelector('.rpzmv-st').className='rpzmv-st '+(st.gaps.length?'bad':miss.length?'miss':'ok');
  const hasR=!!(S.route.rte||'').trim();const tip=`<div class="rpzmv-tip"><span>${hasR?'航空路の線や fix をタップすると、経路の続きを足せます':st.P.sid?'航空路の線をタップすると、SID の出口（'+esc((st.C&&st.C.sid&&st.C.sid.sidEnd)||'')+'）から経路を延ばせます':'航空路の線や fix をタップすると、そこから経路を始められます'}</span>${hasR?'<button type="button" class="rpzmv-undo" data-rpzact="undo">↶ 1区間戻す</button>':''}</div>`;
  o.querySelector('.rpzmv-f').innerHTML=tip+nextHTML(st,true);
  MV.gaps=st.gaps;mvGaps();mvWatch()}
function mvSize(){const o=$('rpzMap');if(!o||!MV.open)return;const sv=$('mapSvg');if(!sv)return;const h=o.querySelector('.rpzmv-h').offsetHeight,f=o.querySelector('.rpzmv-f').offsetHeight;
  const avail=Math.max(220,innerHeight-h-f-(o.classList.contains('setopen')?0:0));sv.style.height=avail+'px';o.style.setProperty('--rpzf',f+'px');try{MAP&&MAP.apply&&MAP.apply()}catch(e){}}
function mvFit(){try{const sv=$('mapSvg');const C=MAP&&MAP.C;if(!sv||!C)return;const pts=(C.path&&C.path.length?C.path:[ap(S.route.dep)&&ap(S.route.dep).p,ap(S.route.dst)&&ap(S.route.dst).p]).filter(Boolean);if(!pts.length)return;
  const xs=pts.map(PX),ys=pts.map(PY);let x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);const pad=Math.max(x1-x0,y1-y0)*.12+15;x0-=pad;x1+=pad;y0-=pad;y1+=pad;
  const ar=(sv.clientHeight||300)/(sv.clientWidth||300);let w=x1-x0,h=y1-y0;if(h/w>ar)w=h/ar;else h=w*ar;const cx=(x0+x1)/2,cy=(y0+y1)/2;
  MAP.vb={x:cx-w/2,y:cy-h/2,w,h};MAP.key=mapKey(C);MAP.apply&&MAP.apply()}catch(e){console.error(e)}}
// つながっていない所を地図に赤い点線で重ねる
function mvGaps(){const sv=$('mapSvg');if(!sv)return;const old=sv.querySelector('g.rpz-gap');if(old)old.remove();if(!MV.open||!MV.gaps||!MV.gaps.length)return;
  const ns='http://www.w3.org/2000/svg';const g=document.createElementNS(ns,'g');g.setAttribute('class','rpz-gap');let h='';
  for(const q of MV.gaps){if(!q.a||!q.b)continue;const x1=PX(q.a),y1=PY(q.a),x2=PX(q.b),y2=PY(q.b);const mx=(x1+x2)/2,my=(y1+y2)/2;
    h+=`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="var(--no)" stroke-width="4" stroke-dasharray="8 6" vector-effect="non-scaling-stroke" opacity=".95"/>`+
       `<g style="transform:translate(${mx}px,${my}px) scale(var(--k,1))"><rect x="-38" y="-11" width="76" height="20" rx="4" fill="var(--no)"/><text x="0" y="4" text-anchor="middle" font-size="12" font-weight="700" fill="#fff">未接続 ${q.d!=null?Math.round(q.d)+'NM':''}</text></g>`}
  g.innerHTML=h;sv.appendChild(g)}
function mvWatch(){const pn=$('mapPanel');if(pn&&!pn._rpzw){pn._rpzw=1;const addX=()=>{if(!MV.open||!pn.firstElementChild||pn.querySelector('.rpzmv-pcx'))return;const b=document.createElement('button');b.type='button';b.className='rpzmv-pcx';b.setAttribute('aria-label','選択をやめる');b.textContent='✕';
    b.onclick=()=>{S._selAw=null;S._selFx=null;S._selDr=null;const sv=$('mapSvg');if(sv&&MAP)sv.innerHTML=mapContent(MAP.C);mapPanel()};pn.prepend(b)};new MutationObserver(addX).observe(pn,{childList:true});addX()}
  const sv=$('mapSvg');if(!sv||sv._rpzw)return;sv._rpzw=1;new MutationObserver(()=>{if(MV.open&&!sv.querySelector('g.rpz-gap'))mvGaps()}).observe(sv,{childList:true})}
function place(){const t=$('tabs'),b=$('rpz');if(!t||!b)return;const cs=getComputedStyle(t);if(cs.position==='sticky'){b.style.top=(parseFloat(cs.top)||0)+t.offsetHeight+'px'}else b.style.top='0px'}
function init(){if($('rpz'))return;const t=$('tabs');if(!t)return;
  const b=document.createElement('div');b.id='rpz';b.className='rpz';b.setAttribute('role','region');b.setAttribute('aria-label','ルートの組み立て');
  const n=document.createElement('div');n.id='rpzNext';n.className='rpz-next';n.setAttribute('aria-live','polite');
  t.after(b);b.after(n);
  b.addEventListener('click',e=>{if(e.target.closest('[data-rpzmap]')){mvOpen();return}const pc=e.target.closest('[data-rpz]');if(!pc)return;const st=state();const o=st.p[pc.dataset.rpz];if(!o)return;
    if(!o.ok||o.bad){goTo(null,'#rpzNext');return}goTo(o.go,o.sel)});
  n.addEventListener('click',e=>{const op=e.target.closest('[data-rpzact]');if(op)act(op.dataset.rpzact)});
  const ra=window.renderAll;if(typeof ra==='function'){window.renderAll=function(){if(MV.open&&typeof MAP!=='undefined'&&MAP&&MAP.vb)MV.vb=Object.assign({},MAP.vb);const r=ra.apply(this,arguments);try{render()}catch(e){console.error(e)}return r};try{renderAll=window.renderAll}catch(e){}}
  const sh=window.show;if(typeof sh==='function'){window.show=function(p){const r=sh.apply(this,arguments);try{render()}catch(e){}return r};try{show=window.show}catch(e){}}
  addEventListener('resize',place);render()}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',()=>setTimeout(init,0));else setTimeout(init,0);
setTimeout(()=>{init();render()},900);
})();
