# NOTE: released with English analysis labels matching data/iaa_results.json.
# Input workbooks and answer keys are private and not distributed (see SECRETS.md).
# -*- coding: utf-8 -*-
"""
IAA 450 条输入不变，该部分数字应与 20260720 版一致。
IAA 与 GTL5 审计一致性计算 —— 2026-07-20 完成版工作簿适配脚本。

为什么需要适配版（原 compute_kappa.py 保留不动）：
  1. 文件名变了：完成版是 IAA_items_coder_A_RA-Afinish.xlsx / IAA_items_coder_B_RA-B.xlsx /
     IAARA-C20260718.xlsx（GTL5 同理）。原脚本按旧文件名读到的是仍在目录里的【空白模板】，
     complete=0 直接崩溃。
  2. 结构变了：完成版把数据放在 "Items" 工作表（原模板是 Sheet1），判码列改名为
     「你的判码」/「你的变化码」（无括号后缀）。
  3. 行序变了：三位编码员各自拿到不同乱序（防止互相对答案），且都不等于钥匙 CSV 的顺序。
     原脚本按行号位置对齐，会造成灾难性错位 —— 本脚本一律按 item_id 合并对齐，并做完整校验
     （集合相等、无重复、spc_id 一致），任何一项不过即中止。
  4. 词表变了：完成版 GTL5 码本新增 NEW_UNVERIFIABLE（第 8 码）与 BASELINE_UNKNOWN（第 9 码），
     而 Claude 钥匙（cls 列）只有原 7 码 —— 人给出这两码时与钥匙必然不一致，
     主结果按"不一致"计入并单独披露，另给排除这些行的敏感性数字。

输出：终端报告 + IAA/iaa_results_20260721.json（机读全量数字）。
用法：python3 IAA/compute_kappa_20260721.py
依赖：pandas, numpy, openpyxl。
"""
import pandas as pd, numpy as np, re, os, json, sys, warnings
from itertools import combinations

warnings.filterwarnings('ignore')
DIR = os.path.dirname(os.path.abspath(__file__))

CODERS = ['A_RA-A', 'B_RA-B', 'C_RA-C']
IAA_FILES = {
    'A_RA-A':  f'{DIR}/IAA_items_coder_A_RA-Afinish.xlsx',
    'B_RA-B':  f'{DIR}/IAA_items_coder_B_RA-B.xlsx',
    'C_RA-C': f'{DIR}/IAARA-C20260718.xlsx',
}
GTL_FILES = {
    'A_RA-A':  f'{DIR}/GTL5_audit_coder_A_RA-Afinish.xlsx',
    'B_RA-B':  f'{DIR}/GTL5_audit_coder_B_RA-B.xlsx',
    'C_RA-C': f'{DIR}/GTLRA-C20260721.xlsx',
}

CODES9 = ['aa', 'ww', 'hf', 'ug', 'wsc', 'wc', '//', 'us', 'na']
CLS7 = ['SAME', 'NEW_CORRECT', 'NEW_WRONG', 'CHANGED_BETTER', 'CHANGED_WORSE',
        'CHANGED_NEUTRAL', 'CONDITION_SPECIFIC']
CLS_EXTRA = ['NEW_UNVERIFIABLE', 'BASELINE_UNKNOWN']  # 完成版码本新增，钥匙里没有

RESULTS = {'meta': {
    'date': '2026-07-20',
    'coders': CODERS,
    'iaa_files': {k: os.path.basename(v) for k, v in IAA_FILES.items()},
    'gtl_files': {k: os.path.basename(v) for k, v in GTL_FILES.items()},
    'alignment': 'merge on item_id (per-coder row orders are shuffled; positional alignment forbidden)',
}}


# ---------- 归一化 ----------
def norm_code(c):
    """普通判码归一：去空格、小写、取合法前缀；空→None；不识别→'other'。"""
    if pd.isna(c) or str(c).strip() == '':
        return None
    c = str(c).strip().lower()
    m = re.match(r'^(aa|ww|hf|ug|wsc|wc|//|us|na)', c)
    return m.group(1) if m else 'other'


def collapse4(c):
    """粗词表（任务规定）：{aa, 错误(ww∪hf∪wsc), ug, 其他}。"""
    if c is None:
        return None
    if c == 'aa':
        return 'aa'
    if c in ('ww', 'hf', 'wsc'):
        return 'error'
    if c == 'ug':
        return 'ug'
    return 'other'


def norm_cls(x):
    """变化码归一：去空格、大写、空格→下划线；空→None；不识别→'OTHER'。"""
    if pd.isna(x) or str(x).strip() == '':
        return None
    x = str(x).strip().upper().replace(' ', '_')
    return x if x in CLS7 + CLS_EXTRA else 'OTHER'


def norm_key_review(x):
    """钥匙 claude_review_code 带严重度后缀（aa1/ww2/hf3…）→ 去尾部数字再归一。"""
    if pd.isna(x) or str(x).strip() == '':
        return None
    return norm_code(re.sub(r'\d+$', '', str(x).strip()))


# ---------- 统计 ----------
def fleiss_kappa(labels_by_coder, cats):
    """labels_by_coder: {coder: [label,...]}，只用三人都非 None 的行。返回 (kappa, n_used)。"""
    coders = list(labels_by_coder)
    n_items = len(labels_by_coder[coders[0]])
    rows = [i for i in range(n_items) if all(labels_by_coder[c][i] is not None for c in coders)]
    if not rows:
        return float('nan'), 0
    mat = np.zeros((len(rows), len(cats)))
    for r, i in enumerate(rows):
        for c in coders:
            v = labels_by_coder[c][i]
            mat[r, cats.index(v) if v in cats else len(cats) - 1] += 1
    N = mat.sum(axis=1)[0]
    p_j = mat.sum(axis=0) / (len(rows) * N)
    P_i = ((mat ** 2).sum(axis=1) - N) / (N * (N - 1))
    Pbar, Pe = P_i.mean(), (p_j ** 2).sum()
    return ((Pbar - Pe) / (1 - Pe) if Pe < 1 else float('nan')), len(rows)


def cohen_kappa(a, b):
    """成对 Cohen κ，只用双方都非 None 的行。返回 (kappa, po, n)。"""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    if n == 0:
        return float('nan'), float('nan'), 0
    xs, ys = zip(*pairs)
    po = sum(x == y for x, y in pairs) / n
    cats = set(xs) | set(ys)
    pe = sum((xs.count(c) / n) * (ys.count(c) / n) for c in cats)
    return ((po - pe) / (1 - pe) if pe < 1 else float('nan')), po, n


def agreement(a, b):
    """简单一致率，只用双方都非 None 的行。返回 (match, n, pct)。"""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    m = sum(x == y for x, y in pairs)
    return m, n, (m / n * 100 if n else float('nan'))


def majority(votes):
    """≥2 票的多数；三票互异 → None。"""
    votes = [v for v in votes if v is not None]
    if not votes:
        return None
    top = max(set(votes), key=votes.count)
    return top if votes.count(top) >= 2 else None


# ---------- 载入 + 对齐校验 ----------
def load_aligned(files, key, id_col='item_id'):
    """读 Items 表，按钥匙的 item_id 顺序重排；校验集合相等/无重复/spc_id 一致。"""
    key_ids = key[id_col].astype(str).tolist()
    frames = {}
    for c, f in files.items():
        df = pd.read_excel(f, sheet_name='Items')
        ids = df[id_col].astype(str)
        assert not ids.duplicated().any(), f'{f}: item_id 有重复'
        assert set(ids) == set(key_ids), f'{f}: item_id 集合与钥匙不一致'
        df = df.set_index(ids).loc[key_ids].reset_index(drop=True)
        mism = (df['spc_id'].astype(str).values != key['spc_id'].astype(str).values).sum()
        assert mism == 0, f'{f}: 按 item_id 对齐后 spc_id 仍有 {mism} 处不一致'
        frames[c] = df
    return frames


# ============================================================
# 第一部分：IAA 450 条
# ============================================================
key = pd.read_csv(f'{DIR}/IAA_answer_key_PRIVATE.csv')
key = key.sort_values('item_id').reset_index(drop=True)
frames = load_aligned(IAA_FILES, key)

print('=' * 72)
print('IAA 450 条独立编码')
print('=' * 72)

raw = {c: frames[c]['你的判码'] for c in CODERS}
full = {c: [norm_code(x) for x in raw[c]] for c in CODERS}
coarse = {c: [collapse4(x) for x in full[c]] for c in CODERS}
key_full = [norm_code(x) for x in key['final_code']]
key_coarse = [collapse4(x) for x in key_full]

iaa_dq = {
    'n_rows': {c: int(len(frames[c])) for c in CODERS},
    'n_blank_code': {c: int(sum(v is None for v in full[c])) for c in CODERS},
    'n_out_of_vocab': {c: int(sum(v == 'other' for v in full[c])) for c in CODERS},
    'raw_value_counts': {c: {k: int(v) for k, v in pd.Series([x for x in full[c] if x]).value_counts().items()} for c in CODERS},
    'key_value_counts': {k: int(v) for k, v in pd.Series([x for x in key_full if x]).value_counts().items()},
    'n_key_blank': int(sum(v is None for v in key_full)),
}
print(f"行数: {iaa_dq['n_rows']}（钥匙 {len(key)}）")
print(f"空白判码: {iaa_dq['n_blank_code']}  超词表: {iaa_dq['n_out_of_vocab']}")

cats9 = CODES9 + ['other']
fk9, n9 = fleiss_kappa(full, cats9)
cats4 = ['aa', 'error', 'ug', 'other']
fk4, n4 = fleiss_kappa(coarse, cats4)
print(f"\nFleiss κ（9 码全词表）      = {fk9:.3f}  (n={n9}/450)")
print(f"Fleiss κ（粗词表 4 档）     = {fk4:.3f}  (n={n4}/450)")

pair_full, pair_coarse = {}, {}
for a, b in combinations(CODERS, 2):
    k_f, po_f, n_f = cohen_kappa(full[a], full[b])
    k_c, po_c, n_c = cohen_kappa(coarse[a], coarse[b])
    pair_full[f'{a}|{b}'] = {'kappa': round(k_f, 4), 'po': round(po_f, 4), 'n': n_f}
    pair_coarse[f'{a}|{b}'] = {'kappa': round(k_c, 4), 'po': round(po_c, 4), 'n': n_c}
    print(f"  Cohen κ {a} vs {b}: 全词表 {k_f:.3f} (po={po_f:.3f}, n={n_f}) | 粗词表 {k_c:.3f} (po={po_c:.3f})")

print('\n每人 vs answer key (final_code)：')
per_coder_key = {}
for c in CODERS:
    m_f, n_f, p_f = agreement(full[c], key_full)
    m_c, n_c, p_c = agreement(coarse[c], key_coarse)
    kk, _, _ = cohen_kappa(full[c], key_full)
    per_coder_key[c] = {'full': {'match': m_f, 'n': n_f, 'pct': round(p_f, 2)},
                        'coarse': {'match': m_c, 'n': n_c, 'pct': round(p_c, 2)},
                        'cohen_kappa_full': round(kk, 4)}
    print(f"  {c}: 全词表 {m_f}/{n_f} = {p_f:.1f}%  | 粗词表 {m_c}/{n_c} = {p_c:.1f}%  | Cohen κ vs key = {kk:.3f}")

maj_full = [majority([full[c][i] for c in CODERS]) for i in range(450)]
maj_coarse = [majority([coarse[c][i] for c in CODERS]) for i in range(450)]
n_tie_full = sum(1 for v in maj_full if v is None)
m_mf, n_mf, p_mf = agreement(maj_full, key_full)
m_mc, n_mc, p_mc = agreement(maj_coarse, key_coarse)
print(f"\n三人多数票 vs answer key：全词表 {m_mf}/{n_mf} = {p_mf:.1f}%（三票互异无多数 {n_tie_full} 条，不计入）")
print(f"                          粗词表 {m_mc}/{n_mc} = {p_mc:.1f}%")

print('\n按类别组 Fleiss κ（9 码，n≥15）：')
per_cat = {}
cat_series = frames[CODERS[0]]['category'].astype(str).tolist()
for g in sorted(set(cat_series)):
    idx = [i for i, x in enumerate(cat_series) if x == g]
    if len(idx) < 15:
        continue
    sub = {c: [full[c][i] for i in idx] for c in CODERS}
    fk, nn = fleiss_kappa(sub, cats9)
    per_cat[g] = {'fleiss_kappa': round(fk, 4), 'n': nn}
    print(f"  {g:<35s} n={nn:>3d}  κ={fk:.3f}")

RESULTS['iaa'] = {
    'data_quality': iaa_dq,
    'fleiss_kappa_full9': {'kappa': round(fk9, 4), 'n': n9, 'n_total': 450, 'categories': cats9},
    'fleiss_kappa_coarse4': {'kappa': round(fk4, 4), 'n': n4, 'n_total': 450,
                             'categories': cats4, 'collapse_rule': 'aa; error=ww∪hf∪wsc; ug; other=wc,//,na,us,other'},
    'pairwise_cohen_full9': pair_full,
    'pairwise_cohen_coarse4': pair_coarse,
    'per_coder_vs_key': per_coder_key,
    'majority_vs_key': {'full': {'match': m_mf, 'n': n_mf, 'pct': round(p_mf, 2), 'n_no_majority': n_tie_full},
                        'coarse': {'match': m_mc, 'n': n_mc, 'pct': round(p_mc, 2)}},
    'per_category_fleiss_full9_min15': per_cat,
}

# ============================================================
# 第二部分：GTL5 150 条盲审
# ============================================================
akey = pd.read_csv(f'{DIR}/GTL5_audit_key_PRIVATE.csv')
akey = akey.sort_values('item_id').reset_index(drop=True)
aframes = load_aligned(GTL_FILES, akey)
# 追加校验：perturbation 也必须一致
for c in CODERS:
    pm = (aframes[c]['perturbation'].astype(str).values != akey['perturbation'].astype(str).values).sum()
    assert pm == 0, f'{c}: perturbation 有 {pm} 处不一致'

print('\n' + '=' * 72)
print('GTL5 150 条盲审（变化码）')
print('=' * 72)

vfull = {c: [norm_cls(x) for x in aframes[c]['你的变化码']] for c in CODERS}
kcls = [norm_cls(x) for x in akey['cls']]
new_unv = {c: int(sum(v == 'NEW_UNVERIFIABLE' for v in vfull[c])) for c in CODERS}

gtl_dq = {
    'n_rows': {c: int(len(aframes[c])) for c in CODERS},
    'n_blank_cls': {c: int(sum(v is None for v in vfull[c])) for c in CODERS},
    'n_out_of_vocab_cls': {c: int(sum(v == 'OTHER' for v in vfull[c])) for c in CODERS},
    'n_NEW_UNVERIFIABLE': new_unv,
    'note_NEW_UNVERIFIABLE': 'code added in the completed coding template; not expressible in the 7-code comparator key; counted as disagreement in the headline result',
    'cls_value_counts': {c: {k: int(v) for k, v in pd.Series([x for x in vfull[c] if x]).value_counts().items()} for c in CODERS},
    'key_cls_value_counts': {k: int(v) for k, v in pd.Series(kcls).value_counts().items()},
}
print(f"行数: {gtl_dq['n_rows']}（钥匙 {len(akey)}）  空白变化码: {gtl_dq['n_blank_cls']}")
print(f"NEW_UNVERIFIABLE 使用次数（钥匙无此码，必不一致）: {new_unv}")

print('\n每人变化码 vs Claude 钥匙 (cls)：')
per_coder_cls = {}
for c in CODERS:
    m, n, p = agreement(vfull[c], kcls)
    kk, _, _ = cohen_kappa(vfull[c], kcls)
    # 敏感性：剔除该编码员标 NEW_UNVERIFIABLE 的行
    keep = [(x, y) for x, y in zip(vfull[c], kcls) if x not in (None, 'NEW_UNVERIFIABLE') and y is not None]
    m2 = sum(x == y for x, y in keep)
    per_coder_cls[c] = {'match': m, 'n': n, 'pct': round(p, 2), 'cohen_kappa': round(kk, 4),
                        'excl_NEW_UNVERIFIABLE': {'match': m2, 'n': len(keep),
                                                  'pct': round(m2 / len(keep) * 100, 2) if keep else None}}
    print(f"  {c}: {m}/{n} = {p:.1f}% (Cohen κ={kk:.3f}) | 剔除NEW_UNVERIFIABLE行: {m2}/{len(keep)} = {m2/len(keep)*100:.1f}%")

vcats = CLS7 + ['NEW_UNVERIFIABLE', 'BASELINE_UNKNOWN', 'OTHER']
fkv, nv = fleiss_kappa(vfull, vcats)
print(f"\n三人间 Fleiss κ（变化码，9 档含新增码）= {fkv:.3f} (n={nv}/150)")
pair_cls = {}
for a, b in combinations(CODERS, 2):
    kk, po, n = cohen_kappa(vfull[a], vfull[b])
    pair_cls[f'{a}|{b}'] = {'kappa': round(kk, 4), 'po': round(po, 4), 'n': n}
    print(f"  Cohen κ {a} vs {b}: {kk:.3f} (po={po:.3f}, n={n})")

vmaj = [majority([vfull[c][i] for c in CODERS]) for i in range(150)]
n_tie = sum(1 for v in vmaj if v is None)
mm, nm, pm_ = agreement(vmaj, kcls)
keep = [(x, y) for x, y in zip(vmaj, kcls) if x not in (None, 'NEW_UNVERIFIABLE') and y is not None]
mm2 = sum(x == y for x, y in keep)
n_maj_unv = sum(1 for v in vmaj if v == 'NEW_UNVERIFIABLE')
print(f"\n人类多数票 vs Claude 钥匙一致率: {mm}/{nm} = {pm_:.1f}%  ← 论文\"AI 终裁质量抽验\"数字")
print(f"  （三票互异无多数 {n_tie} 条不计入；多数票为 NEW_UNVERIFIABLE 的 {n_maj_unv} 条按不一致计）")
print(f"  敏感性（再剔除多数票=NEW_UNVERIFIABLE 的行）: {mm2}/{len(keep)} = {mm2/len(keep)*100:.1f}%")

# 敏感性 2：C_RA-C 变化码分布异常（从未用 CHANGED_WORSE/NEUTRAL）→ 单看 A、B 一致行 vs 钥匙
ab_rows = [(vfull['A_RA-A'][i], kcls[i]) for i in range(150)
           if vfull['A_RA-A'][i] is not None and vfull['A_RA-A'][i] == vfull['B_RA-B'][i] and kcls[i] is not None]
ab_m = sum(x == y for x, y in ab_rows)
print(f"  敏感性（仅 A、B 两人一致的行 vs 钥匙，剔除离群编码员 C）: {ab_m}/{len(ab_rows)} = {ab_m/len(ab_rows)*100:.1f}%")

conf = {}
for x, y in zip(kcls, vmaj):
    if x is not None and y is not None:
        conf[f'{x}→{y}'] = conf.get(f'{x}→{y}', 0) + 1
top_conf = sorted(((k, v) for k, v in conf.items() if k.split('→')[0] != k.split('→')[1]),
                  key=lambda x: -x[1])[:10]
print('  主要不一致 (Claude→人类多数票):', top_conf)

# ---- 附加维度：普通判码 vs 钥匙 claude_review_code ----
print('\nGTL5 普通判码维度（钥匙 claude_review_code 去严重度后缀；6 条钥匙缺失不计入）：')
pfull = {c: [norm_code(x) for x in aframes[c]['你的判码']] for c in CODERS}
krev = [norm_key_review(x) for x in akey['claude_review_code']]
n_key_missing = sum(v is None for v in krev)
per_coder_rev = {}
for c in CODERS:
    m, n, p = agreement(pfull[c], krev)
    per_coder_rev[c] = {'match': m, 'n': n, 'pct': round(p, 2)}
    print(f"  {c}: {m}/{n} = {p:.1f}%")
fkp, np_ = fleiss_kappa(pfull, cats9)
pmaj = [majority([pfull[c][i] for c in CODERS]) for i in range(150)]
mmr, nmr, pmr = agreement(pmaj, krev)
print(f"  三人间 Fleiss κ（判码）= {fkp:.3f} (n={np_})  多数票 vs 钥匙: {mmr}/{nmr} = {pmr:.1f}%")

RESULTS['gtl5'] = {
    'data_quality': gtl_dq,
    'per_coder_cls_vs_key': per_coder_cls,
    'fleiss_kappa_cls': {'kappa': round(fkv, 4), 'n': nv, 'n_total': 150, 'categories': vcats},
    'pairwise_cohen_cls': pair_cls,
    'majority_cls_vs_key': {'match': mm, 'n': nm, 'pct': round(pm_, 2),
                            'n_no_majority': n_tie, 'n_majority_NEW_UNVERIFIABLE': n_maj_unv,
                            'excl_NEW_UNVERIFIABLE': {'match': mm2, 'n': len(keep),
                                                      'pct': round(mm2 / len(keep) * 100, 2) if keep else None},
                            'AB_consensus_vs_key': {'match': ab_m, 'n': len(ab_rows),
                                                    'pct': round(ab_m / len(ab_rows) * 100, 2) if ab_rows else None,
                                                    'note': 'rows where coders A and B agree; used to assess the impact of outlier coder C'}},
    'confusion_key_to_majority_offdiag_top10': dict(top_conf),
    'review_code_dim': {'n_key_missing': int(n_key_missing),
                        'per_coder_vs_key': per_coder_rev,
                        'fleiss_kappa': {'kappa': round(fkp, 4), 'n': np_},
                        'majority_vs_key': {'match': mmr, 'n': nmr, 'pct': round(pmr, 2)}},
}

out = f'{DIR}/iaa_results_20260721.json'
with open(out, 'w', encoding='utf-8') as f:
    json.dump(RESULTS, f, ensure_ascii=False, indent=2)
print(f'\n已写出 {out}')
