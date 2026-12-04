// IFRブリーフィングの「他機」表示用の中継（Cloudflare Workers に貼り付けて使う）
// ADS-B の公開APIはブラウザからの直接の取得を許していないため、ここを通して受け渡す。
// 決まった取得先と、このアプリのページからの依頼だけを通す。
const HOSTS = ['api.adsb.lol', 'opendata.adsb.fi', 'api.airplanes.live', 'opensky-network.org'];
const ORIGINS = ['https://realbon1-max.github.io'];

export default {
  async fetch(req) {
    const origin = req.headers.get('Origin') || '';
    const cors = {
      'Access-Control-Allow-Origin': ORIGINS.includes(origin) ? origin : ORIGINS[0],
      'Access-Control-Allow-Methods': 'GET, OPTIONS',
      'Vary': 'Origin',
    };
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (origin && !ORIGINS.includes(origin)) return new Response('forbidden origin', { status: 403, headers: cors });
    let target;
    try { target = new URL(new URL(req.url).searchParams.get('u') || ''); }
    catch (e) { return new Response('bad url', { status: 400, headers: cors }); }
    if (target.protocol !== 'https:' || !HOSTS.includes(target.hostname)) return new Response('host not allowed', { status: 403, headers: cors });
    const r = await fetch(target.toString(), { headers: { 'User-Agent': 'ifr-briefing-traffic/1.0', 'Accept': 'application/json' } });
    const h = new Headers(cors);
    h.set('Content-Type', r.headers.get('Content-Type') || 'application/json');
    h.set('Cache-Control', 'no-store');
    return new Response(r.body, { status: r.status, headers: h });
  },
};
