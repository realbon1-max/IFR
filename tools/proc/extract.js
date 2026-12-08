// index.html から手順の生データ（PLD/PCD/CVD/DB/NAV/CHX）を取り出して data.json に書く
const fs=require('fs');const s=fs.readFileSync(process.argv[2]||'../../index.html','utf8');
function g(n){const i=s.indexOf('const '+n+'=');if(i<0)return null;let j=i+n.length+7,d=0,q=null;for(;j<s.length;j++){const c=s[j];if(q){if(c==='\\'){j++;continue}if(c===q)q=null;continue}if(c=='"'||c=="'")q=c;else if(c=='{'||c=='[')d++;else if(c=='}'||c==']'){d--;if(d==0)break}}return JSON.parse(s.slice(i+n.length+7,j+1))}
const out={};for(const n of ['PLD','PCD','CVD','DB','NAV','CHX','ARCP'])out[n]=g(n);
fs.writeFileSync(process.argv[3]||'data.json',JSON.stringify(out));console.log(Object.keys(out).map(k=>k+':'+(out[k]?Object.keys(out[k]).length:'-')).join(' '));
