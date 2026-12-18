// Renders data/categories.json as docs/categories.md, a table that's easy to review.
// Run: node tools/categories/render.js
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..', '..');
const t = JSON.parse(fs.readFileSync(path.join(root, 'data', 'categories.json'), 'utf8'));

const cell = s => String(s ?? '').replace(/\|/g, '\\|');
const was = (us, uk) => (uk == null ? '_(not in screenshots)_' : uk === us ? '' : uk);
const flags = n => [n.added ? 'added' : '', n.note || ''].filter(Boolean).join('. ');

const out = [
  '# Closet categories',
  '',
  `Status: **${t.status}** (version ${t.version}). Source: ${t.source}.`,
  '',
  'Generated from `data/categories.json` by `tools/categories/render.js`. Edit the JSON, not this file.',
  '',
  '"Whering name" is blank when the US name is the same.',
  '',
];

for (const c of t.categories) {
  out.push(`## ${c.label}${c.whering && c.whering !== c.label ? ` (Whering: ${c.whering})` : ''}${c.proposed ? ' (proposed)' : ''}`, '');
  if (c.note) out.push(c.note, '');
  out.push('| Subcategory | Type | Whering name | Notes |', '|---|---|---|---|');
  for (const s of c.subcategories) {
    out.push(`| ${cell(s.label)} | | ${cell(was(s.label, s.whering))} | ${cell(flags(s))} |`);
    for (const ty of s.types || []) out.push(`| | ${cell(ty.label)} | ${cell(was(ty.label, ty.whering))} | ${cell(flags(ty))} |`);
  }
  out.push('');
}

out.push('## British to US words', '', '| Whering / UK | US |', '|---|---|');
for (const [uk, us] of Object.entries(t.americanize)) if (!uk.startsWith('_')) out.push(`| ${cell(uk)} | ${cell(us)} |`);
out.push('');

fs.writeFileSync(path.join(root, 'docs', 'categories.md'), out.join('\n'));
console.log('wrote docs/categories.md');
