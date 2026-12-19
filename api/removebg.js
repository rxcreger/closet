// Vercel function: /api/removebg
// POST { image: "data:image/jpeg;base64,..." } with header "Authorization: Bearer <CLOSET_EDIT_KEY>"
//   -> { ok, image: "data:image/png;base64,..." }  the piece on a flat green background; the page cuts the green out.
// Needs GEMINI_API_KEY (Google AI Studio, billing on) and CLOSET_EDIT_KEY in Vercel.
const crypto = require('node:crypto');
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
const MODEL = process.env.GEMINI_IMAGE_MODEL || 'gemini-3.1-flash-image';
const PROMPT = 'Isolate the main clothing item, shoe, bag or accessory in this photo. Remove the person, mannequin, hanger, hands, hair, skin, other items and the whole background. Keep the item exactly as it is: same color, texture, shape, stitching and logos, with nothing added. Place it centered on a flat, pure chroma green (#00FF00) background with no shadow, no gradient and no floor. Leave a margin around it.';

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const { GEMINI_API_KEY: gkey, CLOSET_EDIT_KEY: editKey } = process.env;
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return res.status(405).json({ ok: false, error: 'Use POST' }); }
  if (!gkey) return res.status(503).json({ ok: false, error: 'Not set up yet: add GEMINI_API_KEY in Vercel' });
  if (!editKey) return res.status(503).json({ ok: false, error: 'Not set up yet: add CLOSET_EDIT_KEY in Vercel' });
  if (!keyMatches(req.headers.authorization, editKey)) return res.status(401).json({ ok: false, error: 'Wrong edit key' });
  try {
    let body; try { body = await readBody(req); } catch { return res.status(400).json({ ok: false, error: 'Bad JSON' }); }
    const m = /^data:(image\/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$/.exec(String(body.image || ''));
    if (!m) return res.status(400).json({ ok: false, error: 'Send the photo as a data URL' });
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': gkey },
      body: JSON.stringify({ contents: [{ parts: [{ text: PROMPT }, { inlineData: { mimeType: m[1], data: m[2] } }] }], generationConfig: { responseModalities: ['IMAGE'] } }),
    });
    if (!r.ok) { console.error('Gemini', r.status, (await r.text()).slice(0, 300)); return res.status(502).json({ ok: false, error: 'The image service said no' }); }
    const j = await r.json();
    const part = ((j.candidates || [])[0]?.content?.parts || []).find(p => p.inlineData || p.inline_data);
    const d = part && (part.inlineData || part.inline_data);
    if (!d || !d.data) return res.status(502).json({ ok: false, error: 'No image came back' });
    return res.status(200).json({ ok: true, image: `data:${d.mimeType || d.mime_type || 'image/png'};base64,${d.data}` });
  } catch (e) {
    console.error(e);
    return res.status(500).json({ ok: false, error: 'Server error' });
  }
};
