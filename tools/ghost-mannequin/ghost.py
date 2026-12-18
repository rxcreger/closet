#!/usr/bin/env python3
"""Turn Closet item photos into ghost mannequin cutouts with Nano Banana (Gemini).

  python3 tools/ghost-mannequin/ghost.py edit w0 w5      # make previews, changes nothing in img/
  python3 tools/ghost-mannequin/ghost.py apply w0        # swap the approved cutout into the site
  python3 tools/ghost-mannequin/ghost.py list            # photo items not yet cut out

The Gemini key comes from GEMINI_API_KEY, or from a network secret on
generativelanguage.googleapis.com (header x-goog-api-key), which the
cloud proxy adds to each request. Needs Pillow only.
"""
import argparse, base64, io, json, os, re, shutil, sys, urllib.error, urllib.request
from collections import deque
from PIL import Image, ImageChops, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
IMG, INDEX, SW = (os.path.join(ROOT, p) for p in ('img', 'index.html', 'sw.js'))
OUT = os.environ.get('GHOST_OUT', os.path.join(ROOT, 'tools', 'ghost-mannequin', 'out'))
API = 'https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent'
# Newest first; the first one the API accepts is used. Override with --model.
MODELS = ['gemini-nano-banana-3', 'gemini-nano-banana-2.1', 'gemini-3.1-flash-image', 'gemini-3-pro-image', 'gemini-2.5-flash-image']
LIGHT = {'white', 'cream', 'ivory', 'beige', 'light grey', 'light gray', 'silver', 'nude', 'off white'}
DARK = {'black', 'navy', 'brown', 'bordeaux', 'burgundy', 'red', 'charcoal', 'dark grey', 'dark gray'}
WHITE, GREEN, MAGENTA = (255, 255, 255), (0, 200, 80), (230, 0, 160)

PROMPT = """Edit this product photo into a professional e-commerce "ghost mannequin" (invisible mannequin) image of the {name}.
- Remove the person, mannequin, hanger, hands, hair and any other items completely. Show only this one garment.
- Always show the FRONT of the garment, straight on, even if the photo shows it from the back, side or at an angle.
- Keep the garment's natural 3D worn shape, as if worn by an invisible body: filled out, symmetrical.
- Where there are openings (neckline, collar, waistband, sleeves, leg openings), show the inside back of the garment, so it looks hollow, not flat.
- Keep the exact color, fabric texture, print, stitching, buttons, hardware and logos. Do not restyle, recolor or add details.
- Fill in any part of the garment that was hidden by arms, hair or bags so it looks complete and natural.
- Background: one flat, solid {bg_name} ({bg_hex}) from edge to edge. No shadow, no gradient, no floor, no props, no text.
- Center the whole garment with nothing cut off at the edges."""


def items():
    src = open(INDEX, encoding='utf-8').read()
    return {m.group(1): json.loads(m.group(0)) for m in re.finditer(r'\{"id":"(w\d+)"[^{}]*\}', src)}


def pick_background(colors):
    """White, unless the garment is light: then a chroma colour it doesn't contain."""
    cs = [c.lower() for c in colors]
    if cs and cs[0] in DARK and not any(c in LIGHT for c in cs):
        return WHITE, 'pure white'
    if any('green' in c or 'olive' in c or 'khaki' in c for c in cs):
        return MAGENTA, 'flat magenta'
    return GREEN, 'flat chroma-key green'


def call_gemini(png, prompt, models):
    body = json.dumps({
        'contents': [{'parts': [{'text': prompt},
                                {'inline_data': {'mime_type': 'image/png', 'data': base64.b64encode(png).decode()}}]}],
        'generationConfig': {'responseModalities': ['TEXT', 'IMAGE']},
    }).encode()
    headers = {'Content-Type': 'application/json'}
    if os.environ.get('GEMINI_API_KEY'):
        headers['x-goog-api-key'] = os.environ['GEMINI_API_KEY']
    last = None
    for model in models:
        req = urllib.request.Request(API.format(model), body, headers)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.load(r)
        except urllib.error.HTTPError as e:
            last = f'{model}: HTTP {e.code} {e.read()[:300].decode(errors="replace")}'
            if e.code == 404 or (e.code == 400 and 'not found' in last.lower()):
                continue  # model id not offered; try the next one
            raise SystemExit(last)
        for cand in data.get('candidates', []):
            for part in cand.get('content', {}).get('parts', []):
                blob = part.get('inline_data') or part.get('inlineData')
                if blob:
                    return model, base64.b64decode(blob['data'])
        last = f'{model}: no image returned: {json.dumps(data)[:300]}'
        raise SystemExit(last)
    raise SystemExit(f'No model worked. Last error: {last}')


def chroma_out(im, bg):
    """Chroma background (the garment never contains it): key every pixel near it,
    including gaps like between arm and body, with a soft ramp, and remove colour spill."""
    r, g, b = im.convert('RGB').split()
    if bg == GREEN:   # green spill: G no higher than max(R, B)
        key = ImageChops.subtract(g, ImageChops.lighter(r, b))
        g = ImageChops.darker(g, ImageChops.lighter(r, b))
    else:             # magenta spill: R and B no higher than G + a little
        key = ImageChops.subtract(ImageChops.darker(r, b), g)
        cap = g.point(lambda v: min(255, v + 10))
        r, b = ImageChops.darker(r, cap), ImageChops.darker(b, cap)
    alpha = key.point(lambda v: 255 if v < 40 else 0 if v > 110 else int(255 * (110 - v) / 70))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    # Despill only near the cutout's edge, so blue, purple or green in the garment itself stays.
    edge = alpha.point(lambda v: 255 if v < 250 else 0).filter(ImageFilter.MaxFilter(7))
    r0, g0, b0 = im.convert('RGB').split()
    r, g, b = (Image.composite(new, old, edge) for new, old in ((r, r0), (g, g0), (b, b0)))
    out = Image.merge('RGBA', (r, g, b, alpha))
    box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    return out.crop(box) if box else out


def knock_out(im, bg, tol=38, holes=False):
    """Make the flat background transparent: flood-fill from the edges, so white
    or grey inside the garment (like the inner neckline) stays. With holes=True,
    enclosed background patches (between straps, inside loops) go too."""
    im = im.convert('RGB')
    w, h = im.size
    r, g, b = ImageChops.difference(im, Image.new('RGB', im.size, bg)).split()
    near = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v <= tol else 0)  # max channel gap
    px, seen = near.load(), bytearray(w * h)
    q = deque((x, y) for x in range(w) for y in (0, h - 1))
    q.extend((x, y) for y in range(h) for x in (0, w - 1))
    while q:
        x, y = q.popleft()
        i = y * w + x
        if seen[i] or not px[x, y]:
            continue
        seen[i] = 1
        if x > 0: q.append((x - 1, y))
        if x < w - 1: q.append((x + 1, y))
        if y > 0: q.append((x, y - 1))
        if y < h - 1: q.append((x, y + 1))
    if holes:  # any enclosed patch of background bigger than a highlight
        for i0 in range(w * h):
            x0, y0 = i0 % w, i0 // w
            if seen[i0] or not px[x0, y0]:
                continue
            comp, q2 = [], deque([(x0, y0)])
            seen[i0] = 2
            while q2:
                x, y = q2.popleft(); comp.append(y * w + x)
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny]:
                        seen[ny * w + nx] = 2; q2.append((nx, ny))
            keep = len(comp) < w * h // 2000
            for j in comp:
                seen[j] = 3 if keep else 1
    alpha = Image.frombytes('L', (w, h), bytes(0 if s == 1 else 255 for s in seen))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))  # soft, halo-free edge
    out = im.convert('RGBA')
    out.putalpha(alpha)
    box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    return out.crop(box) if box else out


def compare(before, after, name):
    """Before and after side by side on the site's card colour."""
    H = 900
    def fit(im):
        im = im.copy(); im.thumbnail((H, H)); return im
    b, a = fit(before.convert('RGB')), fit(after)
    pad = 24
    cw = max(b.width, a.width) + 2 * pad
    sheet = Image.new('RGB', (cw * 2, H + 2 * pad), (244, 242, 239))
    sheet.paste(b, ((cw - b.width) // 2, (H + 2 * pad - b.height) // 2))
    sheet.paste(a, (cw + (cw - a.width) // 2, (H + 2 * pad - a.height) // 2), a)
    return sheet


def cmd_edit(args):
    data = items()
    os.makedirs(OUT, exist_ok=True)
    models = [args.model] if args.model else MODELS
    for iid in args.ids:
        it = data.get(iid) or sys.exit(f'{iid}: not in index.html')
        src = Image.open(os.path.join(IMG, f'{iid}.webp')).convert('RGBA')
        flat = Image.new('RGBA', src.size, (255, 255, 255, 255)); flat.alpha_composite(src)
        src = flat.convert('RGB')  # cutouts go to Gemini on white, not on black
        bg, bg_name = (WHITE, 'pure white') if args.bg == 'white' else (GREEN, 'flat chroma-key green') if args.bg == 'green' else (MAGENTA, 'flat magenta') if args.bg == 'magenta' else pick_background(it.get('c') or [])
        buf = io.BytesIO(); src.save(buf, 'PNG')
        prompt = PROMPT.format(name=it.get('n', 'garment').lower(), bg_name=bg_name, bg_hex='#%02X%02X%02X' % bg)
        if args.note:
            prompt += '\n- ' + args.note
        raw_path = os.path.join(OUT, f'{iid}.raw.png')
        if args.reuse and os.path.exists(raw_path):  # redo the cutout without a new Gemini call
            model, raw = 'saved', open(raw_path, 'rb').read()
        else:
            model, raw = call_gemini(buf.getvalue(), prompt, models)
            open(raw_path, 'wb').write(raw)
        raw_im = Image.open(io.BytesIO(raw))
        cut = knock_out(raw_im, bg, holes=args.holes) if bg == WHITE else chroma_out(raw_im, bg)
        cut.save(os.path.join(OUT, f'{iid}.webp'), 'WEBP', quality=90, method=6)
        compare(src, cut, it.get('n')).save(os.path.join(OUT, f'{iid}.compare.jpg'), quality=88)
        print(f'{iid} ({it.get("n")}): {model} -> {OUT}/{iid}.compare.jpg')


def cmd_apply(args):
    src = open(INDEX, encoding='utf-8').read()
    for iid in args.ids:
        new = os.path.join(OUT, f'{iid}.webp')
        os.path.exists(new) or sys.exit(f'{iid}: run edit first ({new} missing)')
        m = re.search(r'\{"id":"%s"[^{}]*\}' % iid, src)
        it = json.loads(m.group(0))
        it['p'], it['v'] = 0, int(it.get('v') or 2) + 1  # cutouts are contained, never cropped
        src = src[:m.start()] + json.dumps(it, ensure_ascii=False, separators=(',', ':')) + src[m.end():]
        shutil.copyfile(new, os.path.join(IMG, f'{iid}.webp'))
        print(f'{iid}: applied (v{it["v"]})')
    open(INDEX, 'w', encoding='utf-8').write(src)
    sw = open(SW, encoding='utf-8').read()
    sw = re.sub(r"wardrobe-v(\d+)", lambda m: f'wardrobe-v{int(m.group(1)) + 1}', sw, count=1)
    open(SW, 'w', encoding='utf-8').write(sw)


def cmd_list(_):
    for iid, it in items().items():
        if it.get('p') == 1:
            print(iid, it.get('n'), '/'.join(it.get('c') or []))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('edit'); e.add_argument('ids', nargs='+'); e.add_argument('--model'); e.add_argument('--note', help='extra instruction, e.g. "Remove the bralette worn underneath."'); e.add_argument('--bg', choices=['green', 'magenta', 'white']); e.add_argument('--reuse', action='store_true', help='reuse out/<id>.raw.png'); e.add_argument('--holes', action='store_true', help='white bg: also clear enclosed background, e.g. between straps'); e.set_defaults(f=cmd_edit)
    a = sub.add_parser('apply'); a.add_argument('ids', nargs='+'); a.set_defaults(f=cmd_apply)
    sub.add_parser('list').set_defaults(f=cmd_list)
    args = ap.parse_args(); args.f(args)
