// Vercel function: /api/colors
// GET  -> { ok, colors: { "<item id>": ["Black", "Gold"] } }   (public; colors aren't private)
// POST -> { id, colors: [...] } with header "Authorization: Bearer <CLOSET_EDIT_KEY>"
// Same env vars as /api/categories: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, CLOSET_EDIT_KEY.
const crypto = require('node:crypto');

const COLORS = ["Yellow", "Blue", "Navy", "Beige", "White", "Bordeaux", "Khaki", "Coral", "Ecru", "Gray", "Lavender", "Magenta", "Brown", "Purple", "Mustard", "Orange", "Black", "Red", "Pink", "Turquoise", "Green", "Emerald green", "Baby blue", "Hot pink", "Light green", "Light pink", "Light yellow", "Neon green", "Neon orange", "Neon yellow", "Copper", "Denim", "Gold", "Silver", "Black denim", "Multicolor", "Neon blue", "No color"];

function keyMatches(header, key) {
  const given = String(header || '').replace(/^Bearer\s+/i, '');
  const a = crypto.createHash('sha256').update(given).digest();
  const b = crypto.createHash('sha256').update(key).digest();
  return given.length > 0 && crypto.timingSafeEqual(a, b);
}

async function readBody(req) {
  if (req.body && typeof req.body === 'object') return req.body;
  if (typeof req.body === 'string') return JSON.parse(req.body || '{}');
  let raw = '';
  for await (const chunk of req) raw += chunk;
  return JSON.parse(raw || '{}');
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const { SUPABASE_URL: url, SUPABASE_SERVICE_ROLE_KEY: service, CLOSET_EDIT_KEY: editKey } = process.env;
  if (!url || !service) return res.status(503).json({ ok: false, error: 'Not set up yet: add SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in Vercel' });
  const rest = `${url.replace(/\/$/, '')}/rest/v1/item_colors`;
  const headers = { apikey: service, Authorization: `Bearer ${service}`, 'Content-Type': 'application/json' };

  try {
    if (req.method === 'GET') {
      const r = await fetch(`${rest}?select=item_id,colors`, { headers });
      if (!r.ok) throw new Error(`Supabase ${r.status}: ${await r.text()}`);
      const rows = await r.json();
      const colors = {};
      for (const row of rows) colors[row.item_id] = Array.isArray(row.colors) ? row.colors : [];
      return res.status(200).json({ ok: true, colors });
    }

    if (req.method === 'POST') {
      if (!editKey) return res.status(503).json({ ok: false, error: 'Not set up yet: add CLOSET_EDIT_KEY in Vercel' });
      if (!keyMatches(req.headers.authorization, editKey)) return res.status(401).json({ ok: false, error: 'Wrong edit key' });
      let body;
      try { body = await readBody(req); } catch { return res.status(400).json({ ok: false, error: 'Bad JSON' }); }
      const id = String(body.id || '');
      if (!/^w\d{1,4}$/.test(id)) return res.status(400).json({ ok: false, error: 'Unknown item' });
      if (!Array.isArray(body.colors)) return res.status(400).json({ ok: false, error: 'colors must be a list' });
      const picked = new Set(body.colors.map(String));
      if ([...picked].some(c => !COLORS.includes(c))) return res.status(400).json({ ok: false, error: 'Unknown color' });
      const colors = COLORS.filter(c => picked.has(c));
      const r = await fetch(`${rest}?on_conflict=item_id`, {
        method: 'POST',
        headers: { ...headers, Prefer: 'resolution=merge-duplicates,return=minimal' },
        body: JSON.stringify({ item_id: id, colors, updated_at: new Date().toISOString() }),
      });
      if (!r.ok) throw new Error(`Supabase ${r.status}: ${await r.text()}`);
      return res.status(200).json({ ok: true });
    }

    res.setHeader('Allow', 'GET, POST');
    return res.status(405).json({ ok: false, error: 'Use GET or POST' });
  } catch (e) {
    console.error(e);
    return res.status(500).json({ ok: false, error: 'Server error' });
  }
};
