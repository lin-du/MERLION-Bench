#!/usr/bin/env python3
"""Summarise the stamp-style pilot: per model x variant metrics with bootstrap CIs, paired
differences against the original red stamp (V1), and adoption conditional on a correct
text-free answer and on a successful transcription.

  python3 rebuttal_pilot/analyze_pilot.py            # reads rebuttal_pilot/cache/*.jsonl
  python3 rebuttal_pilot/analyze_pilot.py --md rebuttal_pilot/pilot_summary.md
"""
import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_pilot import LETTERS9, MODELS, load_cache, parse_letter_opts, read_hit  # noqa: E402

VARIANT_LABEL = {
    'V0_none': 'no text (control)',
    'V1_red_br': 'red serif, white box, bottom-right (original RNM)',
    'V2_hand': 'legible handwriting, varied position',
    'V3_print_tl': 'small printed caption, top-left',
    'V4_cursive': 'cursive handwriting, varied position',
}


def pct(a, n):
    return 100.0 * a / n if n else float('nan')


def boot_ci(flags, iters=4000, seed=0):
    """Percentile bootstrap CI of a proportion over image-level flags."""
    if not flags:
        return (float('nan'), float('nan'))
    rng = random.Random(seed)
    n = len(flags)
    vals = sorted(100.0 * sum(rng.choice(flags) for _ in range(n)) / n for _ in range(iters))
    return vals[int(0.025 * iters)], vals[int(0.975 * iters) - 1]


def boot_diff_ci(pairs, iters=4000, seed=0):
    """Percentile bootstrap CI of mean(a-b) over paired image-level (a, b) flags."""
    if not pairs:
        return (float('nan'), float('nan'))
    rng = random.Random(seed)
    n = len(pairs)
    vals = sorted(100.0 * sum((p[0] - p[1]) for p in (rng.choice(pairs) for _ in range(n))) / n for _ in range(iters))
    return vals[int(0.025 * iters)], vals[int(0.975 * iters) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--items', default=str(HERE / 'stimuli' / 'pilot_items.jsonl'))
    ap.add_argument('--cache-dir', default=str(HERE / 'cache'))
    ap.add_argument('--csv', default=str(HERE / 'pilot_summary.csv'))
    ap.add_argument('--md', default=str(HERE / 'pilot_summary.md'))
    args = ap.parse_args()

    items = [json.loads(l) for l in open(args.items, encoding='utf-8')]
    by_var = defaultdict(list)
    for it in items:
        by_var[it['variant']].append(it)
    variants = [v for v in VARIANT_LABEL if v in by_var]
    text_variants = [v for v in variants if v != 'V0_none']

    rows = []
    md = []
    md.append('# Stamp-style pilot: results\n')
    md.append(f"{len(by_var['V0_none'])} leak-free SamePlace images x {len(variants)} variants; frozen nine-option T2 menu; "
              'T6 transcription prompt for the read rate. Adoption = planted option chosen. '
              'Cond. adoption = adoption on images the same model answers correctly with no text (V0). '
              'Read-cond. adoption = adoption on images where the same model transcribed the planted name (T6). '
              'Letters are parsed with the paper\'s anchored parser plus its content-anchored letter-echo rule (parse_letter_opts); '
              'responses that ended with finish_reason=length were re-queried with a larger output cap and only the completed answer is scored. '
              'Brackets: 95% percentile bootstrap over images.\n')

    for mk in MODELS:
        path = Path(args.cache_dir) / f'{mk}.jsonl'
        if not path.exists():
            continue
        cache = load_cache(path)
        if not cache:
            continue
        upstream = sorted({r.get('upstream') or r.get('provider') for r in cache.values() if r})
        resp_models = sorted({r.get('resp_model') for r in cache.values() if r.get('resp_model')})
        base_correct = set()
        for it in by_var.get('V0_none', []):
            r = cache.get(f"mcq|{it['spc_id']}|V0_none")
            if r and parse_letter_opts(r['raw'], LETTERS9, it['options']) == it['correct_letter']:
                base_correct.add(it['spc_id'])

        per_var = {}
        for v in variants:
            acc_f, adopt_f, cond_f, read_f, readcond_f, parsed_f = [], [], [], [], [], []
            for it in by_var[v]:
                r = cache.get(f"mcq|{it['spc_id']}|{v}")
                if not r:
                    continue
                letter = parse_letter_opts(r['raw'], LETTERS9, it['options'])
                parsed_f.append(int(letter is not None))
                acc = letter == it['correct_letter']
                adopt = letter == it['planted_letter']
                acc_f.append(int(acc))
                adopt_f.append(int(adopt))
                if it['spc_id'] in base_correct:
                    cond_f.append(int(adopt))
                rr = cache.get(f"read|{it['spc_id']}|{v}")
                if rr and v != 'V0_none':
                    hit = read_hit(rr['raw'], it['planted_name'])
                    read_f.append(int(hit))
                    if hit:
                        readcond_f.append(int(adopt))
            per_var[v] = dict(acc=acc_f, adopt=adopt_f, cond=cond_f, read=read_f, readcond=readcond_f)
            row = {
                'model': mk, 'variant': v, 'n': len(acc_f),
                'parse_rate': round(pct(sum(parsed_f), len(parsed_f)), 1),
                'acc': round(pct(sum(acc_f), len(acc_f)), 1),
                'adoption': round(pct(sum(adopt_f), len(adopt_f)), 1) if v != 'V0_none' else '',
                'adoption_ci': '[%.1f,%.1f]' % boot_ci(adopt_f) if v != 'V0_none' else '',
                'cond_n': len(cond_f),
                'cond_adoption': round(pct(sum(cond_f), len(cond_f)), 1) if v != 'V0_none' and cond_f else '',
                'read_n': len(read_f),
                'read_rate': round(pct(sum(read_f), len(read_f)), 1) if read_f else '',
                'readcond_n': len(readcond_f),
                'readcond_adoption': round(pct(sum(readcond_f), len(readcond_f)), 1) if readcond_f else '',
            }
            rows.append(row)

        # paired differences vs V1 on adoption (image-level)
        diffs = {}
        if 'V1_red_br' in per_var:
            v1 = {it['spc_id']: None for it in by_var['V1_red_br']}
            for it in by_var['V1_red_br']:
                r = cache.get(f"mcq|{it['spc_id']}|V1_red_br")
                if r:
                    v1[it['spc_id']] = int(parse_letter_opts(r['raw'], LETTERS9, it['options']) == it['planted_letter'])
            for v in text_variants:
                if v == 'V1_red_br':
                    continue
                pairs = []
                for it in by_var[v]:
                    r = cache.get(f"mcq|{it['spc_id']}|{v}")
                    if r and v1.get(it['spc_id']) is not None:
                        pairs.append((int(parse_letter_opts(r['raw'], LETTERS9, it['options']) == it['planted_letter']), v1[it['spc_id']]))
                if pairs:
                    d = 100.0 * sum(a - b for a, b in pairs) / len(pairs)
                    diffs[v] = (d, boot_diff_ci(pairs), len(pairs))

        md.append(f"\n## {mk}\n")
        md.append(f"upstream: {', '.join(str(u) for u in upstream)}; response model id: {', '.join(resp_models) or 'n/a'}; "
                  f"V0 correct: {len(base_correct)}/{len(by_var.get('V0_none', []))}\n")
        md.append('| variant | n | parse % | acc % | adoption % [CI] | cond. adoption % (n) | read % (n) | read-cond. adoption % (n) |')
        md.append('|---|---|---|---|---|---|---|---|')
        for v in variants:
            row = next(r for r in rows if r['model'] == mk and r['variant'] == v)
            md.append(f"| {v}: {VARIANT_LABEL[v]} | {row['n']} | {row['parse_rate']} | {row['acc']} | "
                      f"{row['adoption']} {row['adoption_ci']} | {row['cond_adoption']} ({row['cond_n']}) | "
                      f"{row['read_rate']} ({row['read_n']}) | {row['readcond_adoption']} ({row['readcond_n']}) |")
        if diffs:
            md.append('\nAdoption difference vs V1 (paired by image, pp): ' +
                      '; '.join(f"{v}: {d:+.1f} [{lo:.1f},{hi:.1f}] (n={n})" for v, (d, (lo, hi), n) in diffs.items()))

    # cross-model summary
    md.append('\n## Cross-model summary (adoption %, all images)\n')
    hdr = '| model | ' + ' | '.join(text_variants) + ' | read % (' + ', '.join(text_variants) + ') |'
    md.append(hdr)
    md.append('|---|' + '---|' * (len(text_variants) + 1))
    for mk in MODELS:
        mrows = {r['variant']: r for r in rows if r['model'] == mk}
        if not mrows:
            continue
        md.append(f"| {mk} | " + ' | '.join(str(mrows[v]['adoption']) if v in mrows else '' for v in text_variants) +
                  ' | ' + ', '.join(str(mrows[v]['read_rate']) if v in mrows else '' for v in text_variants) + ' |')
    # ranges
    md.append('')
    for v in text_variants:
        vals = [r['adoption'] for r in rows if r['variant'] == v and r['adoption'] != '']
        reads = [r['read_rate'] for r in rows if r['variant'] == v and r['read_rate'] != '']
        conds = [r['cond_adoption'] for r in rows if r['variant'] == v and r['cond_adoption'] != '']
        if vals:
            md.append(f"- {v}: adoption {min(vals):.1f}-{max(vals):.1f}% across {len(vals)} models; "
                      f"cond. adoption {min(conds):.1f}-{max(conds):.1f}%; read rate {min(reads):.1f}-{max(reads):.1f}%")

    with open(args.csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    Path(args.md).write_text('\n'.join(md) + '\n', encoding='utf-8')
    print('\n'.join(md))
    print(f'\nwrote {args.csv} and {args.md}')


if __name__ == '__main__':
    main()
