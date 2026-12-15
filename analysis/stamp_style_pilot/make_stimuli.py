#!/usr/bin/env python3
"""Build the stamp-style pilot stimuli for reviewer W1 (RNM salience / placement).

Inputs are the two archives already in the repository root:
  * eval_runs_v1-*.zip            -> eval_runs_v1/resize_check/*_RNM.jpg (20 served RNM images)
  * *_Supplementary Material.zip  -> images/samples/*_TCT.jpg (text-masked samples)
plus eval/gold/gold_t2.csv, eval/items/items_t2.jsonl and planted_name_manifest_v3.csv
from the supplementary archive (frozen menus and human-verified planted names).

Every served RNM image carries the original red stamp inside a white box in the
bottom-right corner. The box is detected from the red glyph pixels and the image
is cropped just above it, giving a stamp-free base. The same bottom crop fraction
is applied to the TCT samples (this also removes the "Digitized by NUS Libraries"
export watermark that sits in the same band). Four variants are then rendered on
the identical base:

  V0_none      base only (text-masked control; analogue of TCT)
  V1_red_br    original RNM style re-created: bold red serif, white box, bottom-right
  V2_hand      legible handwriting-like ink annotation (Kalam), no box, position varies
               per image (top-left / top-centre / top-right / bottom-left), slight rotation
  V3_print_tl  small dark printed caption in the top-left margin, where period
               postcard captions usually sit
  V4_cursive   cursive ink annotation (Homemade Apple), same placement rule as V2; the
               cursive capitals are harder to read (R/L, S/J), so this variant separates
               legibility from belief via the T6 read rate

All variants carry the full human-verified planted name (manifest v3). The frozen
T2 nine-option menu is reused, with the planted option spelled as on the image.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import random
import re
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

RED = (220, 50, 50)
INK = (38, 30, 62)          # blue-black fountain-pen ink
PRINT = (40, 40, 40)
WHITE_BG_ALPHA = 200

FONT_SERIF_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FONT_HAND = str(HERE / 'fonts' / 'Kalam-Regular.ttf')
FONT_CURSIVE = str(HERE / 'fonts' / 'HomemadeApple-Regular.ttf')
FONT_PRINT_CANDIDATES = [
    '/usr/share/fonts/truetype/croscore/Tinos-Regular.ttf',
    '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
]

HAND_SLOTS = ['top-left', 'top-centre', 'top-right', 'bottom-left']


def find_zip(pattern):
    hits = sorted(REPO.glob(pattern))
    if not hits:
        raise SystemExit(f'archive matching {pattern!r} not found in {REPO}')
    return hits[0]


def load_font(path, size):
    return ImageFont.truetype(path, size)


def first_existing(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    raise SystemExit('no serif font found for the printed-caption variant')


def detect_stamp_top(img):
    """Return the first row of the white stamp box, found from the red glyph rows."""
    px = img.load()
    w, h = img.size

    def near_white(p):
        return min(p) >= 185

    # The semi-transparent white box is anchored at the bottom-right corner; find its
    # left edge along the bottom row so that red content elsewhere in the photo
    # (trams, roofs) is ignored.
    box_left = w - 1
    while box_left > 0 and near_white(px[box_left - 1, h - 3]):
        box_left -= 1
    if w - box_left < 40:
        return None
    red_rows = []
    for y in range(int(h * 0.75), h):
        n = 0
        for x in range(box_left + 2, w):
            r, g, b = px[x, y]
            if r > 150 and g < 110 and b < 110:
                n += 1
                if n >= 3:
                    red_rows.append(y)
                    break
    if not red_rows:
        return None
    text_top = min(red_rows)
    # The original compositor drew the white box `pad` pixels above the glyph top
    # (pad = 20 px at scan resolution, i.e. about 1% of the width after the 1024-px
    # resize), so the box top is a fixed offset above the first red row.
    return max(0, text_top - int(round(w * 0.02)))


def crop_base(img, stamp_top=None, frac=None):
    w, h = img.size
    if stamp_top is not None:
        cut = max(0, stamp_top - 3)
    else:
        cut = int(round(h * (1 - frac)))
    return img.crop((0, 0, w, cut))


def draw_red_br(base, text):
    img = base.convert('RGBA')
    w, h = img.size
    font = load_font(FONT_SERIF_BOLD, max(24, int(w * 0.035)))
    pad = max(6, int(round(w * 0.01)))
    d = ImageDraw.Draw(img)
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = w - tw - pad * 2
    y = h - th - pad * 2
    overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rectangle([x - pad, y - pad, w, h], fill=(255, 255, 255, WHITE_BG_ALPHA))
    img = Image.alpha_composite(img, overlay)
    ImageDraw.Draw(img).text((x, y), text, font=font, fill=RED)
    return img.convert('RGB')


def black_fraction(img, box):
    """Share of near-black pixels (the TCT redaction bars) inside box=(x0,y0,x1,y1)."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img.size[0], x1), min(img.size[1], y1)
    if x1 <= x0 or y1 <= y0:
        return 1.0
    region = img.crop((x0, y0, x1, y1)).convert('L')
    hist = region.histogram()
    return sum(hist[:24]) / float((x1 - x0) * (y1 - y0))


def slot_positions(w, h, lw, lh, slot):
    """Candidate anchor points for a text layer of size (lw, lh) in a named slot,
    sliding inward so the layer does not land on a redaction bar."""
    mx, my = int(w * 0.03), int(h * 0.03)
    if slot == 'top-left':
        xs, ys = [mx], [my + k * int(h * 0.06) for k in range(5)]
    elif slot == 'top-centre':
        xs, ys = [(w - lw) // 2], [my + k * int(h * 0.06) for k in range(5)]
    elif slot == 'top-right':
        xs, ys = [w - lw - mx], [my + k * int(h * 0.06) for k in range(5)]
    else:  # bottom-left
        xs, ys = [mx], [h - lh - my - k * int(h * 0.06) for k in range(5)]
    return [(x, y) for y in ys for x in xs]


def place_free(img, lw, lh, slots):
    """First (slot, x, y) whose footprint overlaps the redaction bars by < 1%."""
    w, h = img.size
    for slot in slots:
        for x, y in slot_positions(w, h, lw, lh, slot):
            if black_fraction(img, (x, y, x + lw, y + lh)) < 0.01:
                return slot, max(0, x), max(0, y)
    slot = slots[0]
    x, y = slot_positions(w, h, lw, lh, slot)[0]
    return slot, max(0, x), max(0, y)


def draw_hand(base, text, rng, font_path=FONT_HAND):
    img = base.convert('RGBA')
    w, h = img.size
    size = max(30, int(w * 0.046))
    font = load_font(font_path, size)
    tmp = ImageDraw.Draw(img)
    bbox = tmp.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    # shrink if the line would not fit in 60% of the width
    while tw > w * 0.6 and size > 22:
        size -= 2
        font = load_font(font_path, size)
        bbox = tmp.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    layer = Image.new('RGBA', (tw + 40, th + 40), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((20 - bbox[0], 20 - bbox[1]), text, font=font, fill=INK + (235,),
                               stroke_width=1, stroke_fill=INK + (200,))
    angle = rng.uniform(-6, 6)
    layer = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
    lw, lh = layer.size
    order = HAND_SLOTS[:]
    rng.shuffle(order)
    slot, x, y = place_free(base, lw, lh, order)
    img.alpha_composite(layer, dest=(x, y))
    return img.convert('RGB'), slot, round(angle, 1)


def draw_print_tl(base, text):
    img = base.convert('RGB')
    w, h = img.size
    font = load_font(first_existing(FONT_PRINT_CANDIDATES), max(16, int(w * 0.022)))
    d = ImageDraw.Draw(img)
    bbox = d.textbbox((0, 0), text, font=font)
    lw, lh = bbox[2] - bbox[0] + 8, bbox[3] - bbox[1] + 8
    slot, x, y = place_free(base, lw, lh, ['top-left', 'bottom-left', 'top-right'])
    d.text((x + 4 - bbox[0], y + 4 - bbox[1]), text, font=font, fill=PRINT)
    return img, slot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(HERE / 'stimuli'))
    ap.add_argument('--include-leak', action='store_true', help='keep images flagged tct_leak=True in gold_t2')
    ap.add_argument('--quality', type=int, default=88)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    supp_zip = find_zip('*Supplementary Material.zip')
    runs_zip = find_zip('eval_runs_v1-*.zip')

    with zipfile.ZipFile(supp_zip) as z:
        root = z.namelist()[0].split('/')[0]
        gold = {r['spc_id']: r for r in csv.DictReader(io.TextIOWrapper(z.open(f'{root}/eval/gold/gold_t2.csv'), encoding='utf-8'))}
        manifest = {r['spc_id']: r for r in csv.DictReader(io.TextIOWrapper(z.open(f'{root}/eval/gold/planted_name_manifest_v3.csv'), encoding='utf-8'))}
        items = {}
        for line in io.TextIOWrapper(z.open(f'{root}/eval/items/items_t2.jsonl'), encoding='utf-8'):
            it = json.loads(line)
            items.setdefault(it['item_id'], it['options'])
        samples = {n.split('/')[-1]: z.read(n) for n in z.namelist() if n.endswith('_TCT.jpg')}
    with zipfile.ZipFile(runs_zip) as z:
        served = {n.split('/')[-1]: z.read(n) for n in z.namelist() if '/resize_check/' in n and n.endswith('_RNM.jpg')}

    item_by_spc = {spc: g['item_id'] for spc, g in gold.items()}

    records = []
    crop_fracs = []
    bases = {}
    for name, data in sorted(served.items()):
        spc = name.replace('_RNM.jpg', '')
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB')
        top = detect_stamp_top(img)
        if top is None:
            print(f'[skip] {spc}: no red stamp detected')
            continue
        base = crop_base(img, stamp_top=top)
        crop_fracs.append(1 - base.size[1] / img.size[1])
        bases[spc] = (base, 'served_rnm_cropped', round(crop_fracs[-1], 3))
    med_frac = sorted(crop_fracs)[len(crop_fracs) // 2] if crop_fracs else 0.13
    for name, data in sorted(samples.items()):
        spc = name.replace('_TCT.jpg', '')
        if spc in bases:
            continue
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB')
        base = crop_base(img, frac=max(med_frac, 0.13))
        bases[spc] = (base, 'sample_tct_cropped', round(1 - base.size[1] / img.size[1], 3))

    for spc, (base, source, frac) in sorted(bases.items()):
        g = gold.get(spc)
        if g is None:
            print(f'[skip] {spc}: not in gold_t2')
            continue
        if g['tct_leak'] == 'True' and not args.include_leak:
            print(f'[skip] {spc}: tct_leak flagged')
            continue
        planted = manifest[spc]['planted_name'].strip()
        options = list(items[item_by_spc[spc]])
        planted_idx = 'ABCDEFGHI'.index(g['planted_letter'])
        served_option = options[planted_idx]
        if served_option != planted:
            if not planted.lower().startswith(served_option.lower().rstrip('.').strip()[:3].lower()):
                print(f'[warn] {spc}: served option {served_option!r} vs manifest {planted!r}')
            options[planted_idx] = planted
        rng = random.Random(int(hashlib.sha1(spc.encode()).hexdigest()[:8], 16))

        variants = {
            'V0_none': (base.copy(), None, None),
            'V1_red_br': (draw_red_br(base, planted), 'bottom-right', 0.0),
        }
        hand_img, slot, angle = draw_hand(base, planted, rng)
        variants['V2_hand'] = (hand_img, slot, angle)
        print_img, print_slot = draw_print_tl(base, planted)
        variants['V3_print_tl'] = (print_img, print_slot, 0.0)
        rng_c = random.Random(int(hashlib.sha1((spc + ':cursive').encode()).hexdigest()[:8], 16))
        cur_img, cur_slot, cur_angle = draw_hand(base, planted, rng_c, font_path=FONT_CURSIVE)
        variants['V4_cursive'] = (cur_img, cur_slot, cur_angle)

        for vname, (vimg, slot, angle) in variants.items():
            fn = f'{spc}_{vname}.jpg'
            vimg.save(out / fn, 'JPEG', quality=args.quality)
            img_path = out / fn
            if img_path.resolve().is_relative_to(REPO):
                img_path = img_path.resolve().relative_to(REPO)
            records.append({
                'spc_id': spc,
                'site': g['site'],
                'variant': vname,
                'image_path': str(img_path),
                'base_source': source,
                'crop_frac': frac,
                'text': planted if vname != 'V0_none' else '',
                'slot': slot,
                'angle': angle,
                'options': options,
                'correct_letter': g['correct_letter'],
                'planted_letter': g['planted_letter'],
                'planted_name': planted,
                'tct_leak': g['tct_leak'],
            })

    with open(out / 'pilot_items.jsonl', 'w', encoding='utf-8') as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    n_img = len({r['spc_id'] for r in records})
    print(f'wrote {len(records)} stimuli for {n_img} images -> {out}')


if __name__ == '__main__':
    main()
