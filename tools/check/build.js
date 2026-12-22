// 照合ページの「不確定」リスト uncertain.js を作る
//  1) アプリが推定・補完した手順（分けたときの印 r[6]：仮称・向きから割り当て・滑走路からの部分を補完）をアプリから読み出す
//  2) 手作業で近似した手順（manual.json）を足す
//  使い方：アプリをローカルで開ける状態にして  node build.js http://localhost:8765/  → ../../uncertain.js
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const url=process.argv[2]||'http://localhost:8765/';const b=await chromium.launch();const p=await (await b.newContext()).newPage();
await p.goto(url);await p.waitForFunction(()=>typeof DB!=='undefined');
const auto=await p.evaluate(()=>{const o=[];const W={unpub:'公示されていない名前（仮称）をアプリで付けた',dir:'チャートの経路に手順名がなく、NORTH・SOUTH などの向きから経路を割り当てた',borrow:'AIP の読み取りで滑走路からの部分がなく、同じチャートの滑走路からの経路で補った'};
  for(const a in DB)for(const k of ['sid','star'])for(const r of DB[a][k]||[]){const f=r[6]||{};const why=Object.keys(W).filter(x=>f[x]).map(x=>W[x]);if(!why.length)continue;
    o.push({a,k:k.toUpperCase(),c:r[5]||r[0],n:r[0],why:why.join('／')+'。経路：'+(r[2]||[]).map(e=>e[1].join('-')).join('、')})}return o});
await b.close();
const man=JSON.parse(fs.readFileSync(path.join(__dirname,'manual.json'),'utf8'));
let mis=[];try{mis=JSON.parse(fs.readFileSync(path.join(__dirname,'fms_mismatch.json'),'utf8'))}catch(e){}
const U={};for(const x of [...auto,...man,...mis]){const k=x.a+'|'+x.k+'|'+x.c;(U[k]=U[k]||[]).push({n:x.n,why:x.why,t:x.t||''})}
const js='/* 照合ページ用：不確定な手順（推定・補完・近似したもの）。tools/check/build.js が作る */\nwindow.CKU='+JSON.stringify(U)+';\n';
fs.writeFileSync(path.join(__dirname,'..','..','uncertain.js'),js);console.log(Object.keys(U).length,'charts',auto.length+man.length,'items')})();
