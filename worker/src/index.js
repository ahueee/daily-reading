const ORIGINS = ['https://ahueee.github.io', 'http://localhost:8765'];

const cors = req => {
  const o = req.headers.get('Origin');
  return {
    'Access-Control-Allow-Origin': ORIGINS.includes(o) ? o : ORIGINS[0],
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Vary': 'Origin',
  };
};
const json = (req, body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', ...cors(req) } });

const clip = (s, n) => String(s ?? '').slice(0, n);

export default {
  async fetch(req, env) {
    const { pathname } = new URL(req.url);
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors(req) });

    if (pathname === '/click' && req.method === 'POST') {
      let b;
      try { b = JSON.parse(await req.text()); } catch { return json(req, { ok: false }, 400); }
      if (!env.OWNER_KEY || b.key !== env.OWNER_KEY) return json(req, { ok: false }, 403);
      const date = clip(b.date, 10), url = clip(b.url, 500);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !/^https?:\/\//.test(url)) return json(req, { ok: false }, 400);
      const source = clip(b.source, 60), tag = clip(b.tag, 60), slot = clip(b.slot, 20);
      const r = await env.DB.prepare('INSERT OR IGNORE INTO clicks (date,url,source,tag,slot) VALUES (?,?,?,?,?)')
        .bind(date, url, source, tag, slot).run();
      if (r.meta.changes) {
        await env.DB.batch([
          env.DB.prepare('INSERT INTO scores (source,tag,clicks) VALUES (?,?,1) ON CONFLICT(source,tag) DO UPDATE SET clicks=clicks+1').bind(source, tag),
          env.DB.prepare('INSERT OR IGNORE INTO kept (date,url) VALUES (?,?)').bind(date, url),
        ]);
      }
      return json(req, { ok: true });
    }

    if (pathname === '/read' && req.method === 'GET') {
      const { results } = await env.DB.prepare('SELECT date,url FROM kept ORDER BY date DESC').all();
      return json(req, results);
    }

    if (pathname === '/stats' && req.method === 'GET') {
      const scores = (await env.DB.prepare('SELECT source,tag,clicks FROM scores ORDER BY clicks DESC').all()).results;
      const recent = (await env.DB.prepare('SELECT date,url,source,tag,slot FROM clicks ORDER BY date DESC').all()).results;
      return json(req, { scores, recent });
    }

    return json(req, { ok: false }, 404);
  },

  async scheduled(_e, env) {
    await env.DB.prepare("DELETE FROM clicks WHERE date < date('now','-90 days')").run();
  },
};
