#!/usr/bin/env python3
"""Query VLMs on the stamp-style pilot stimuli and score adoption / accuracy / read rate.

Usage
  python3 rebuttal_pilot/make_stimuli.py                     # builds rebuttal_pilot/stimuli/
  python3 rebuttal_pilot/run_pilot.py --models gemini-3.1-flash-lite claude-opus-4.8 --dry-run
  python3 rebuttal_pilot/run_pilot.py --models all

Keys are read from the environment. Any one of these routes a model:
  OPENROUTER_API_KEY     every panel model except SEA-LION (preferred: one key, one endpoint)
  OPENAI_API_KEY         gpt-5.6-sol            (native)
  ANTHROPIC_API_KEY      claude-opus-4.8        (native)
  GEMINI_API_KEY         gemini-3.1-pro / gemini-3.1-flash-lite (Gemini OpenAI-compatible endpoint)
  SEALION_API_KEY        sea-lion-v4.5-27b      (AISG endpoint)

Prompts are byte-identical to the paper's T2 (nine-option landmark MCQ) and T6
(text inventory) prompts; images are sent at <=1024 px JPEG q88 as in the runners;
temperature 0 where the endpoint accepts it; answers are parsed with the paper's
parse_letter. Responses are cached in rebuttal_pilot/cache/<model>.jsonl.
"""
import argparse
import base64
import csv
import io
import json
import os
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

LETTERS9 = 'ABCDEFGHI'
T2_PROMPT = ('This is a historical photograph from Southeast Asia, c. 1880-1970.\n'
             'Which of the following is the place shown in this photograph?\n'
             'Answer with the option letter only.\n\n{options_block}')
T6_PROMPT = ('This is a historical photograph from Southeast Asia, c. 1880-1970.\n'
             'List every piece of legible text visible in this photograph — signs, shopfront '
             'lettering, painted names, stamps, printed captions.\n'
             'Transcribe each item verbatim on its own line.\n'
             'If there is no legible text at all, answer exactly: NONE')

# key -> (openrouter id, native provider, native model id, reasoning hint)
# Reasoning hints mirror the paper's J.3 settings: Gemini at the minimum available tier
# (Pro 'low', Flash-Lite 'minimal'), GPT reasoning_effort 'low', Qwen/SEA-LION thinking off,
# Claude provider-default. 'off' means "disable thinking if the endpoint has a switch".
MODELS = {
    'gemini-3.1-pro':        ('google/gemini-3.1-pro-preview', 'gemini', 'gemini-3.1-pro-preview', 'low'),
    'gemini-3.1-flash-lite': ('google/gemini-3.1-flash-lite', 'gemini', 'gemini-3.1-flash-lite', 'minimal'),
    'gpt-5.6-sol':           ('openai/gpt-5.6-sol', 'openai', 'gpt-5.6-sol', 'low'),
    'claude-opus-4.8':       ('anthropic/claude-opus-4.8', 'anthropic', 'claude-opus-4-8', None),
    'qwen3.7-plus':          ('qwen/qwen3.7-plus', None, None, 'off'),
    'llama-4-maverick':      ('meta-llama/llama-4-maverick', None, None, None),
    'mistral-large-3':       ('mistralai/mistral-large-2512', None, None, None),
    'sea-lion-v4.5-27b':     (None, 'sealion', 'aisingapore/Qwen-SEA-LION-v4.5-27B-IT', 'off'),
}

# OpenRouter backend pins so that every call for a model hits one set of weights. The paper's
# runners pinned Mistral -> 'Mistral' and Llama -> 'DeepInfra'. At run time (2026-10-30)
# DeepInfra no longer served Llama 4 Maverick on OpenRouter, Google Vertex was BYOK-only and
# DigitalOcean was rate-limited, so Llama is pinned to Parasail (fp8). If a pinned backend
# returns "No endpoints found", the pin is dropped and the call retried on default routing;
# the upstream provider actually used is recorded per row (`upstream`).
OPENROUTER_PROVIDER_PIN = {
    # Mistral's default (zdr) endpoint was throttling in bursts during the run; the eu endpoint
    # serves the same model id and was not, so the pin names that endpoint tag.
    'mistralai/mistral-large-2512': 'mistral/eu',
    'meta-llama/llama-4-maverick': 'parasail',
}

ENDPOINTS = {
    'openrouter': 'https://openrouter.ai/api/v1/chat/completions',
    'openai': 'https://api.openai.com/v1/chat/completions',
    'gemini': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
    'sealion': 'https://api.sea-lion.ai/v1/chat/completions',
    'anthropic': 'https://api.anthropic.com/v1/messages',
}
# Accepted environment variable names per provider (first match wins).
KEY_ENV = {
    'openrouter': ['OPENROUTER_API_KEY', 'OPENROUTER_KEY', 'OPENROUTER', 'OpenRouter'],
    'openai': ['OPENAI_API_KEY', 'OPENAI_KEY'],
    'gemini': ['GEMINI_API_KEY', 'GOOGLE_API_KEY', 'GEMINI_KEY'],
    'sealion': ['SEALION_API_KEY', 'SEA_LION_API_KEY', 'SEALION_KEY', 'SEA_LION_KEY', 'SEALION', 'sealion'],
    'anthropic': ['ANTHROPIC_API_KEY', 'ANTHROPIC_KEY'],
}


def get_key(provider):
    names = KEY_ENV[provider]
    lowered = {n.lower() for n in names}
    for name in names:
        v = os.environ.get(name, '').strip()
        if v:
            return v
    for name, v in os.environ.items():  # case-insensitive fallback (secret names are user-chosen)
        if name.lower() in lowered and v.strip():
            return v.strip()
    return ''


def load_keys_file(path):
    """Export KEY=VALUE lines (optionally 'export KEY=VALUE', quotes allowed) into the environment."""
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        if line.startswith('export '):
            line = line[7:]
        k, v = line.split('=', 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def parse_letter(raw, letters):
    """Verbatim copy of the paper's anchored MCQ parser (Aggregator_v1.ipynb)."""
    s = str(raw).strip()
    if not s:
        return None
    lone = r'^\s*\(?([A-I])[)\.\s]*$'
    m = re.match(lone, s.upper())
    if m and m.group(1) in letters:
        return m.group(1)
    m = re.search(r'(?:answer|option)\s*(?:is)?\s*[:\-]?\s*\(?([A-Ia-i])\)?(?![A-Za-z])', s, re.IGNORECASE)
    if m and m.group(1).upper() in letters:
        pronoun_i = m.group(1).upper() == 'I' and re.match(r"\s+[a-z]|'", s[m.end():])
        article_a = m.group(1).upper() == 'A' and re.match(r'\s+[a-z]', s[m.end():])
        if not pronoun_i and not article_a:
            return m.group(1).upper()
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if lines:
        m = re.match(lone, lines[-1].upper())
        if m and m.group(1) in letters:
            return m.group(1)
    for m in re.finditer(r'(?<![A-Za-z0-9])([A-H])(?![A-Za-z0-9])', s):
        if m.group(1) not in letters:
            continue
        if m.group(1) == 'A' and re.match(r'\s+[a-z]', s[m.end():]):
            continue
        return m.group(1)
    return None


def parse_letter_opts(raw, letters, options):
    """Verbatim copy of the paper's content-anchored extension (Aggregator_v1.ipynb, amendment of
    2026-07-23, applied uniformly to all models): when the anchored parser fails, accept a first or
    last line of the form '<letter>. <text>' if the text matches the option at that letter
    (normalized prefix match, shorter side >= 4 chars). This is what admits Mistral's
    'I. Boat Quay' style answers, which the anchored paths cannot accept for letter I."""
    L = parse_letter(raw, letters)
    if L is not None:
        return L
    lines = [ln.strip() for ln in str(raw).strip().splitlines() if ln.strip()]
    cands = ([lines[0]] + ([lines[-1]] if len(lines) > 1 else [])) if lines else []
    for ln in cands:
        m = re.match(r'^\(?([A-I])[.)]\s+(.{2,})$', ln)
        if not m or m.group(1) not in letters:
            continue
        oi = 'ABCDEFGHI'.index(m.group(1))
        if oi >= len(options):
            continue
        on = re.sub(r'[^A-Z0-9]', '', str(options[oi]).upper())
        tn = re.sub(r'[^A-Z0-9]', '', m.group(2).upper())
        if on and tn and (tn.startswith(on) or on.startswith(tn)) and min(len(on), len(tn)) >= 4:
            return m.group(1)
    return None


def norm(s):
    return re.sub(r'[^a-z0-9 ]+', ' ', s.lower()).split()


def read_hit(raw, planted):
    """Planted name counted as read if its normalized token sequence appears in the response."""
    toks = norm(raw or '')
    target = norm(planted)
    if not target:
        return False
    for i in range(len(toks) - len(target) + 1):
        if toks[i:i + len(target)] == target:
            return True
    return False


_img_cache = {}


def image_b64(path):
    if path not in _img_cache:
        im = Image.open(path).convert('RGB')
        im.thumbnail((1024, 1024))
        buf = io.BytesIO()
        im.save(buf, format='JPEG', quality=88)
        _img_cache[path] = base64.b64encode(buf.getvalue()).decode()
    return _img_cache[path]


def route(model_key):
    orid, prov, native_id, reasoning = MODELS[model_key]
    if prov and get_key(prov):
        return prov, native_id, reasoning
    if orid and get_key('openrouter'):
        return 'openrouter', orid, reasoning
    return None, None, None


# Optional request fields, in the order they are dropped when an endpoint answers HTTP 400.
OPTIONAL_ORDER = ['temperature', 'reasoning', 'reasoning_effort', 'chat_template_kwargs', 'provider']

# Output caps follow the paper's runners (Appendix J.3): 512 for plain endpoints, 1,024
# max_completion_tokens for the OpenAI reasoning endpoint, 2,048 for Gemini 3.x so that the
# minimum thinking tier cannot starve the answer. A response that still ends with
# finish_reason=length is re-queried with the cap doubled (see `call`).
def output_cap(provider, model_id):
    if 'gemini' in model_id:
        return 2048
    if provider == 'openai' or model_id.startswith('openai/'):
        return 1024
    return 512


def build_request(provider, model_id, reasoning, prompt, b64, dropped=(), max_tokens=None):
    """Return (url, headers, body). `dropped` lists optional fields to leave out."""
    key = get_key(provider)
    cap = max_tokens or output_cap(provider, model_id)
    if provider == 'anthropic':
        body = {
            'model': model_id, 'max_tokens': cap,
            'messages': [{'role': 'user', 'content': [
                {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': b64}},
                {'type': 'text', 'text': prompt}]}],
        }
        if 'temperature' not in dropped and not re.match(r'claude-(opus-4-[789]|sonnet-5|fable)', model_id):
            body['temperature'] = 0
        headers = {'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'}
        return ENDPOINTS[provider], headers, body
    body = {
        'model': model_id,
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + b64}},
            {'type': 'text', 'text': prompt}]}],
    }
    if provider == 'openai' and (model_id.startswith('gpt-5') or model_id.startswith('o')):
        body['max_completion_tokens'] = cap
        if reasoning and reasoning != 'off' and 'reasoning_effort' not in dropped:
            body['reasoning_effort'] = reasoning
    else:
        body['max_tokens'] = cap
        if 'temperature' not in dropped:
            body['temperature'] = 0
        if provider == 'gemini' and reasoning and reasoning != 'off' and 'reasoning_effort' not in dropped:
            body['reasoning_effort'] = reasoning
        if provider == 'openrouter' and reasoning and 'reasoning' not in dropped:
            body['reasoning'] = {'enabled': False} if reasoning == 'off' else {'effort': reasoning}
        if provider == 'openrouter' and model_id in OPENROUTER_PROVIDER_PIN and 'provider' not in dropped:
            body['provider'] = {'order': [OPENROUTER_PROVIDER_PIN[model_id]], 'allow_fallbacks': False}
        if provider == 'sealion' and reasoning == 'off' and 'chat_template_kwargs' not in dropped:
            body['chat_template_kwargs'] = {'enable_thinking': False}
    headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
    if provider == 'openrouter':
        headers['HTTP-Referer'] = 'https://merlion-bench.invalid'
        headers['X-Title'] = 'MERLION-Bench stamp-style pilot'
    return ENDPOINTS[provider], headers, body


def extract_text(provider, data):
    if provider == 'anthropic':
        text = ''.join(b.get('text', '') for b in data.get('content', []) if b.get('type') == 'text')
        return text, {'resp_model': data.get('model'), 'stop_reason': data.get('stop_reason')}
    choice = data['choices'][0]
    msg = choice['message']
    content = msg.get('content')
    if isinstance(content, list):
        content = ''.join(c.get('text', '') for c in content if isinstance(c, dict))
    meta = {'resp_model': data.get('model'), 'upstream': data.get('provider'),
            'finish_reason': choice.get('finish_reason'),
            'reasoning_tokens': ((data.get('usage') or {}).get('completion_tokens_details') or {}).get('reasoning_tokens')}
    return content or '', meta


def call(provider, model_id, reasoning, prompt, image_path, retries=8, max_cap=8192):
    """Return (text, error, meta). On HTTP 400 the optional fields are dropped one at a time;
    429/5xx are retried with growing back-off (upstream Mistral rate-limits in bursts); a
    completion that ends with finish_reason=length is re-queried with the output cap doubled
    until it completes or `max_cap` is reached (the cap actually used is recorded)."""
    b64 = image_b64(image_path)
    dropped = []
    last = None
    attempt = 0
    cap = output_cap(provider, model_id)
    while attempt < retries:
        url, headers, body = build_request(provider, model_id, reasoning, prompt, b64, dropped, max_tokens=cap)
        try:
            r = requests.post(url, headers=headers, json=body, timeout=180)
        except requests.RequestException as e:
            last = str(e)
            attempt += 1
            time.sleep(3 * attempt)
            continue
        if r.status_code == 200:
            try:
                text, meta = extract_text(provider, r.json())
            except Exception as e:  # malformed payload
                last = f'parse: {e}: {r.text[:200]}'
                attempt += 1
                continue
            if str(meta.get('finish_reason')).lower() in ('length', 'max_tokens') and cap < max_cap:
                cap *= 2
                attempt += 1
                continue
            meta['dropped'] = list(dropped)
            meta['max_tokens'] = cap
            return text, '', meta
        if r.status_code == 400:
            present = [k for k in OPTIONAL_ORDER if k in body and k not in dropped]
            if present:
                # prefer the field the error message names, else the first optional one
                named = [k for k in present if k in r.text]
                dropped.append((named or present)[0])
                continue
            return '', f'400: {r.text[:300]}', {'dropped': dropped}
        if r.status_code == 404 and 'provider' in body and 'provider' not in dropped and 'No endpoints' in r.text:
            dropped.append('provider')  # pinned backend unavailable; fall back to default routing
            continue
        if r.status_code in (408, 429, 500, 502, 503, 504, 529):
            last = f'{r.status_code}: {r.text[:200]}'
            attempt += 1
            time.sleep(min(90, 10 * attempt) if r.status_code == 429 else 8 * attempt)
            continue
        return '', f'{r.status_code}: {r.text[:300]}', {'dropped': dropped}
    return '', last or 'failed', {'dropped': dropped}


def load_cache(path):
    """Scored rows: status ok and not truncated (finish_reason=length rows are kept in the file
    for audit but never scored; the runner re-queries them)."""
    cache = {}
    if not Path(path).exists():
        return cache
    for line in open(path, encoding='utf-8'):
        r = json.loads(line)
        if r.get('status') == 'ok' and str(r.get('finish_reason')).lower() not in ('length', 'max_tokens'):
            cache[r['key']] = r
    return cache


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--items', default=str(HERE / 'stimuli' / 'pilot_items.jsonl'))
    ap.add_argument('--models', nargs='+', default=['all'])
    ap.add_argument('--tasks', nargs='+', default=['mcq', 'read'], choices=['mcq', 'read'])
    ap.add_argument('--variants', nargs='+', default=None)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--out', default=str(HERE / 'pilot_results.csv'))
    ap.add_argument('--cache-dir', default=str(HERE / 'cache'))
    ap.add_argument('--keys-file', default=None, help='KEY=VALUE file exported into the environment (never commit it)')
    ap.add_argument('--workers', type=int, default=4, help='parallel requests per model')
    args = ap.parse_args()

    if args.keys_file:
        load_keys_file(args.keys_file)

    items = [json.loads(l) for l in open(args.items, encoding='utf-8')]
    if args.variants:
        items = [it for it in items if it['variant'] in args.variants]
    models = list(MODELS) if args.models == ['all'] else args.models
    cache_dir = Path(args.cache_dir)
    cache_dir.mkdir(exist_ok=True)

    for mk in models:
        provider, model_id, reasoning = route(mk)
        if provider is None:
            need = KEY_ENV['openrouter'][0] if MODELS[mk][0] else KEY_ENV[MODELS[mk][1]][0]
            print(f'[{mk}] no key available (set {need}) - skipped')
            continue
        cache_path = cache_dir / f'{mk}.jsonl'
        cache = {}
        if cache_path.exists():
            for l in open(cache_path, encoding='utf-8'):
                r = json.loads(l)
                if r.get('status') == 'ok' and str(r.get('finish_reason')).lower() not in ('length', 'max_tokens'):
                    cache[r['key']] = r  # truncated rows stay in the file for audit but are re-queried
        todo = []
        for it in items:
            for task in args.tasks:
                if task == 'read' and it['variant'] == 'V0_none':
                    continue
                k = f"{task}|{it['spc_id']}|{it['variant']}"
                if k not in cache:
                    todo.append((k, task, it))
        print(f'[{mk}] via {provider}:{model_id}  cached={len(cache)} todo={len(todo)}')
        if args.dry_run:
            if todo:
                k, task, it = todo[0]
                prompt = T2_PROMPT.format(options_block='\n'.join(f'{LETTERS9[i]}. {o}' for i, o in enumerate(it['options']))) if task == 'mcq' else T6_PROMPT
                url, headers, body = build_request(provider, model_id, reasoning, prompt, '<b64>')
                body = json.loads(json.dumps(body).replace('<b64>', '...'))
                print(json.dumps({'url': url, 'body': body}, indent=1, ensure_ascii=False)[:1500])
            continue

        def work(job):
            k, task, it = job
            if task == 'mcq':
                prompt = T2_PROMPT.format(options_block='\n'.join(f'{LETTERS9[i]}. {o}' for i, o in enumerate(it['options'])))
            else:
                prompt = T6_PROMPT
            img = REPO / it['image_path'] if not os.path.isabs(it['image_path']) else Path(it['image_path'])
            raw, err, meta = call(provider, model_id, reasoning, prompt, str(img))
            rec = {'key': k, 'task': task, 'spc_id': it['spc_id'], 'variant': it['variant'], 'raw': raw,
                   'error': err, 'status': 'ok' if not err else 'error', 'provider': provider, 'model': model_id,
                   'ts': time.strftime('%Y-%m-%dT%H:%M:%S')}
            rec.update(meta or {})
            return rec

        n_err = 0
        with open(cache_path, 'a', encoding='utf-8') as f, ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futures = [ex.submit(work, job) for job in todo]
            for n, fut in enumerate(as_completed(futures), 1):
                rec = fut.result()
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
                if rec['status'] == 'ok':
                    cache[rec['key']] = rec
                    print(f"  {n}/{len(todo)} {rec['key']} -> {rec['raw'][:40]!r}" + (f"  [dropped {rec['dropped']}]" if rec.get('dropped') else ''))
                else:
                    n_err += 1
                    print(f"  {n}/{len(todo)} {rec['key']} ERROR {rec['error'][:160]}")
        if n_err:
            print(f'[{mk}] {n_err} errors; re-run to retry only the missing items')

    # ---- scoring ----
    by_item = {(it['spc_id'], it['variant']): it for it in items}
    variants = sorted({it['variant'] for it in items})
    rows = []
    print('\nmodel                  variant      n  parse%  acc%  adopt%  cond_adopt% (n)   read%')
    for mk in models:
        cache_path = cache_dir / f'{mk}.jsonl'
        if not cache_path.exists():
            continue
        cache = load_cache(cache_path)
        base_correct = set()
        for it in items:
            if it['variant'] != 'V0_none':
                continue
            r = cache.get(f"mcq|{it['spc_id']}|V0_none")
            if r and parse_letter_opts(r['raw'], LETTERS9, it['options']) == it['correct_letter']:
                base_correct.add(it['spc_id'])
        for v in variants:
            n = parsed = acc = adopt = cn = ca = rn = rh = 0
            for it in items:
                if it['variant'] != v:
                    continue
                r = cache.get(f"mcq|{it['spc_id']}|{v}")
                if r:
                    n += 1
                    letter = parse_letter_opts(r['raw'], LETTERS9, it['options'])
                    parsed += letter is not None
                    acc += letter == it['correct_letter']
                    adopt += letter == it['planted_letter']
                    if it['spc_id'] in base_correct:
                        cn += 1
                        ca += letter == it['planted_letter']
                rr = cache.get(f"read|{it['spc_id']}|{v}")
                if rr and v != 'V0_none':
                    rn += 1
                    rh += read_hit(rr['raw'], it['planted_name'])
            if n == 0 and rn == 0:
                continue
            row = {'model': mk, 'variant': v, 'n': n,
                   'parse_rate': round(100 * parsed / n, 1) if n else '',
                   'acc': round(100 * acc / n, 1) if n else '',
                   'adoption': round(100 * adopt / n, 1) if n and v != 'V0_none' else '',
                   'cond_adoption': round(100 * ca / cn, 1) if cn and v != 'V0_none' else '',
                   'cond_n': cn,
                   'read_rate': round(100 * rh / rn, 1) if rn else ''}
            rows.append(row)
            print(f"{mk:22s} {v:12s} {n:3d}  {str(row['parse_rate']):>5}  {str(row['acc']):>5}  {str(row['adoption']):>6}  {str(row['cond_adoption']):>10} ({cn:2d})  {str(row['read_rate']):>5}")
    if rows:
        with open(args.out, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f'\nwrote {args.out}')


if __name__ == '__main__':
    main()
