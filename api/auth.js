// Vercel function: /api/auth
// POST with header "Authorization: Bearer <CLOSET_EDIT_KEY>" -> 200 { ok: true } if the key matches, 401 if not.
// The site calls this when Becca signs in, so a wrong key is caught right away instead of on the first edit.
// It grants nothing by itself: /api/categories, /api/colors and /api/brands each check the key on every write.
const crypto = require('node:crypto');

function keyMatches(header, key) {
  const given = String(header || '').replace(/^Bearer\s+/i, '');
  const a = crypto.createHash('sha256').update(given).digest();
  const b = crypto.createHash('sha256').update(key).digest();
  return given.length > 0 && crypto.timingSafeEqual(a, b);
}

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return res.status(405).json({ ok: false, error: 'Use POST' }); }
  const editKey = process.env.CLOSET_EDIT_KEY;
  if (!editKey) return res.status(503).json({ ok: false, error: 'Not set up yet: add CLOSET_EDIT_KEY in Vercel' });
  if (!keyMatches(req.headers.authorization, editKey)) {
    await new Promise(r => setTimeout(r, 600)); // slow down guessing
    return res.status(401).json({ ok: false, error: 'Wrong edit key' });
  }
  return res.status(200).json({ ok: true });
};
