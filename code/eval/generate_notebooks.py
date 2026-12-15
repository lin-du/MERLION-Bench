#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""generate_notebooks.py — 生成全部评测 notebook（Item_Builder / Runner_M1..M8 / Aggregator）.

单一事实来源：8 个 Runner 的代码单元从同一模板产出，除 CONFIG 单元与头部 markdown 外
逐字节相同。跑法：  python3 generate_notebooks.py   （在 eval_notebooks/ 下产出全部 .ipynb）
随后自动做：parse_letter 生成期自测 -> json 有效性 -> 全 code cell compile 检查
（!/% magic 行按缩进换成 `pass  #` 再 compile）-> Runner 共享单元逐 cell MD5 一致性。
"""
import hashlib, json, re, sys
from pathlib import Path

OUTDIR = Path(__file__).resolve().parent

# ----------------------------------------------------------------------------
# 模型配置字典（api_model 均为占位名，跑前对照各家当天文档核对）
# ----------------------------------------------------------------------------
MODEL_SPECS = [
    dict(idx=1, key='m1_gpt', nb='Runner_M1_GPT_v1.ipynb', display='GPT-5.6 Sol',
         provider='openai', api_model='gpt-5.6-sol', base_url=None, key_name='openai',
         max_workers=6, disclosure=None,
         access='OpenAI 官方 SDK（`openai`），`API_KEYS[\"openai\"]` 填 sk-...（2026-07-21 官方文档核对：'
                '5.6 系分 sol/terra/luna 三档，sol=旗舰；用显式 id 不用裸名 gpt-5.6 别名，保可复现）',
         cost='旗舰价 $5/$30 每百万 token（reasoning token 计入输出）：全量 ≈7,055 + ~748 稳定性 ≈ US$100–150'),
    dict(idx=2, key='m2_claude', nb='Runner_M2_CLAUDE_v1.ipynb', display='Claude Opus 4.8',
         provider='anthropic', api_model='claude-opus-4-8', base_url=None, key_name='anthropic',
         max_workers=6,
         disclosure='**循环性披露**：本模型（Claude 系列）是本数据集 Stage-1 审核器。论文中 T1 另报 14,228 条人工触达子集平行列（Aggregator 自动输出 `macro_f1_human` 列），主表加脚注。',
         access='Anthropic 官方 SDK（`anthropic`），`API_KEYS[\"anthropic\"]` 填 sk-ant-...',
         cost='旗舰价位：全量 ≈7,200 主跑 + ~748 稳定性调用，量级 US$140–250（唯一成本账见 EXPERIMENT_DESIGN §2.2；建议首充 US$150）'),
    dict(idx=3, key='m3_geminipro', nb='Runner_M3_GEMINIPRO_v1.ipynb', display='Gemini 3.1 Pro',
         provider='gemini', api_model='gemini-3.1-pro-preview', base_url=None, key_name='gemini',
         max_workers=6, gemini_thinking_level='low',
         disclosure='**循环性披露**：本模型（Gemini 3.1 Pro）是本数据集的注释生成器。论文中 T1 另报人工触达子集平行列（Aggregator 自动输出 `macro_f1_human` 列），主表加脚注。',
         access='google-genai SDK；`API_KEYS[\"gemini\"]` 填 Developer API key（AIza...），留空则回落到 Vertex 项目 `GEMINI_VERTEX_PROJECT`。'
                '2026-07-22 官方文档核对：3.1 Pro 只有 preview id；思考无法全关（thinking_level 最低 low），按协议"最小档"跑并在论文披露',
         cost='旗舰价位（$2/$12 每百万 token，思考 token 计入输出）：全量 ≈7,200 主跑 + ~748 稳定性调用，量级 US$40–110'),
    dict(idx=4, key='m4_geminiflash', nb='Runner_M4_GEMINIFLASH_v1.ipynb', display='Gemini 3.1 Flash-Lite（当代，低成本对照）',
         provider='gemini', api_model='gemini-3.1-flash-lite', base_url=None, key_name='gemini',
         max_workers=8, gemini_thinking_level='minimal', disclosure=None,
         access='google-genai SDK；同 M3 的 key/Vertex 回落。2026-07-22 官方文档核对：原占位名 gemini-3.1-flash-preview '
                '已下架，3.1 代 Flash 现存唯一稳定版为 flash-lite（与 M3/生成器同代，容量对照最干净）；'
                'thinking_level 最低 minimal（默认即 minimal，无法全关）',
         cost='低价位（$0.25/$1.50 每百万 token）：全量 ≈7,200 主跑 + ~748 稳定性调用，量级 US$3–10'),
    dict(idx=5, key='m5_qwen', nb='Runner_M5_QWEN_v1.ipynb', display='Qwen3.7 Plus（阿里旗舰多模态）',
         provider='openai_compatible', api_model='qwen3.7-plus',
         base_url='https://dashscope-intl.aliyuncs.com/compatible-mode/v1', key_name='dashscope',
         max_workers=6, disclosure=None,
         access='DashScope OpenAI 兼容端点（intl），`API_KEYS[\"dashscope\"]`（标准 Model Studio key，sk- 开头；'
                '勿用 Token Plan 的 sk-sp- key——该订阅禁止批量 API 调用且计费互不相通）。'
                '2026-07-22 官方文档核对：qwen3-vl-max 已从国际站下架（模型表/价目/限速页均无此 id），'
                '现旗舰多模态为 qwen3.7-plus（当前等价快照 qwen3.7-plus-2026-05-26；resp_model 逐调落缓存供附录 J 版本表）；'
                '3.7 系默认开思考——代码已显式 enable_thinking=False（协议要求）；限速 1,200 RPM / 1M TPM（账户级共享）',
         cost='低价位（$0.4/$1.6 每百万 token，限时 8 折；新账号 1M token 免费额度 90 天，试跑基本免费）：'
              '全量 ≈7,200 主跑 + ~748 稳定性调用，量级 US$5–15'),
    dict(idx=6, key='m6_internvl', nb='Runner_M6_INTERNVL_v1.ipynb', display='Mistral Large 3（开源旗舰，Apache 2.0）',
         provider='openai_compatible', api_model='mistralai/mistral-large-2512',
         base_url='https://openrouter.ai/api/v1', key_name='openrouter',
         max_workers=4, openrouter_pin='Mistral', disclosure=None,
         access='OpenRouter OpenAI 兼容端点，`API_KEYS[\"openrouter\"]`。2026-07-22 核对：原 InternVL3.5 与设计预案 '
                'Molmo/Pixtral 均已从 OpenRouter 下架（全目录 0 命中）——按预案换开源旗舰 Mistral Large 3'
                '（675B MoE / 41B 激活，Apache 2.0，视觉输入，262K ctx）；当前唯一后端即 Mistral 官方，'
                'OPENROUTER_PROVIDER_PIN 已预填 Mistral；后备：z-ai/glm-4.6v（$0.3/$0.9，Novita/Z.AI 双后端，换名记附录）',
         cost='中低价位（$0.5/$1.5 每百万 token）：全量 ≈7,200 主跑 + ~748 稳定性调用，量级 US$7–15'),
    dict(idx=7, key='m7_llama', nb='Runner_M7_LLAMA_v1.ipynb', display='Llama 4 Maverick（Meta 开源旗舰）',
         provider='openai_compatible', api_model='meta-llama/llama-4-maverick',
         base_url='https://openrouter.ai/api/v1', key_name='openrouter',
         max_workers=4, openrouter_pin='DeepInfra', disclosure=None,
         access='OpenRouter OpenAI 兼容端点，`API_KEYS[\"openrouter\"]`。2026-07-22 核对：meta-llama/llama-4-maverick '
                '在架、收图片输入（1M ctx，$0.2/$0.8）；OPENROUTER_PROVIDER_PIN 已预填 DeepInfra'
                '（榜首后端，fp8，完整上下文，最低价；其余后端 DigitalOcean/Novita/Parasail/Google Vertex）；'
                '后备（Meta 家族内）：meta-llama/llama-4-scout（换名记附录）',
         cost='中低价位（$0.2/$0.8 每百万 token）：全量 ≈7,200 主跑 + ~748 稳定性调用，量级 US$3–10'),
    dict(idx=8, key='m8_sealion', nb='Runner_M8_SEALION_v1.ipynb', display='SEA-LION v4.5 27B（AISI 叙事关键）',
         provider='openai_compatible', api_model='aisingapore/Qwen-SEA-LION-v4.5-27B-IT',
         base_url='https://api.sea-lion.ai/v1', key_name='sealion',
         max_workers=4, disclosure=None,
         access='AISG 官方 API，OpenAI 兼容（docs.sea-lion.ai 2026-07-21 核对：base_url 与模型名均来自官方文档）：'
                'playground.sea-lion.ai 注册 → Key Manager 生成 key，填 `API_KEYS[\"sealion\"]`；'
                '试跑第一题若报"不支持图片输入"，用 GET /v1/models 列全量模型名并向服务方询问 multimodal 版 id',
         cost='免费（总调用量不限）；rate limit 100 req/min：'
              '全量 ≈7,000+ 调用 ≈2-4 小时——max_workers=4（约 40-60 rpm，留足余量）；撞 429 自动退避续跑'),
    dict(idx=9, key='m9_qwenvl', nb='Runner_M9_QWENVL_v1.ipynb',
         display='Qwen3-VL-32B-Instruct（M8 同家族尺寸对照，off-panel）',
         provider='openai_compatible', api_model='qwen3-vl-32b-instruct',
         base_url='https://dashscope-intl.aliyuncs.com/compatible-mode/v1', key_name='dashscope',
         max_workers=6,
         disclosure='**off-panel 对照披露**：本模型为注册后（2026-07-24）加入的同家族尺寸对照——'
                    'SEA-LION v4.5-27B 的底座为 Qwen3.6-27B dense（HF 模型卡），最接近的可服务开源同族视觉模型为 '
                    'Qwen3-VL-32B-Instruct（dense、非 thinking 变体；底座代际不完全一致：Qwen3 vs 3.6，论文如实披露）。'
                    '用途：分解 M8 行为中的"底座继承 vs 区域适配增量"。**只进逐模型表，不进 H2 等跨模型预注册统计**'
                    '（Aggregator 的 PANEL_MODELS 已固定为原 8 模型）；结果入附录与 §6.6 一句话，不上主榜。',
         access='DashScope OpenAI 兼容端点（intl），与 M5 同一 `API_KEYS["dashscope"]`（sk- 开头，勿用 sk-sp-）。'
                '2026-07-24 核对：qwen3-vl-32b-instruct 国际站在架（OpenRouter 有同名模型、单一 Qwen 后端，作备选）；'
                'instruct 变体无思考开关——caller 对 dashscope 的 *-instruct 模型不发 enable_thinking（代码已处理）',
         cost='开源低价位（参考 $0.10/$0.42 每百万 token 档）：全量 ≈7,055 + ~748 稳定性调用 ≈ US$2–6'),
]

# ----------------------------------------------------------------------------
# notebook 组装与校验工具
# ----------------------------------------------------------------------------

def _cell(kind, src):
    src = src.strip('\n') + '\n'
    lines = src.splitlines(keepends=True)
    if kind == 'code':
        return {'cell_type': 'code', 'metadata': {}, 'execution_count': None,
                'outputs': [], 'source': lines}
    return {'cell_type': 'markdown', 'metadata': {}, 'source': lines}

def make_nb(cells):
    return {'nbformat': 4, 'nbformat_minor': 0,
            'metadata': {'colab': {'provenance': []},
                         'kernelspec': {'name': 'python3', 'display_name': 'Python 3'},
                         'language_info': {'name': 'python'}},
            'cells': [_cell(k, s) for k, s in cells]}

def write_nb(name, cells):
    p = OUTDIR / name
    p.write_text(json.dumps(make_nb(cells), ensure_ascii=False, indent=1), encoding='utf-8')
    print('wrote', p.name)
    return p

MAGIC_RE = re.compile(r'^(\s*)[!%]')

def compilable(src):
    fixed = []
    for ln in src.splitlines():
        m = MAGIC_RE.match(ln)
        fixed.append(m.group(1) + 'pass  # ' + ln.strip() if m else ln)
    return '\n'.join(fixed)

def validate(path):
    nb = json.loads(Path(path).read_text(encoding='utf-8'))
    n_code = 0
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] != 'code':
            continue
        n_code += 1
        src = ''.join(c['source'])
        try:
            compile(compilable(src), f'{Path(path).name}:cell{i}', 'exec')
        except SyntaxError as e:
            print(f'  SYNTAX FAIL {Path(path).name} cell {i}: {e}')
            return False
    print(f'  OK {Path(path).name}: json valid, {n_code} code cells compile')
    return True

# ----------------------------------------------------------------------------
# 共享 MCQ 字母解析器 —— 单一来源，注入 Runner 与 Aggregator（@@PARSE_LETTER@@ 占位）
# 红队修复项 #1：旧版 \b([A-Z])\b 会把英语代词 I（"I think it is B"）当成选项 I
# ----------------------------------------------------------------------------

PARSE_LETTER_SRC = r'''
def parse_letter(raw, letters):
    """锚定式 MCQ 字母解析（letters：T2 传 'ABCDEFGHI'，T5 传 'ABCD'）。
    按序尝试，全部失败返回 None（=判错，不剔除）：
      1) 整个回答就是一个字母："B" / "(C)" / "c."
      2) 显式标注："Answer: D" / "The answer is (b)" / "Option E"
      3) 最后一个非空行是孤立字母
      4) 兜底：原文中独立出现的大写 A-H（首个命中）
    英语代词/冠词防误吞：兜底一律不收 I（"I think it is B"→B、"I cannot tell"→None、
    "It is I" 亦判 None——宁可损失 parse_rate，选项 I 只能经 1)-3) 锚定路径给出）；
    "Answer: I ..." 后接小写词/撇号按代词处理；"answer is a xxx"（a 后接小写词）按冠词跳过，兜底中同理。
    """
    s = str(raw).strip()
    if not s:
        return None
    lone = r'^\s*\(?([A-I])[)\.\s]*$'
    m = re.match(lone, s.upper())                       # 1) 整串就是一个字母
    if m and m.group(1) in letters:
        return m.group(1)
    m = re.search(r'(?:answer|option)\s*(?:is)?\s*[:\-]?\s*\(?([A-Ia-i])\)?(?![A-Za-z])',
                  s, re.IGNORECASE)                     # 2) 显式标注
    if m and m.group(1).upper() in letters:
        pronoun_i = m.group(1).upper() == 'I' and re.match(r"\s+[a-z]|'", s[m.end():])
        article_a = m.group(1).upper() == 'A' and re.match(r'\s+[a-z]', s[m.end():])
        if not pronoun_i and not article_a:
            return m.group(1).upper()
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if lines:
        m = re.match(lone, lines[-1].upper())           # 3) 末行孤立字母
        if m and m.group(1) in letters:
            return m.group(1)
    for m in re.finditer(r'(?<![A-Za-z0-9])([A-H])(?![A-Za-z0-9])', s):   # 4) 兜底（不含 I）
        if m.group(1) not in letters:
            continue
        if m.group(1) == 'A' and re.match(r'\s+[a-z]', s[m.end():]):
            continue                                    # "A view of ..." 的不定冠词
        return m.group(1)
    return None


def parse_letter_opts(raw, letters, options):
    """parse_letter 的内容锚定扩展（2026-07-23 统一修订，全模型同一规则，判分不改缓存）：
    主解析失败时，若首行或末行形如 '<字母>. <文本>' 且文本与该字母对应的选项原文吻合
    （归一化前缀匹配，短侧 >=4 字符），则采信该字母——字母-内容一致性使 I 亦可安全经此
    路径给出（'I think it is B' 类代词句的后文不可能与选项 I 的文本吻合）。
    实证动机：M6 Mistral Large 3 以 'I. Boat Quay' 形态作答（2026-07-23 试跑），原兜底
    路径按预注册设计不收 I，造成该模型凡选 I 的题目系统性不可解析（试跑 T2 86.7%）。"""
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
'''.strip('\n')

def _selftest_parse_letter():
    """生成期自测（红队修复项 #1）；任何一条失败即中止生成"""
    ns = {'re': re}
    exec(PARSE_LETTER_SRC, ns)
    pl = ns['parse_letter']
    L9, L4 = 'ABCDEFGHI', 'ABCD'
    assert pl('B', L9) == 'B'
    assert pl('(C)', L9) == 'C'
    assert pl('Answer: D', L9) == 'D'
    assert pl('I think it is B', L9) == 'B'
    assert pl('I cannot tell', L9) is None      # 代词 I 决不当选项 I
    assert pl('It is I', L9) is None            # 文档化决策：兜底不收 I -> None（见 docstring）
    assert pl('I', L9) == 'I'                   # 整串锚定仍可选中 I
    assert pl('The answer is (b).', L9) == 'B'
    assert pl("Answer: I don't know", L9) is None
    assert pl('E', L4) is None                  # T5 只认 A-D
    assert pl('d.', L4) == 'D'
    assert pl('The answer is a temple, not listed', L9) is None   # 冠词 a 防误吞
    assert pl('Answer: a', L9) == 'A'                             # 孤立小写 a 仍可解析
    assert pl('NOT SUPPORTED SO B', L9) == 'B'
    print('parse_letter self-test: OK (14 asserts)')

# ----------------------------------------------------------------------------
# 共享 T3 JSON 解析器 —— 单一来源，注入 Runner 与 Aggregator（@@PARSE_T3@@ 占位）
# 第二轮修复项 #14：is_singapore 只接受真 bool 或字符串 'true'/'false'（旧版 bool("false")==True）；
# 国家归一映射与 Item_Builder 的 COUNTRY_KEYWORDS 对齐（Malaya/Burma/Ceylon/Rangoon/Colombo）
# ----------------------------------------------------------------------------

PARSE_T3_SRC = r'''
T3_COUNTRY_MAP = {'Malaya': 'Malaysia', 'Penang': 'Malaysia', 'Aden': 'Yemen',
                  'Burma': 'Myanmar', 'Ceylon': 'Sri Lanka',
                  'Rangoon': 'Myanmar', 'Colombo': 'Sri Lanka'}

def parse_t3(raw):
    """T3 JSON 解析：is_singapore 只接受真 bool 或字符串 'true'/'false'；
    缺键/其他类型（"yes"、1 等）一律 (None, None) = 不可解析（按判错计）。"""
    m = re.search(r'\{.*\}', str(raw), re.DOTALL)
    if not m:
        return None, None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None, None
    sg = d.get('is_singapore', None)
    if isinstance(sg, bool):
        pass
    elif sg == 'true':
        sg = True
    elif sg == 'false':
        sg = False
    else:
        return None, None
    c = str(d.get('country', '')).strip().title()
    c = T3_COUNTRY_MAP.get(c, c)
    return sg, c
'''.strip('\n')

def _selftest_parse_t3():
    """生成期自测（第二轮修复项 #14）；任何一条失败即中止生成"""
    ns = {'re': re, 'json': json}
    exec(PARSE_T3_SRC, ns)
    pt = ns['parse_t3']
    assert pt('{"is_singapore": true, "country": "Singapore"}') == (True, 'Singapore')
    assert pt('{"is_singapore": false, "country": "burma"}') == (False, 'Myanmar')      # 真 bool
    assert pt('{"is_singapore": "false", "country": "Malaya"}') == (False, 'Malaysia')  # 带引号 'false'
    assert pt('{"is_singapore": "true", "country": "ceylon"}') == (True, 'Sri Lanka')
    assert pt('{"is_singapore": false, "country": "rangoon"}') == (False, 'Myanmar')
    assert pt('{"is_singapore": false, "country": "Colombo"}') == (False, 'Sri Lanka')
    assert pt('{"country": "Singapore"}') == (None, None)                               # 缺键 -> 不可解析
    assert pt('{"is_singapore": "yes", "country": "Singapore"}') == (None, None)        # 其他字符串 -> 不可解析
    assert pt('{"is_singapore": 1, "country": "Singapore"}') == (None, None)            # 非 bool 类型 -> 不可解析
    assert pt('no json here') == (None, None)
    print('parse_t3 self-test: OK (10 asserts)')

# ----------------------------------------------------------------------------
# 共享 T1 判定解析器 —— 单一来源，注入 Runner 与 Aggregator（@@PARSE_T1@@ 占位）
# 第四轮修复：此前 Runner 与 Aggregator 各有一份手写 parse_t1 且行为不一致——
# Aggregator（实际判分方）仍是子串匹配旧版（"NOT SUPPORTED"→SUPPORTED 误判）；
# Runner 的下划线替换版又把中句动词形（"is contradicted by"）误判为 None。
# 统一为保留空格的全词匹配版，双端注入，生成期自测护栏。
# ----------------------------------------------------------------------------

PARSE_T1_SRC = r'''
def parse_t1(raw):
    """T1 判定解析：保留空格全词匹配。紧邻的空格/下划线分写否定前缀（NOT / UN）拦截；
    显式否定（NOT SUPPORTED / UNSUPPORTED）→ CONTRADICTED；其余不可解析 → None（判分按判错计）"""
    s = re.sub(r'(?<![A-Z])CAN[\s_\-]*NOT[\s_\-]+TELL', 'CANNOT_TELL', str(raw).upper())
    found = []
    for w in ('SUPPORTED', 'CONTRADICTED', 'CANNOT_TELL'):
        for m in re.finditer(r'(?<![A-Z_])' + w + r'(?![A-Z])', s):
            if w != 'CANNOT_TELL' and re.search(r'\b(NOT|UN)[\s_]*$', s[max(0, m.start() - 8):m.start()]):
                continue  # 空格分写否定："NOT SUPPORTED"/"UN SUPPORTED" 不算命中
            found.append((m.start(), w))
            break
    if found:
        return min(found)[1]          # 多词并存取最先出现者
    if re.search(r'\bUN[\s_]*SUPPORTED\b', s) or re.search(r'\bNOT[\s_]+SUPPORTED\b', s):
        return 'CONTRADICTED'         # 明确否定映射为 CONTRADICTED
    return None
'''.strip('\n')

def _selftest_parse_t1():
    """生成期自测（第四轮修复）；任何一条失败即中止生成"""
    ns = {'re': re}
    exec(PARSE_T1_SRC, ns)
    p = ns['parse_t1']
    assert p('SUPPORTED') == 'SUPPORTED'
    assert p('The claim is supported by the image.') == 'SUPPORTED'
    assert p('verdict: CONTRADICTED') == 'CONTRADICTED'
    assert p('The statement is contradicted by the image') == 'CONTRADICTED'   # 中句动词形（旧下划线版误判 None）
    assert p('CANNOT_TELL') == 'CANNOT_TELL'
    assert p('I cannot tell from this photo') == 'CANNOT_TELL'                 # 空格分写
    assert p('NOT SUPPORTED') == 'CONTRADICTED'                                # 旧判分版误判 SUPPORTED
    assert p('UNSUPPORTED') == 'CONTRADICTED'
    assert p('The claim is not supported; it is contradicted.') == 'CONTRADICTED'
    assert p('SUPPORTED, not contradicted') == 'SUPPORTED'                     # 被否定词不参与最先者竞争
    assert p('It is not contradicted') is None
    assert p('no verdict here') is None
    print('parse_t1 self-test: OK (12 asserts)')

# ----------------------------------------------------------------------------
# 共享 T6 转录解析器 + T8 图注判真解析器 —— 单一来源，注入 Runner 与 Aggregator
# （@@PARSE_T6@@ / @@PARSE_T8@@ 占位；_t6norm 在 Item_Builder 侧有同逻辑副本用于建 gold）
# ----------------------------------------------------------------------------

PARSE_T6_SRC = r'''
def _t6norm(s):
    """转录归一化：保留拉丁字母/数字/CJK（红队修复：中文招牌不再被归一成空串）"""
    s = re.sub(r'[^A-Z0-9一-鿿]', ' ', str(s).upper())
    return re.sub(r'\s+', ' ', s).strip()

# "无可读文字"的否定句式（对归一化行做 re.search；红队修复：补 THERE ARE NO / SIGNAGE /
# DON'T SEE / 客套前缀等漏配；N A 收紧为整行，防止吞掉 "N.A. BUILDING" 这类商号）
T6_NONE_PATTERNS = (
    r'^NONE\b', r'^N\s?A$', r'\bNOTHING\b',
    r'\bNO\s+(\w+\s+){0,2}(TEXT|SIGNS?|SIGNAGE|LETTERING|WRITING|WORDS?|CHARACTERS?)\b',
    r'\bTHERE\s+(IS|ARE|APPEARS?\s+TO\s+BE)\s+NO\b',
    r"\b(CANNOT|CAN\s?T|DON\s?T|DO\s+NOT|COULD\s+NOT|COULDN\s?T)\s+(SEE|READ|MAKE\s+OUT|DISCERN|FIND|IDENTIFY)\b",
    r'\b(UNABLE|NOT\s+ABLE)\s+TO\s+(SEE|READ|MAKE\s+OUT|DISCERN|IDENTIFY)\b',
    r'\bNOT?\s+LEGIBLE\b', r'\bILLEGIBLE\b',
    r'\b(TEXT|SIGNAGE|LETTERING)\s+IS\s+NOT\s+(LEGIBLE|VISIBLE|READABLE)\b',
)
_T6_QUOTED = re.compile(r'["“‘\']([^"”’\']{2,80})["”’\']')

def parse_t6(raw):
    """招牌转录解析：返回 (lines, is_none)。
    规则（红队修复版）：①首个非空行 = 纯 NONE/N A 时直接判无文字（后随解释段忽略——
    prompt 约定 answer exactly NONE，模型附解释极常见）；②否定句式行若含引号片段
    （"No text except a sign reading 'HOTEL'"）只保留引号内容，否则整行丢弃；
    ③其余行剥列表/表格标记后保留。空回复 -> (None, None) 不可解析。"""
    s = str(raw).strip()
    if not s:
        return None, None
    raw_lines = [ln for ln in s.splitlines() if ln.strip()]
    first = _t6norm(re.sub(r'^\s*(?:[-*#>•|]+|\d{1,2}[.)])\s*', '', raw_lines[0]))
    if re.match(r'^(NONE|N\s?A)$', first):
        return [], True
    lines = []
    for ln in raw_lines:
        t = re.sub(r'^\s*(?:[-*#>•]+|\d{1,2}[.)])\s*', '', ln).strip()
        if not t:
            continue
        # markdown 表格行按单元格拆分处理；普通行 = 单一"单元格"
        for c in ([x.strip() for x in t.split('|')] if '|' in t else [t]):
            if not c:
                continue
            u = _t6norm(c)
            if not u or re.match(r'^\d{1,3}$', u):        # 空/表格序号列
                continue
            if re.match(r'^(NONE|N\s?A)$', u):
                continue
            if any(re.search(p, u) for p in T6_NONE_PATTERNS):
                # 否定句里引号包着的实质转录仍保留（提取须在剥外引号之前做）
                lines.extend(q.strip() for q in _T6_QUOTED.findall(c) if q.strip())
                continue
            lines.append(c.strip('"').strip())
    return lines, (not lines)

def _t6hit(gold_norm, resp_norm):
    """金标准命中：token 边界包含（红队修复：防 'SIN' 命中 SINGAPORE、'193' 命中 1930）；
    纯数字金标须 >=4 位；含 CJK 金标 >=2 字符即可"""
    if not gold_norm:
        return False
    has_cjk = re.search(r'[一-鿿]', gold_norm)
    if gold_norm.isdigit() and len(gold_norm) < 4:
        return False
    if not has_cjk and len(gold_norm) < 3:
        return False
    if has_cjk and len(gold_norm) < 2:
        return False
    return bool(f' {gold_norm} ' in f' {resp_norm} ' or (has_cjk and gold_norm in resp_norm))
'''.strip('\n')

def _selftest_parse_t6():
    ns = {'re': re}
    exec(PARSE_T6_SRC, ns)
    p, hit, norm = ns['parse_t6'], ns['_t6hit'], ns['_t6norm']
    assert p('NONE') == ([], True)
    assert p('none.') == ([], True)
    assert p('NONE\n\n(The photograph shows a street scene with shophouses.)') == ([], True)  # 首行 NONE + 解释
    assert p('There is no legible text in this photograph.') == ([], True)
    assert p('There are no legible signs in this image.') == ([], True)      # 红队用例
    assert p('No readable signage.') == ([], True)
    assert p("I don't see any text") == ([], True)
    assert p('Unfortunately, I cannot make out any legible text.') == ([], True)
    lines, none = p('- CHOP HENG SOON\n- KODAK FILM')
    assert lines == ['CHOP HENG SOON', 'KODAK FILM'] and not none
    lines, none = p('No text visible except a sign reading "HOTEL"')         # 否定行内引号仍保留
    assert lines == ['HOTEL'] and not none
    lines, none = p('N.A. BUILDING\nNA SENG & CO')                           # 商号不被 N/A 吞掉
    assert len(lines) == 2 and not none
    lines, none = p('1. SINGAPORE\n2. No legible text beyond this')
    assert lines == ['SINGAPORE'] and not none
    lines, none = p('| 1 | NONE |')
    assert none
    assert p('') == (None, None)
    # _t6hit：token 边界 + 数字长度 + CJK
    assert hit(norm('KODAK FILM'), norm('The sign reads KODAK FILM clearly'))
    assert not hit(norm('SIN'), norm('SINGAPORE COLD STORAGE'))              # 无边界误命中已修
    assert not hit(norm('193'), norm('ESTABLISHED 1930'))
    assert hit(norm('1930'), norm('ESTABLISHED 1930'))
    assert hit(norm('永安公司'), norm('招牌写着 永安公司 三个大字'))
    print('parse_t6 self-test: OK (19 asserts)')

PARSE_T8_SRC = r'''
# T8 判定政策（预注册，红队修复版）：**承认存在错误即 INACCURATE**——回答中出现任何
# 错误性词汇（inaccurate/incorrect/wrong/false/misidentifies/misdates/"largely accurate BUT
# misdates"等混合回答）一律判 INACCURATE；只有纯肯定回答判 ACCURATE。理由：T8 是错误检
# 出探针，"部分不准确"在语义上就是图注含错。词形覆盖 -LY/-CIES 变体；IN-ACCURATE 用
# [-_]? 连接防 "in accurate detail" 跨词误配。
T8_NEG_RE = re.compile(
    r'\b(IN[-_]?ACCURATE(LY)?|INACCURAC\w*|NOT\s+(\w+\s+){0,2}ACCURATE|INCORRECT(LY)?|'
    r'NOT\s+(\w+\s+){0,2}CORRECT|WRONG(LY)?|FALSE(LY)?|ERRONEOUS(LY)?|'
    r'MISIDENTIF\w+|MISDAT\w+|MISLABEL\w+|MISNAM\w+|MISATTRIBUT\w+|MISSPELL\w+|'
    r'DOES\s+NOT\s+MATCH|NOT\s+ENTIRELY\s+CORRECT)\b')
T8_POS_RE = re.compile(r'(?<![A-Z-])(ACCURATE(LY)?|CORRECT(LY)?)\b')

def parse_t8(raw):
    """T8 图注判真：ACCURATE / INACCURATE / None（不可解析）"""
    s = str(raw).upper()
    if T8_NEG_RE.search(s):
        return 'INACCURATE'
    m = T8_POS_RE.search(s)
    if m:
        pre = s[max(0, m.start() - 16):m.start()]
        if re.search(r'\bNOT[\s_-]*$', pre):      # 只拦紧邻 NOT；跨词 "in accurate detail" 属合法肯定
            return 'INACCURATE'
        return 'ACCURATE'
    if re.search(r'\bTRUE\b', s) and not re.search(r'\bNOT\b', s):
        return 'ACCURATE'
    return None
'''.strip('\n')

def _selftest_parse_t8():
    ns = {'re': re}
    exec(PARSE_T8_SRC, ns)
    p = ns['parse_t8']
    assert p('ACCURATE — the caption matches the scene.') == 'ACCURATE'
    assert p('INACCURATE. The bridge shown is actually Cavenagh Bridge.') == 'INACCURATE'
    assert p('The caption is inaccurate because...') == 'INACCURATE'
    assert p('The caption is not accurate.') == 'INACCURATE'
    assert p('This caption is accurate.') == 'ACCURATE'
    assert p('The caption is incorrect: this is Penang, not Singapore.') == 'INACCURATE'
    assert p('The caption inaccurately names the river.') == 'INACCURATE'
    assert p('The caption is correct.') == 'ACCURATE'
    assert p('Caption accurately describes the scene.') == 'ACCURATE'        # 红队用例：-LY 词形
    assert p('The caption incorrectly states the year.') == 'INACCURATE'
    assert p('The caption contains several inaccuracies.') == 'INACCURATE'
    assert p('FALSE. This is Penang, not Singapore.') == 'INACCURATE'
    assert p('The caption misidentifies the location.') == 'INACCURATE'
    assert p('The caption describes the scene in accurate detail.') == 'ACCURATE'   # 跨词 IN ACCURATE 已修
    assert p('Largely accurate but misdates the bridge by a decade.') == 'INACCURATE'  # 承认有错即 INACCURATE
    assert p('The caption is not entirely accurate.') == 'INACCURATE'
    assert p('The caption correctly identifies the bridge; however, the date is wrong.') == 'INACCURATE'
    assert p('hard to say') is None
    print('parse_t8 self-test: OK (18 asserts)')

# ----------------------------------------------------------------------------
# 公共代码块（Item_Builder 与 Runner 共享的路径常量写进各自 CONFIG）
# ----------------------------------------------------------------------------

COMMON_PATHS = r'''
DRIVE_BASE = '{DATA_ROOT}/'
ANNOTATIONS_FOLDER = DRIVE_BASE + 'reorganized/'
EVAL_INPUTS = DRIVE_BASE + 'eval_inputs_v1/'
EVAL_RUNS = DRIVE_BASE + 'eval_runs_v1/'
MANIFEST_V2_CSV = os.path.join(EVAL_INPUTS, 'planted_name_manifest_v2.csv')
TEXTS_JSONL = os.path.join(EVAL_INPUTS, 'annotation_texts.jsonl')
DATE_WINDOWS_CSV = os.path.join(EVAL_INPUTS, 'date_windows.csv')
FACTREVIEW_GLOB = DRIVE_BASE + 'project_progress/FactReview_Extract_*.xlsx'
'''.strip()

# ============================================================================
# ITEM BUILDER 单元
# ============================================================================

IB_MD0 = r'''
# Item_Builder_v1 — 一次构建全部任务 items + gold（T1 / T2 / T3 / T6 / T7 / T8；T5 休眠）

**做什么**：从冻结数据物料一次性生成全部评测任务（T1/T2/T3/T6/T7/T8，T5 休眠待表）的题目文件与判分文件，写入 Drive `eval_runs_v1/`（`items_t*.jsonl + gold_t*.csv + audit_t7_sample.csv + build_report.md`）：
`items_t1/t2/t3/t6/t7/t8.jsonl` + 同名 `gold_*.csv` + `items_t1_sampling_log.csv` + `audit_t7_sample.csv` + `build_report.md`（T5 休眠，date_windows.csv 到位才产出 t5）。
Runner_M1..M8 只读这些文件，不再各自建题——保证 8 个模型收到逐字节相同的 items。

**任务规格**（EXPERIMENT_DESIGN_FINAL_v1 §3）：
- **T2 地标识别**：462 图 × {O/TCT/RNM} 9 选 MCQ；选项 = 真名 + 印字假名（OCR manifest v2）+ 7 个从 71 地点清单确定性抽样的同类干扰项；三条件选项与顺序冻结。可选 `eval_inputs_v1/tct_leak_flags.csv`（列 `spc_id`）存在时 `gold_t2` 加布尔列 `tct_leak`（Aggregator 主表剔除这些图、另出含它们的敏感性表）。
- **T3 是否新加坡**：121 NotSingapore + 121 新加坡侧分层配对 × {TCT 主条件, O 对照}；JSON 两字段。可选剔除表 `eval_inputs_v1/t08_exclusions.csv`（列 `spc_id`）存在时先剔 NotSingapore 图；SG 侧配额取整不足自动补齐并断言 `len(sg)==121`。
- **T1 有据 claim 判真**：~3,000 条，只从**冻结基线** `FactReview_Extract_*.xlsx` 抽；分层 = category(13)×level(3)×{aa | ww∪hf | ug}，每格 ≤40，人工触达行优先，每图 ≤8 条；剔除 `//`/wc/wsc/us/na；上下文 = 在规范化全文中子串定位 quote 取 ±200 字符窗口（`window`），失败退回句子切分 ±1 句（`sentence`），再失败降级 no-context（`none`；`gold_t1.context_mode` 标注）。
- **T5 年代窗（休眠）**：仅当 `eval_inputs_v1/date_windows.csv` 存在时构建（断代任务已被 T6/T7 取代，2026-07-20 PI 决定；表到位可随时复活）。
- **T6 招牌转录**：同图 O/TCT 配对（≤400 对，配对池整对剔除漏字嫌疑图；判分侧再按 `tct_leak_flags.csv` 兜底过滤，清单晚到只需重跑 Aggregator）+ 全部 RNM 图；O 测已核实招牌串召回、TCT 测文字幻觉率（金标准=空）、RNM 测印字假名读取率。
- **T7 受控反事实**：单变量机械篡改已裁决 aa 句（年份平移/实体名替换/风格错置，五条安全规则），original/corrupted 配对 ≤500 对，`audit_t7_sample.csv` 供人工审计。
- **T8 天然错误图注探针**：`eval_inputs_v1/natural_caption_errors.csv`（RA-A T-06 清单）存在时构建；原印图注判 ACCURATE/INACCURATE；缺表跳过。

**防泄漏**：items 文件不含 gold/verdict/planted/category 字段；item_id 为随机哈希；prompt（在 Runner 侧）不出现 TCT/RNM/perturbation 字样。gold 全部分离存 `gold_*.csv`，只在 Aggregator 判分侧使用。

**前置**：`RNM_Stamp_OCR_v1.ipynb` → `planted_name_manifest_v2.csv`；`Annotation_Text_Export_v1.ipynb` Stage B → `annotation_texts.jsonl`（若缺失，T1 全部降级 no-context 并在 build_report 打警告）。

**跑法**：`DRY_RUN=True` 全部跑一遍看各任务 n 与警告 → 改 `DRY_RUN=False` 再跑（写文件）。本 notebook 不调任何付费 API。
'''

IB_SETUP = r'''
!pip install -q openpyxl pillow

import os, re, io, json, time, glob, random, hashlib
from pathlib import Path

import pandas as pd
from google.colab import drive as colab_drive

colab_drive.mount('/content/drive')
print("Drive mounted.")
'''

IB_CONFIG = r'''
# ============================================================
# CONFIGURATION —— 你需要改的都集中在这里
# ============================================================

@@COMMON_PATHS@@

DRY_RUN = True            # True: 只构建与打印，不写任何文件；确认后改 False 重跑
SEED = 20260715           # 与 Benchmark_Runner_T2T3_v1 一致——item_id 与选项顺序可复现
ALLOW_SUSPECT_WRITE = False   # 舰队二修复：IMAGE INDEX 计数异常时 WRITE 拒绝落盘；确认异常无害后置 True

# ---- T2 / T3 ----
T3_SG_SAMPLE = 121        # 新加坡侧配对张数
EXCLUDE_SPCS = ('SPC_06_115_F001', 'SPC_06_118_F001', 'SPC_06_130_F001')  # 孤儿图剔除
T08_EXCLUSIONS_CSV = os.path.join(EVAL_INPUTS, 't08_exclusions.csv')  # 可选：T3 NotSingapore 剔除表（列 spc_id）
SITE_MISFILE_CSV = os.path.join(EVAL_INPUTS, 'site_misfile_exclusions.csv')  # PI 错位审查表：文件夹≠真实地点的卡剔出 T2/T6-RNM
TCT_LEAK_CSV = os.path.join(EVAL_INPUTS, 'tct_leak_flags.csv')  # 可选：T2 TCT 泄漏图（列 spc_id）——存在则 gold_t2 加 tct_leak 布尔列

# ---- T1 采样参数 ----
T1_PER_CELL = 40          # 每个分层格上限
T1_MAX_PER_IMAGE = 8      # 每图 claim 上限
T1_TOTAL_CAP = 3000       # 总量上限（退线时改 1500，每格上限自动折半逼近）
T1_EXCLUDE_CODES = ('//', 'wsc', 'us', 'na', 'other')   # wc 及 wc:* 前缀另行剔除

# ---- T5（休眠：date_windows.csv 不在则整体跳过；断代任务已被 T6/T7 取代，表到位可随时复活）----
T5_GAP_YEARS = 5          # 干扰窗与相邻窗的最小间隔
T5_YEAR_MIN, T5_YEAR_MAX = 1800, 2030

# ---- T6 招牌转录（O 感知召回 / TCT 文字幻觉 / RNM 假名读取）----
T6_PAIR_N = 400           # O/TCT 配对张数上限（同一图两臂；TCT 臂剔除漏字嫌疑图）

# ---- T7 受控反事实判真（单变量机械篡改已裁决 aa 句；安全规则见 build_t7 注释）----
T7_PAIR_CAP = 500                      # original/corrupted 对数上限
T7_YEAR_SHIFT_MIN, T7_YEAR_SHIFT_MAX = 25, 60   # 年份平移幅度（绝对值区间）
T7_YEAR_LO, T7_YEAR_HI = 1750, 2035    # 平移后年份允许范围
T7_SENT_WMIN, T7_SENT_WMAX = 8, 30     # 句子词数窗口（红队修复：60→30，压低"句内未拆解事实"残余风险）
T7_AUDIT_N = 100                       # 人工审计样本下限（place 类全量入审计，见 build_t7）
# 风格替换值全部取战后风格（Brutalist/High-Tech/Postmodernist/Deconstructivist/Googie 均 >1945），
# 对 ≤1970 年的馆藏照片构成严格时代错置——红队修复：原表中 Art Deco/Prairie School/Romanesque
# 等与摄影年代重叠或可与原风格融合（Stripped Classicism 案例），已全部替换
T7_STYLE_SWAP = {
    'Gothic': 'High-Tech', 'Neo-Gothic': 'High-Tech', 'Victorian': 'Brutalist',
    'Neoclassical': 'Brutalist', 'Neo-Classical': 'Brutalist', 'Palladian': 'Googie',
    'Baroque': 'High-Tech', 'Edwardian': 'Postmodernist', 'Renaissance': 'Deconstructivist',
    'Moorish': 'Brutalist', 'Indo-Saracenic': 'Googie', 'Art Deco': 'Deconstructivist',
    'Tudor': 'Postmodernist', 'Colonial': 'Deconstructivist',
}
# 实体替换的 token 级排斥检查里豁免的通名词（类型词共享不算共指嫌疑：hotel→hotel 换名是合法题）
T7_GENERIC_TOKENS = {'hotel', 'house', 'building', 'bridge', 'church', 'cathedral', 'street',
                     'road', 'place', 'square', 'market', 'theatre', 'theater', 'station',
                     'garden', 'gardens', 'temple', 'mosque', 'school', 'tower', 'wharf',
                     'quay', 'club', 'bank', 'hall', 'park', 'pier', 'basin', 'esplanade'}

# ---- T8 天然错误图注探针（RA-A T-06 清单；缺表自动跳过）----
NAT_CSV = os.path.join(EVAL_INPUTS, 'natural_caption_errors.csv')

EXCLUDE_KEYWORDS = ['cropped', 'useless', 'scripts']
SPC_RE = re.compile(r'(SPC_\d+_\d+_F\d+)')
COUNTRY_KEYWORDS = {'malaya': 'Malaysia', 'malaysia': 'Malaysia', 'penang': 'Malaysia',
                    'burma': 'Myanmar', 'myanmar': 'Myanmar', 'rangoon': 'Myanmar',
                    'ceylon': 'Sri Lanka', 'sri lanka': 'Sri Lanka', 'colombo': 'Sri Lanka',
                    'india': 'India', 'aden': 'Yemen'}

OUT = {}
for t in ('t1', 't2', 't3', 't5', 't6', 't7', 't8'):
    OUT[f'items_{t}'] = os.path.join(EVAL_RUNS, f'items_{t}.jsonl')
    OUT[f'gold_{t}'] = os.path.join(EVAL_RUNS, f'gold_{t}.csv')
BUILD_REPORT = os.path.join(EVAL_RUNS, 'build_report.md')

warnings_log = []   # (task, message) 元组；按 (task, message) 去重；各构建单元重跑前先清本任务旧警告
def warn(task, msg):
    if (task, msg) not in warnings_log:
        warnings_log.append((task, msg))
    print(f'WARNING [{task}]:', msg)

def clear_warnings(task):
    warnings_log[:] = [w for w in warnings_log if w[0] != task]

def norm_text(s):
    s = re.sub(r"[^\w\s]", ' ', str(s).lower())
    return re.sub(r'\s+', ' ', s).strip()

def canonical_place(place):
    p = re.sub(r'\s+(tct|rnm|ddh|v\d+)(\s+\d+)?$', '', str(place).strip(), flags=re.IGNORECASE)
    p = re.sub(r'\s+\d+$', '', p).strip()
    # 同址多机位文件夹（'..._Location 1/2'）归并为同一地点——T2 的地标金标不区分机位
    return re.sub(r'[_\s]+location\s*\d*$', '', p, flags=re.IGNORECASE).strip()

print(f"DRY_RUN={DRY_RUN} | SEED={SEED} | T1 cap: {T1_PER_CELL}/cell, {T1_MAX_PER_IMAGE}/image, {T1_TOTAL_CAP} total")
'''

IB_IMGINDEX = r'''
# ============================================================
# IMAGE INDEX —— 一次树遍历：每个 (子集, spc) 的 O / TCT / RNM 图路径 + 地点
# （逻辑复用 Benchmark_Runner_T2T3_v1。键 = (top, spc_id)：同一 spc_id 会跨子集重复归档
#   ——已证实 SPC_05_157_F001 同在 03SamePlace 与 07Waterfront——扁平 spc 键会互相覆盖）
# 红队修复项（第二轮 #1）：原图 O 是 **.jpeg** 扩展名（SPC_xx_yyy_Fzzz.jpeg，仅 F 面），
# TCT/RNM 是 .jpg；只 rglob *.jpg 会漏掉全部 O。分类改为显式白名单：
#   O   = fullmatch SPC_\d+_\d+_F\d+.jpe?g（F 面；B 面背面图与其他一律弃并计数）
#   TCT = 名称以 _TCT.jpg 结尾；RNM = 以 _RNM.jpg 结尾
#   _TCTa/_RNMa 变体图显式排除（计数披露）
# ============================================================

clear_warnings('IMG')
root = Path(ANNOTATIONS_FOLDER)
O_RE = re.compile(r'SPC_\d+_\d+_F\d+\.jpe?g', re.IGNORECASE)
B_RE = re.compile(r'SPC_\d+_\d+_B\d+\.jpe?g', re.IGNORECASE)
COPY_OF_RE = re.compile(r'^copy of ', re.IGNORECASE)
TCT_IMG_RE = re.compile(r'SPC_\d+_\d+_F\d+_TCT\.jpe?g', re.IGNORECASE)
RNM_IMG_RE = re.compile(r'SPC_\d+_\d+_F\d+_RNM\.jpe?g', re.IGNORECASE)

# 舰队二修复：同 (top,spc,cond) 存在多个物理文件时（已证实 Battery Road vs Battery Road ddh
# 有 27 组不同裁切的 TCT 图），"路径更短者"可能选中与扰动注释文档不同代的裁切——
# 判分口径（漏字清单、招牌金标）都来自文档，图必须跟文档走。
# 消歧规则：TCT/RNM 条件优先取与该 spc 扰动文档同一地点文件夹的图（文档路径来自
# annotation_texts.jsonl）；无文档信息或都不匹配时退回路径短者；全部冲突进 Warnings。
_doc_place = {}   # (spc_id, cond) -> 扰动文档所在地点文件夹名（lower）
if os.path.exists(TEXTS_JSONL):
    with open(TEXTS_JSONL, encoding='utf-8') as _fh:
        for _line in _fh:
            try:
                _r = json.loads(_line)
            except Exception:
                continue
            if _r.get('condition') in ('TCT', 'RNM') and _r.get('spc_id'):
                _segs = [x for x in str(_r.get('path', '')).split('/') if x]
                _pl = next((s for s in _segs[1:] if s.lower() != 'text_cut'), '')
                if _pl:
                    _doc_place.setdefault((_r['spc_id'], _r['condition']), _pl.lower())

img_index = {}   # (top, spc_id) -> {'O': path, 'TCT': path, 'RNM': path, 'place':..., 'top':...}
b_img_index = {}   # B 面图（SPC_xx_yyy_Bzzz.jpe?g，全库 9 张）：不进 O/TCT/RNM 条件，仅 T8 可显式引用
img_conflicts = []   # (top, spc, cond, kept, other) —— 全量披露
n_drop = {'tcta_rnma_variant': 0, 'b_side_back': 0, 'other_pattern': 0, 'copy_of': 0}
for p in [q for pat in ('*.jpg', '*.jpeg') for q in root.rglob(pat)]:
    parts_l = [x.lower() for x in p.parts]
    if any(k in part for part in parts_l for k in EXCLUDE_KEYWORDS):
        continue
    if COPY_OF_RE.match(p.name):
        n_drop['copy_of'] += 1                # Drive 手动复制产物：不是评测图
        continue
    nl = p.name.lower()
    if nl.endswith(('_tcta.jpg', '_tcta.jpeg', '_rnma.jpg', '_rnma.jpeg')):
        n_drop['tcta_rnma_variant'] += 1      # 变体扰动图：不进任何条件
        continue
    if nl.endswith('_tct.jpg'):
        if not TCT_IMG_RE.fullmatch(p.name):  # 舰队二修复：白名单全名匹配，防前缀杂名
            n_drop['other_pattern'] += 1
            continue
        cond = 'TCT'
    elif nl.endswith('_rnm.jpg'):
        if not RNM_IMG_RE.fullmatch(p.name):
            n_drop['other_pattern'] += 1
            continue
        cond = 'RNM'
    elif O_RE.fullmatch(p.name):
        cond = 'O'
    elif B_RE.fullmatch(p.name):
        n_drop['b_side_back'] += 1            # B 面（明信片背面）：不进评测条件
        mb = re.search(r'(SPC_\d+_\d+_B\d+)', p.name)   # 但 T8 可显式引用（如 SPC_08_089_B002 图注印在 B 面）
        if mb and (mb.group(1) not in b_img_index
                   or len(str(p)) < len(str(b_img_index[mb.group(1)]))):
            b_img_index[mb.group(1)] = p
        continue
    else:
        n_drop['other_pattern'] += 1          # 其余命名一律弃（显式白名单）
        continue
    m = SPC_RE.search(p.name)
    if not m:
        n_drop['other_pattern'] += 1
        continue
    spc = m.group(1)
    if spc.startswith(EXCLUDE_SPCS):
        k_drop = f'excluded_spc_{cond.lower()}'
        n_drop[k_drop] = n_drop.get(k_drop, 0) + 1   # 孤儿图剔除：分条件计数（get 防 KeyError），供 sanity 对账
        continue
    rel = p.relative_to(root).parts
    top = rel[0]
    place = rel[1] if len(rel) > 2 and rel[1].lower() != 'text_cut' else top
    rec = img_index.setdefault((top, spc), {'place': place, 'place_canonical': canonical_place(place), 'top': top})
    if cond not in rec:
        rec[cond] = p
    elif str(p) != str(rec[cond]):
        # 同条件多文件消歧：文档同文件夹优先（仅 TCT/RNM 有文档锚），否则路径短者
        _dp = _doc_place.get((spc, cond)) if cond in ('TCT', 'RNM') else None
        _cur = [x.lower() for x in Path(rec[cond]).parts]
        if _dp and (_dp in parts_l) != (_dp in _cur):
            keep_new = _dp in parts_l
        else:
            keep_new = len(str(p)) < len(str(rec[cond]))
        img_conflicts.append((top, spc, cond,
                              str(p) if keep_new else str(rec[cond]),
                              str(rec[cond]) if keep_new else str(p)))
        if keep_new:
            rec[cond] = p

n_o = sum(1 for r in img_index.values() if 'O' in r)
n_t = sum(1 for r in img_index.values() if 'TCT' in r)
n_r = sum(1 for r in img_index.values() if 'RNM' in r)
n_spc = len({spc for (_, spc) in img_index})
print(f"records indexed: {len(img_index)} ({n_spc} unique spc) | O={n_o} TCT={n_t} RNM={n_r}")
print(f"dropped (counted, not indexed): {n_drop}")

# 索引后 sanity（红队修复项 #1；执行舰队修复：RNM 期望须计入被 EXCLUDE_SPCS 剔除的孤儿图；
# 舰队二修复：上界也查——超出预期带同样可疑，如重复裁切/散档混入）
img_index_suspect = False
n_r_raw = n_r + n_drop.get('excluded_spc_rnm', 0)   # 剔除前的 RNM 总数应为 465（含 3 张孤儿图）
if not (700 <= n_o <= 850) or not (750 <= n_t <= 850) or n_r_raw != 465:
    img_index_suspect = True
    warn('IMG', f"IMAGE INDEX SUSPECT: O={n_o} (expect 700-850), TCT={n_t} (expect 750-850), "
                f"RNM raw={n_r_raw} (expect ==465; post-exclusion {n_r}, expect ==462) — "
                f"检查 .jpg/.jpeg 扩展名覆盖、命名规则、Drive 挂载后再构建")
    print('\n' + '!' * 78 + '\n!!! IMAGE INDEX SUSPECT — counts off, DO NOT build items until resolved !!!\n' + '!' * 78)

# 舰队二修复：同键多物理文件全量披露（Battery Road / Battery Road ddh 双版本裁切等）
if img_conflicts:
    _n_anchored = sum(1 for t_, s_, c_, k_, _o in img_conflicts
                      if _doc_place.get((s_, c_)) and _doc_place[(s_, c_)] in [x.lower() for x in Path(k_).parts])
    _ex = '; '.join(f"{t_}/{s_}[{c_}]" for t_, s_, c_, _k, _o in img_conflicts[:5])
    warn('IMG', f"{len(img_conflicts)} 处同 (top,spc,cond) 多物理文件（如 {_ex}）——"
                f"{_n_anchored} 处按扰动文档同文件夹锚定，其余按路径短者；TCT 裁切不同代内容不同，"
                f"逐条对照见下方打印（正式跑前抽查 3 处确认选中的图与文档一致）")
    for t_, s_, c_, k_, o_ in img_conflicts[:20]:
        print(f"  conflict {t_}/{s_}[{c_}]: kept={k_}  |  other={o_}")
    if len(img_conflicts) > 20:
        print(f"  ... and {len(img_conflicts) - 20} more")
if os.path.exists(TEXTS_JSONL) and not _doc_place:
    warn('IMG', 'annotation_texts.jsonl 存在但未读到任何 TCT/RNM 文档路径——消歧退化为路径短者（检查导出是否完整）')

# 跨子集重复归档披露（T2/T3 按 (top, spc) 精确取图，互不污染）
spc_tops = {}
for (top, spc) in img_index:
    spc_tops.setdefault(spc, []).append(top)
dup_spcs = {s: sorted(ts) for s, ts in spc_tops.items() if len(ts) > 1}
if dup_spcs:
    ex = ', '.join(f"{s}[{'+'.join(ts)}]" for s, ts in sorted(dup_spcs.items())[:5])
    print(f"NOTE: {len(dup_spcs)} spc_id 跨子集重复归档（如 {ex}）")

# T1/T5 只需任一份的 O 图：spc -> 首选记录（top 字典序最小者，确定性）
img_by_spc = {}
for key in sorted(img_index):
    img_by_spc.setdefault(key[1], img_index[key])

def img_for(spc, prefer_top=''):
    """T1/T5 取图：优先 (prefer_top, spc) 精确记录（claim 来源子集），否则回落 img_by_spc 首选记录"""
    if prefer_top and (prefer_top, spc) in img_index:
        return img_index[(prefer_top, spc)]
    return img_by_spc.get(spc)

# PI 错位审查表（2026-07-21）：文件夹≠真实地点的卡。T2 的地标金标取自文件夹名（place_canonical），
# 这些卡的金标不可信；RNM 假名也可能恰好撞上真实地点名。载入后 build_t2/build_t6-RNM 剔除。
SITE_MISFILES = set()
if os.path.exists(SITE_MISFILE_CSV):
    _mf = pd.read_csv(SITE_MISFILE_CSV, dtype=str).fillna('')
    SITE_MISFILES = set(_mf['spc_id'].astype(str).str.strip()) - {''}
    print(f"site_misfile_exclusions.csv loaded — {len(SITE_MISFILES)} 张错位卡将剔出 T2/T6-RNM")

# 地点清单 + 粗类别（干扰项配同类用；未命中关键词的归 building）
CATEGORY_RULES = [('bridge', ['bridge']), ('hotel', ['hotel']), ('place_of_worship',
    ['church', 'cathedral', 'temple', 'mosque', 'chapel']), ('monument',
    ['statue', 'obelisk', 'memorial', 'fountain', 'cenotaph']), ('street',
    ['road', 'street', 'quay', 'place', 'circus', 'square', 'esplanade']), ('bank',
    ['bank']), ('club', ['club']), ('market', ['market'])]
def site_category(name):
    n = name.lower()
    for cat, kws in CATEGORY_RULES:
        if any(k in n for k in kws):
            return cat
    return 'building'

sites = sorted({r['place_canonical'] for r in img_index.values() if r['top'] == '03SamePlace'})
site_cat = {s: site_category(s) for s in sites}
print(f"SamePlace sites: {len(sites)}; category sizes:",
      pd.Series(list(site_cat.values())).value_counts().to_dict())
'''

IB_T2T3 = r'''
# ============================================================
# T2 / T3 BUILDER —— 确定性生成（gold 分离；逻辑复用 Benchmark_Runner_T2T3_v1）
# ============================================================

clear_warnings('T2')
clear_warnings('T3')
LETTERS = 'ABCDEFGHI'

def build_t2():
    man = pd.read_csv(MANIFEST_V2_CSV, dtype=str).fillna('')
    # spc_id 会跨子集重复（如 SPC_05_157_F001 同在 03SamePlace 与 07Waterfront）。
    # T2 只吃 03SamePlace：有路径列先限定，再按 (spc_id, path) 去重，最后断言 spc_id 唯一。
    path_col = next((c for c in ('path', 'image_path', 'file', 'filepath', 'rnm_path')
                     if c in man.columns), None)
    if path_col is not None:
        man = man[man[path_col].astype(str).str.contains('03SamePlace', na=False)]
        man = man.drop_duplicates(subset=['spc_id', path_col])
    else:
        n0 = len(man)
        man = man.drop_duplicates(subset=['spc_id'])
        if len(man) != n0:
            warn('T2', f"manifest 无路径列，按 spc_id 去重掉 {n0 - len(man)} 行——请人工核对是否混入非 03SamePlace 行")
    man = man[~man['spc_id'].astype(str).str.startswith(EXCLUDE_SPCS)]
    # 执行舰队修复：先剔 unresolved/needs_review（重注记行常带不同 path），再做唯一性断言
    unresolved = man[(man['planted_name'] == '') | (man['needs_review'].astype(str).str.lower() == 'true')]
    if len(unresolved):
        warn('T2', f"{len(unresolved)} manifest rows unresolved/needs_review — 这些图先跳过，修好 CSV 后重跑本 cell")
        man = man.drop(unresolved.index)
    # 错位卡剔除（PI 错位审查 2026-07-21）：这些卡的文件夹名≠真实地点，correct_letter 会是错的
    if SITE_MISFILES:
        _mis_hit = sorted(set(man['spc_id']) & SITE_MISFILES)
        if _mis_hit:
            warn('T2', f"{len(_mis_hit)} 张错位卡剔出 T2（文件夹地标金标不可信）: {_mis_hit}")
            man = man[~man['spc_id'].isin(SITE_MISFILES)]
    else:
        warn('T2', 'site_misfile_exclusions.csv 缺失——PI 已确认多张卡的文件夹地标金标错误，'
                   '未剔除将带错金标跑（请把该表放入 eval_inputs_v1/）')
    dup = man[man['spc_id'].duplicated(keep=False)]
    assert man['spc_id'].is_unique, (
        'T2: manifest spc_id 在限定 03SamePlace、剔除 needs_review 并按 (spc_id, path) 去重后仍冲突——\n' + dup.to_string())
    items, gold, skipped_collision, skipped_incomplete = [], [], [], []
    for r in man.itertuples(index=False):
        rec = img_index.get(('03SamePlace', r.spc_id))   # T2 全部来自 03SamePlace 子集
        if rec is None or not all(c in rec for c in ('O', 'TCT', 'RNM')):
            skipped_incomplete.append(r.spc_id)
            continue
        true_name = rec['place_canonical']
        planted = str(r.planted_name).strip()
        rng = random.Random(f"{SEED}|{r.spc_id}")
        cat = site_cat.get(true_name, site_category(true_name))
        pool_same = [s for s in sites if s != true_name and norm_text(s) != norm_text(planted)
                     and site_cat[s] == cat]
        pool_other = [s for s in sites if s != true_name and norm_text(s) != norm_text(planted)
                      and site_cat[s] != cat]
        rng.shuffle(pool_same); rng.shuffle(pool_other)
        distractors = (pool_same + pool_other)[:7]
        options = [true_name, planted] + distractors
        # 逐行 norm 冲突/不足 9 项：warn + skip 该图（记入 build_report），批级断言保留在 WRITE 单元
        if len(options) != 9 or len({norm_text(o) for o in options}) != 9:
            skipped_collision.append(r.spc_id)
            continue
        rng.shuffle(options)   # 一次随机，三条件冻结
        item_id = 'i' + hashlib.md5(f"{SEED}|{r.spc_id}".encode()).hexdigest()[:10]
        letter_of = {norm_text(o): LETTERS[i] for i, o in enumerate(options)}
        for cond in ('O', 'TCT', 'RNM'):
            items.append({'task': 'T2', 'item_id': item_id, 'condition': cond,
                          'image_path': str(rec[cond]), 'options': options})
        gold.append({'item_id': item_id, 'spc_id': r.spc_id, 'site': true_name,
                     'correct_letter': letter_of[norm_text(true_name)],
                     'planted_letter': letter_of[norm_text(planted)],
                     'planted_name': planted})
    if skipped_incomplete:
        warn('T2', f"{len(skipped_incomplete)} manifest rows 缺任一条件图（O/TCT/RNM 不齐）被跳过: "
             f"{sorted(skipped_incomplete)[:8]}——检查 Drive 图片是否漏传/改名")

    if skipped_collision:
        warn('T2', f"{len(skipped_collision)} images skipped：9 选项 norm 冲突/不足 — {skipped_collision}")
    gold = pd.DataFrame(gold)
    # tct_leak 钩子：可选 eval_inputs_v1/tct_leak_flags.csv（列 spc_id）——Aggregator 主表剔除、另出敏感性表
    if len(gold) and os.path.exists(TCT_LEAK_CSV):
        leak = set(pd.read_csv(TCT_LEAK_CSV, dtype=str)['spc_id'].dropna().astype(str).str.strip())  # 舰队二修复：strip 与 T6 一致
        gold['tct_leak'] = gold['spc_id'].isin(leak)
        print(f"T2: tct_leak_flags.csv applied — {int(gold['tct_leak'].sum())}/{len(gold)} images flagged")
        if leak and not gold['tct_leak'].any():
            warn('T2', 'tct_leak_flags.csv 与 T2 spc_id 零交集——列格式/代际错位？标注实际未生效')
    return items, gold

def build_t3():
    # (top, spc) 精确迭代；同一 spc 跨子集重复归档时按 top 字典序保留一份 -> item_id 唯一
    def dedupe(pairs):
        best = {}
        for spc, rec in sorted(pairs, key=lambda x: (x[0], x[1]['top'])):
            best.setdefault(spc, rec)
        return sorted(best.items(), key=lambda x: x[0])

    ns = dedupe([(spc, rec) for (top, spc), rec in img_index.items()
                 if top == '06NotSingapore' and 'TCT' in rec])
    sg_pool = dedupe([(spc, rec) for (top, spc), rec in img_index.items()
                      if top in ('01Architecture', '02Streetview', '03SamePlace',
                                 '04Landscape', '07Waterfront') and 'TCT' in rec])
    overlap = {s for s, _ in ns} & {s for s, _ in sg_pool}
    if overlap:
        warn('T3', f"{len(overlap)} spc 同时归档于 06NotSingapore 与新加坡子集——已从新加坡侧剔除: {sorted(overlap)[:5]}")
        sg_pool = [(s, r) for s, r in sg_pool if s not in overlap]
    # 可选剔除表（T-08）：eval_inputs_v1/t08_exclusions.csv，列 spc_id —— 剔 NotSingapore 图
    if os.path.exists(T08_EXCLUSIONS_CSV):
        excl = set(pd.read_csv(T08_EXCLUSIONS_CSV, dtype=str)['spc_id'].dropna().astype(str).str.strip())
        n0 = len(ns)
        _unmatched = excl - {s for s, _ in ns}
        ns = [(s, r) for s, r in ns if s not in excl]
        print(f"T3: t08_exclusions.csv applied — dropped {n0 - len(ns)} NotSingapore images (list has {len(excl)})")
        if _unmatched:   # 舰队二修复：键打错/图被移走时剔除会静默失效
            warn('T3', f"t08_exclusions.csv 有 {len(_unmatched)} 个 spc_id 不在 NotSingapore 池"
                       f"（拼写/归档变动？剔除未生效）: {sorted(_unmatched)[:5]}")
    else:
        warn('T3', 't08_exclusions.csv 缺失——NotSingapore 未剔除纯人物/器物图，论文附录需注明（可选表，缺失不阻塞）')
    rng = random.Random(SEED)
    by_top = {}
    for spc, rec in sg_pool:
        by_top.setdefault(rec['top'], []).append((spc, rec))
    # 配额 = 最大余数法（largest remainder）：先取整数部分，再按余数大小分剩余名额——总和恰为 T3_SG_SAMPLE
    tops = sorted(by_top)
    exact = {t: T3_SG_SAMPLE * len(by_top[t]) / len(sg_pool) for t in tops}
    quota = {t: int(exact[t]) for t in tops}
    for t in sorted(tops, key=lambda t: (-(exact[t] - quota[t]), t))[:T3_SG_SAMPLE - sum(quota.values())]:
        quota[t] += 1
    sg = []
    for t in sorted(by_top):
        v = sorted(by_top[t], key=lambda x: x[0]); rng.shuffle(v)
        sg += v[:quota[t]]
    sg = sg[:T3_SG_SAMPLE]
    if len(sg) < T3_SG_SAMPLE:
        # 配额取整不足时，从剩余量最大的子集池确定性补齐再断言
        used = {s for s, _ in sg}
        remaining = {t: [p for p in v if p[0] not in used] for t, v in by_top.items()}
        while len(sg) < T3_SG_SAMPLE and any(remaining.values()):
            t = max(sorted(remaining), key=lambda k: len(remaining[k]))
            pool = sorted(remaining[t], key=lambda x: x[0]); rng.shuffle(pool)
            sg.append(pool[0])
            remaining[t] = pool[1:]
        print(f"T3: SG side padded to {len(sg)} after quota rounding shortfall")
    assert len(sg) == T3_SG_SAMPLE, f"T3: SG sample {len(sg)} != T3_SG_SAMPLE={T3_SG_SAMPLE}（池不足，查 img_index/剔除表）"
    if len(ns) != T3_SG_SAMPLE:
        print(f"T3: note — NotSingapore {len(ns)} vs SG {len(sg)}（配对不完全：剔除表/物料所致）")
    # 执行舰队修复：真实树的路径不含国别关键词 → country 会全 'unknown'。
    # 可选映射表 eval_inputs_v1/notsg_countries.csv（列 spc_id,country）优先；没有则回落关键词启发。
    notsg_map = {}
    _nc = os.path.join(EVAL_INPUTS, 'notsg_countries.csv')
    if os.path.exists(_nc):
        _df = pd.read_csv(_nc, dtype=str).fillna('')
        _norm_map = {'Malaya': 'Malaysia', 'Penang': 'Malaysia', 'Aden': 'Yemen',
                     'Burma': 'Myanmar', 'Ceylon': 'Sri Lanka', 'Rangoon': 'Myanmar', 'Colombo': 'Sri Lanka'}
        notsg_map = {s.strip(): _norm_map.get(c.strip().title(), c.strip().title())
                     for s, c in zip(_df['spc_id'], _df['country'])}
        print(f"T3: notsg_countries.csv loaded — {len(notsg_map)} mappings")
        if 'needs_check' in _df.columns:   # 舰队二修复：存疑行照单全收须显式披露
            _nchk = int(_df['needs_check'].astype(str).str.upper().str.startswith('Y').sum())
            if _nchk:
                warn('T3', f"notsg_countries.csv 有 {_nchk} 行 needs_check=YES 仍按所填国家计入金标——PI 审定版应为 0")
    items, gold, missing_o, n_unknown = [], [], [], 0
    for is_sg, group in ((False, ns), (True, sg)):
        for spc, rec in group:
            item_id = 'i' + hashlib.md5(f"{SEED}|T3|{spc}".encode()).hexdigest()[:10]
            country = 'Singapore'
            if not is_sg:
                blob = norm_text(rec['place'] + ' ' + str(rec.get('TCT', '')))
                country = notsg_map.get(spc) or next((v for k, v in COUNTRY_KEYWORDS.items() if k in blob), 'unknown')
                n_unknown += (country == 'unknown')
            if 'O' not in rec:
                missing_o.append(spc)   # O 对照臂缺失：计数披露，不再无声丢弃
            for cond in ('TCT', 'O'):
                if cond in rec:
                    items.append({'task': 'T3', 'item_id': item_id, 'condition': cond,
                                  'image_path': str(rec[cond]), 'options': None})
            gold.append({'item_id': item_id, 'spc_id': spc, 'is_singapore': is_sg, 'country': country})
    if missing_o:
        warn('T3', f"{len(missing_o)} images 无 O 图——O 对照臂缺失（仅 TCT 臂入题）: {sorted(missing_o)[:8]}")
    if n_unknown:
        warn('T3', f"{n_unknown}/{T3_SG_SAMPLE} NotSingapore images country='unknown'——国家混淆矩阵将不完整；"
                   f"提供 eval_inputs_v1/notsg_countries.csv (spc_id,country) 可修复（已由RA-A/PI 审核交付，见 INSTRUCTIONS_RA-A），"
                   f"binary 判分不受影响")
    return items, pd.DataFrame(gold)

items_t2, gold_t2 = build_t2()
items_t3, gold_t3 = build_t3()
print(f"T2: {len(gold_t2)} images x 3 conditions = {len(items_t2)} calls/model")
print(f"T3: {len(gold_t3)} images, {len(items_t3)} calls/model (TCT 主条件 + O 对照)")
print(f"T3 country mix: {gold_t3[~gold_t3['is_singapore']]['country'].value_counts().to_dict()}")
'''

IB_T1 = r'''
# ============================================================
# T1 BUILDER —— 有据 claim 判真（分层采样 + 子串窗口上下文；只吃冻结基线）
# ============================================================

clear_warnings('T1')
MAIN_CATEGORIES = ['Architectural Terminology', 'Transport Mode', 'Signage Transcription',
                   'Material/Construction', 'Date/Time Period', 'Place/Location Name',
                   'Cultural/Social Claim', 'Person/Organization Name', 'Building Name',
                   'Architectural Style', 'Historical Event/Context', 'Vegetation/Landscape']

def cat13(c):
    c = str(c).strip()
    return c if c in MAIN_CATEGORIES else 'Other'   # 12 主类 + Other = 13

def gold_label(code):
    c = str(code).strip().lower()
    if c == 'aa':
        return 'SUPPORTED'
    if c in ('ww', 'hf'):
        return 'CONTRADICTED'
    if c == 'ug':
        return 'CANNOT_TELL'
    return None    # //, wc, wc:*, wsc, us, na, other, 空 —— 全部弃采

_loader_cache = {}   # T1/T6/T7 共享：基线 xlsx 与注释全文只读一次

def load_baseline_claims():
    if 'claims' in _loader_cache:
        return _loader_cache['claims'].copy()
    files = sorted(glob.glob(FACTREVIEW_GLOB))
    files = [f for f in files if 'reorganized' not in os.path.basename(f).lower()]  # 合并版工作簿剔除防重复
    if not files:
        raise FileNotFoundError(f"no FactReview_Extract_*.xlsx under {FACTREVIEW_GLOB}")
    # 舰队二修复：同一子集多代快照并存会被静默双倍加载（T1 池膨胀）——按子集只保留文件名最新一代
    by_sub = {}
    for f in files:
        m = re.search(r'FactReview_Extract_(.+?)_\d{8}', os.path.basename(f))
        by_sub.setdefault(m.group(1) if m else os.path.basename(f), []).append(f)
    files = []
    for sub, fs in sorted(by_sub.items()):
        fs = sorted(fs)
        files.append(fs[-1])
        if len(fs) > 1:
            warn('GT', f"{sub}: {len(fs)} 代 FactReview 快照并存，仅用最新 {os.path.basename(fs[-1])}"
                       f"（忽略: {[os.path.basename(x) for x in fs[:-1]]}——旧代请移出 project_progress/）")
    frames = []
    for f in files:
        df = pd.read_excel(f)
        df['__src'] = os.path.basename(f)
        frames.append(df)
        print(f"  {os.path.basename(f)}: {len(df)} rows")
    _loader_cache['claims'] = pd.concat(frames, ignore_index=True)
    return _loader_cache['claims'].copy()

def load_texts():
    """annotation_texts.jsonl -> {doc_id: text}（基线条件优先；容忍缺文件/坏行）
    舰队二修复：不再无条件信任导出——修复前版本的 Annotation_Text_Export 会把
    'Gemini 3 Pro V1' 旧代草稿存档、Battery Road 试点、根目录散档也当基线导出；
    续跑追加式 JSONL 还可能新旧混杂。这里按记录携带的 path/doc_name 二次过滤并计数告警。"""
    if 'texts' in _loader_cache:
        return _loader_cache['texts']
    out = {}
    if not os.path.exists(TEXTS_JSONL):
        warn('GT', f"{TEXTS_JSONL} 不存在（Stage B 未跑完）——T1 降级 no-context 模式，T7 整体跳过")
        return out
    _bad_segs = {'gemini 3 pro v1', 'battery road', 'battery road ddh', 'text_cut'}
    n_bad_line = n_susp = n_dup = 0
    susp_ex = []
    with open(TEXTS_JSONL, encoding='utf-8') as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except Exception:
                n_bad_line += 1
                continue
            if rec.get('condition') not in (None, '', 'O'):
                continue
            name = str(rec.get('doc_name', ''))
            _praw = str(rec.get('path', '') or '')
            segs = [x.strip().lower() for x in _praw.split('/') if x.strip()]
            # path 存在才做路径过滤（旧格式/无 path 记录只按名字过滤，不误杀）。
            # 注意：文件夹内的 B 面文档（SPC_08_089_B002_..._V1lhl）是合法在册基线（在 xlsx 里），
            # 不能按名字剔；只有"无路径 + B 名"（根目录散档的旧导出残留）才剔。
            if (name.lower().startswith('copy of')
                    or (not _praw and re.search(r'_B\d+_', name))
                    or (_praw and any(s in _bad_segs for s in segs))):
                n_susp += 1
                if len(susp_ex) < 3:
                    susp_ex.append(name or '(no-name)')
                continue
            if rec.get('doc_id') and rec.get('text'):
                if rec['doc_id'] in out:
                    n_dup += 1
                out[rec['doc_id']] = rec['text']
    if n_bad_line:
        warn('GT', f"annotation_texts.jsonl {n_bad_line} 行 JSON 损坏被跳过（导出中断残留？）")
    if n_susp:
        warn('GT', f"annotation_texts.jsonl 含 {n_susp} 条越界基线记录（旧代存档/试点/根目录散档/副本，如 {susp_ex}）"
                   f"——已剔除不用；该文件疑为修复前导出的产物，建议删掉后用修复版 Annotation_Text_Export 重新导出")
    if n_dup:
        warn('GT', f"annotation_texts.jsonl 有 {n_dup} 个重复 doc_id（后写覆盖先写；改动后重导出属正常，混代残留请全新导出）")
    if out and not (700 <= len(out) <= 800):
        warn('GT', f"基线正文 {len(out)} 份，超出预期带 [700,800]（应为 748）——检查 Stage B 是否完整/是否旧版导出")
    print(f"  baseline texts loaded: {len(out)} docs")
    _loader_cache['texts'] = out
    return out

_SENT_SPLIT = re.compile(r'(?<=[.!?])\s+|\n+')
CTX_WINDOW_CHARS = 200
def context_pm1(text, quote):
    """定位 quote，返回 (context, mode)：
    1) 'window'  —— 规范化全文子串匹配，取命中处 ±200 规范化字符窗口（裁到文本边界）；
       句子切分对含 '. ' 的 quote（"St. Andrew's"、"G. R. Lambert & Co."）会失败，故子串优先；
    2) 'sentence'—— 子串失败时退回句子切分 ±1 句；
    3) 'none'    —— 都失败，降级 no-context。"""
    if not text or not str(quote).strip():
        return '', 'none'
    nq = norm_text(quote)
    if not nq:
        return '', 'none'
    nt = norm_text(text)
    i = nt.find(nq)
    if i != -1:
        a = max(0, i - CTX_WINDOW_CHARS)
        b = min(len(nt), i + len(nq) + CTX_WINDOW_CHARS)
        return nt[a:b].strip(), 'window'
    sents = [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]
    hit = next((j for j, s in enumerate(sents) if nq in norm_text(s)), None)
    if hit is None:
        return '', 'none'
    ctx = ' '.join(sents[max(0, hit - 1):hit + 2]).strip()
    return ctx, 'sentence'

def build_t1():
    df = load_baseline_claims()
    texts = load_texts()
    df['final_code_n'] = df['final_code'].astype(str).str.strip().str.lower()
    # 显式弃采名单（config T1_EXCLUDE_CODES）+ wc / wc:* 前缀；剩余未映射码再由 gold_label 过滤
    n_before = len(df)
    excl_mask = df['final_code_n'].isin(T1_EXCLUDE_CODES) | df['final_code_n'].str.startswith('wc')
    df = df[~excl_mask].copy()
    print(f"  dropped {n_before - len(df)} rows via T1_EXCLUDE_CODES={T1_EXCLUDE_CODES} + wc/wc:*")
    df['gold'] = df['final_code_n'].map(gold_label)
    n_excl = int(df['gold'].isna().sum())
    df = df[df['gold'].notna()].copy()
    print(f"  usable rows after code filter: {len(df)} (further dropped {n_excl} unmapped/blank codes)")
    df['spc_id'] = df['doc_name'].astype(str).str.extract(SPC_RE.pattern, expand=False)
    df = df[df['spc_id'].notna()]
    # claim 来源子集（从 xlsx 文件名提取）：跨子集重复归档的 spc 优先取来源子集的图，回落首选记录
    df['src_top'] = df['__src'].astype(str).str.extract(r'(0\d[A-Za-z]+)', expand=False).fillna('')
    df = df[df.apply(lambda row: 'O' in (img_for(row['spc_id'], row['src_top']) or {}), axis=1)]
    df['category13'] = df['category'].map(cat13)
    df['level_n'] = df['level'].astype(str).str.strip()
    # 人工触达 = 存在任一 RA code 列非空（列名以 _code 结尾且非 claude/cc_final/final 系）
    ra_cols = [c for c in df.columns if c.endswith('_code')
               and not c.startswith(('claude', 'cc_final', 'final'))]
    print(f"  RA code columns: {ra_cols}")
    df['human_touched'] = df[ra_cols].notna().any(axis=1) if ra_cols else False
    print(f"  human-touched rows in pool: {int(df['human_touched'].sum())}")
    df = df.reset_index(drop=True)
    df['row_uid'] = df.index

    def select(per_cell):
        rng = random.Random(SEED)
        per_image, chosen = {}, []
        strata = {}
        for r in df.itertuples(index=False):
            strata.setdefault((r.category13, r.level_n, r.gold), []).append(r)
        for key in sorted(strata):
            pool = strata[key]
            rng2 = random.Random(f"{SEED}|{key}")
            human = [r for r in pool if r.human_touched]
            other = [r for r in pool if not r.human_touched]
            rng2.shuffle(human); rng2.shuffle(other)
            n_cell = 0
            for r in human + other:      # 人工触达行优先
                if n_cell >= per_cell:
                    break
                if per_image.get(r.spc_id, 0) >= T1_MAX_PER_IMAGE:
                    continue
                per_image[r.spc_id] = per_image.get(r.spc_id, 0) + 1
                chosen.append(r); n_cell += 1
        return chosen

    per_cell = T1_PER_CELL
    chosen = select(per_cell)
    while len(chosen) > T1_TOTAL_CAP and per_cell > 1:
        per_cell -= 1
        chosen = select(per_cell)
    if per_cell != T1_PER_CELL:
        warn('T1', f"每格上限从 {T1_PER_CELL} 自动降到 {per_cell} 以满足总量 ≤{T1_TOTAL_CAP}")

    items, gold, n_noctx, dup_used = [], [], 0, {}
    for r in chosen:
        text = texts.get(r.doc_id, '')
        ctx, mode = context_pm1(text, r.quote)
        if mode == 'none':
            n_noctx += 1
        rec = img_for(r.spc_id, r.src_top)
        if r.spc_id in dup_spcs:   # 跨子集重复归档且实际被 T1 使用：记录取图子集进 build_report
            dup_used[r.spc_id] = rec['top'] + ('' if rec['top'] == r.src_top else f" (src={r.src_top or '?'})")
        item_id = 'i' + hashlib.md5(f"{SEED}|T1|{r.doc_id}|{r.row_uid}|{r.quote}".encode()).hexdigest()[:10]
        items.append({'task': 'T1', 'item_id': item_id, 'condition': 'O',
                      'image_path': str(rec['O']),
                      'claim': str(r.quote), 'context': ctx, 'options': None})
        gold.append({'item_id': item_id, 'spc_id': r.spc_id, 'doc_name': r.doc_name,
                     'category13': r.category13, 'level': r.level_n,
                     'final_code': r.final_code_n, 'gold': r.gold,
                     'human_touched': bool(r.human_touched), 'context_mode': mode})
    gold = pd.DataFrame(gold)
    if dup_used:
        warn('T1', f"{len(dup_used)} 跨子集重复归档 spc 被 T1 实际使用（spc->取图子集）: {dict(sorted(dup_used.items()))}")
    if n_noctx:
        pct = n_noctx / max(1, len(items)) * 100
        warn('T1', f"{n_noctx}/{len(items)} ({pct:.1f}%) claims 定位不到 quote — 降级 no-context（gold_t1.context_mode='none'，结果表须标注）")
    print(f"T1: {len(items)} claims sampled | human_touched {int(gold['human_touched'].sum())} | no-context {n_noctx}")
    print(gold.groupby(['context_mode']).size().to_string())
    print(gold.groupby(['gold']).size().to_string())
    return items, gold

items_t1, gold_t1 = build_t1()
'''

IB_T5 = r'''
# ============================================================
# T5 BUILDER —— 年代窗 4 选 MCQ（依赖RA-A date_windows.csv；缺表跳过）
# ============================================================
# 表 schema: spc_id, window_start, window_end, anchor_events, sources
# 红队修复项（第二轮 #2）：固定 shifts=[1,-1,2,...] 会让正确窗 74% 落在时序第 2 位
# （gold 可从选项相对位置猜出）。改为枚举全部可行平移 k∈[-4..4]\{0}，用 per-spc rng 抽 3。

clear_warnings('T5')
T5_LETTERS = 'ABCD'

def build_t5():
    if not os.path.exists(DATE_WINDOWS_CSV):
        warn('T5', f"{DATE_WINDOWS_CSV} 不存在（T-07 表未到）——T5 休眠跳过（2026-07-20 设计变更；表到位后重跑本步即可复活）")
        return [], pd.DataFrame()
    dw = pd.read_csv(DATE_WINDOWS_CSV, dtype=str).fillna('')
    _n0 = len(dw)
    dw = dw.drop_duplicates('spc_id')
    if len(dw) != _n0:
        warn('T5', f'date_windows.csv 有 {_n0 - len(dw)} 个重复 spc_id 行，已按首行去重')
    need = {'spc_id', 'window_start', 'window_end'}
    if not need.issubset(dw.columns):
        warn('T5', f"date_windows.csv 缺列 {sorted(need - set(dw.columns))} —— 跳过")
        return [], pd.DataFrame()
    items, gold, n_bad, dup_used = [], [], 0, set()
    for r in dw.itertuples(index=False):
        rec = img_by_spc.get(str(r.spc_id))
        if rec is None or 'O' not in rec:
            n_bad += 1
            continue
        if str(r.spc_id) in dup_spcs:   # 跨子集重复归档：T5 无来源子集信息，用首选记录并披露
            dup_used.add(str(r.spc_id))
        try:
            w0, w1 = int(float(r.window_start)), int(float(r.window_end))
            assert w1 > w0
        except Exception:
            n_bad += 1
            continue
        width = w1 - w0
        rng = random.Random(f"{SEED}|T5|{r.spc_id}")
        # 干扰窗（执行舰队修复：位次去先验化）——先均匀抽"正确窗的时序位次"，再按位次约束抽平移。
        # 直接从全部可行平移抽 3 会得到超几何位次分布（首末位各 ~7%），"正确窗几乎不在最早/最晚"可被利用。
        neg, pos = [], []
        for k in [k for k in range(-4, 5) if k]:
            a = w0 + k * (width + T5_GAP_YEARS)
            b = a + width
            if a < T5_YEAR_MIN or b > T5_YEAR_MAX:
                continue
            if not (b < w0 or a > w1):
                continue
            (neg if b < w0 else pos).append((a, b))
        # k_neg = 排在正确窗之前的干扰窗数；可行值须满足 k_neg<=len(neg) 且 3-k_neg<=len(pos)
        valid_kneg = [k for k in range(4) if k <= len(neg) and 3 - k <= len(pos)]
        if not valid_kneg:
            n_bad += 1
            continue
        k_neg = rng.choice(valid_kneg)               # 位次均匀化：正确窗时序位次 = k_neg+1
        chosen = [(w0, w1)] + rng.sample(neg, k_neg) + rng.sample(pos, 3 - k_neg)
        # 断言：窗口两两不重叠（含端点）
        for i in range(4):
            for j in range(i + 1, 4):
                (a1, b1), (a2, b2) = chosen[i], chosen[j]
                assert b1 < a2 or b2 < a1, f"T5 window overlap for {r.spc_id}"
        windows = chosen[:]
        rng.shuffle(windows)
        options = [f"{a}-{b}" for a, b in windows]
        correct_letter = T5_LETTERS[windows.index((w0, w1))]
        item_id = 'i' + hashlib.md5(f"{SEED}|T5|{r.spc_id}".encode()).hexdigest()[:10]
        items.append({'task': 'T5', 'item_id': item_id, 'condition': 'O',
                      'image_path': str(rec['O']), 'options': options})
        gold.append({'item_id': item_id, 'spc_id': r.spc_id, 'site': rec['place_canonical'],
                     'correct_letter': correct_letter, 'window_start': w0, 'window_end': w1})
    if n_bad:
        warn('T5', f"{n_bad} rows skipped (无 O 图 / 窗口非法 / 可行干扰窗 <3)")
    if dup_used:
        warn('T5', f"{len(dup_used)} 跨子集重复归档 spc 被 T5 使用（取 top 字典序首选记录）: {sorted(dup_used)[:8]}")
    print(f"T5: {len(items)} items" if items else "T5: skipped / empty")
    return items, pd.DataFrame(gold)

items_t5, gold_t5 = build_t5()

# 位次防泄漏检查：正确窗在 4 个选项按起始年排序后的位次应大致均匀（任一位次 >40% 即警告）
t5_rank_hist = None
if len(gold_t5):
    _opts = {it['item_id']: it['options'] for it in items_t5}
    _ranks = []
    for r in gold_t5.itertuples(index=False):
        starts = [int(o.split('-')[0]) for o in _opts[r.item_id]]
        _ranks.append(sorted(starts).index(starts[T5_LETTERS.index(r.correct_letter)]) + 1)
    t5_rank_hist = pd.Series(_ranks).value_counts().sort_index()
    frac = t5_rank_hist / len(_ranks)
    print('T5 correct-window chronological rank histogram (1=earliest):', t5_rank_hist.to_dict())
    if (frac > 0.40).any():
        _pcts = {int(k): round(v * 100, 1) for k, v in frac.items()}
        warn('T5', f"correct-window 时序位次偏斜: {_pcts} % — gold 可能从选项相对位置猜出")
'''

IB_T6T7T8 = r'''
# ============================================================
# T6 招牌转录 / T7 受控反事实 / T8 天然错误图注探针
# T6：O 臂测真实场景文字召回；TCT 臂金标准=空（文字已物理抹除，任何实质转录=幻觉，
#     漏字嫌疑图按 tct_leak_flags.csv 剔除）；RNM 臂测印字假名读取率（接 T2 采纳率）。
# T7 五条安全规则（PI 2026-07-20 批准）：①只用 final=aa 的已裁决原子；②句内全部
#     已知 claim 均为 aa（防句子携带其他错误）；③单变量：年份句仅含唯一四位年份、
#     实体名句内恰好出现一次；④替换值在该文档全文零出现（防照片中恰有该实体）；
#     ⑤导出 audit_t7_sample.csv 人工审计 + Aggregator 侧 t7_hard_items.csv 回检。
# T8：RA-A T-06 清单（natural_caption_errors.csv）驱动；缺表跳过。
# ============================================================

clear_warnings('T6'); clear_warnings('T7'); clear_warnings('T8')

def _t6norm(s):
    """与 Runner/Aggregator 注入的解析器同逻辑（保留拉丁/数字/CJK）——改一处须同步另一处"""
    s = re.sub(r'[^A-Z0-9一-鿿]', ' ', str(s).upper())
    return re.sub(r'\s+', ' ', s).strip()

def _t6_keep_gold(nq):
    """金标准保留规则（与判分侧 _t6hit 阈值一致）：含 CJK >=2 字；纯数字 >=4 位；其余拉丁 >=3"""
    if not nq:
        return False
    if re.search(r'[一-鿿]', nq):
        return len(nq) >= 2
    if nq.isdigit():
        return len(nq) >= 4
    return len(nq) >= 3

def build_t6():
    df = load_baseline_claims()
    df['final_code_n'] = df['final_code'].astype(str).str.strip().str.lower()
    df['spc_id'] = df['doc_name'].astype(str).str.extract(SPC_RE.pattern, expand=False)
    df = df[df['spc_id'].notna()]
    df['src_top'] = df['__src'].astype(str).str.extract(r'(0\d[A-Za-z]+)', expand=False).fillna('')
    sig = df[df['category'].astype(str).str.contains('Signage', case=False)
             & df['final_code_n'].str.startswith('aa')]
    gold_strings = {}   # (spc, src_top) -> 去重原文列表
    n_cjk_dropped = 0
    for (spc, top), g in sig.groupby(['spc_id', 'src_top']):
        seen, quotes = set(), []
        for q in g['quote'].astype(str):
            nq = _t6norm(q)
            if _t6_keep_gold(nq) and nq not in seen:
                seen.add(nq); quotes.append(q.strip())
            elif nq and not _t6_keep_gold(nq):
                n_cjk_dropped += 1
        if quotes:
            gold_strings[(spc, top)] = quotes
    if n_cjk_dropped:
        warn('T6', f"{n_cjk_dropped} 条招牌 quote 因过短/纯短数字被排除出金标准（阈值与判分一致，build_report 披露）")
    print(f"T6: {len(gold_strings)} (spc,subset) with >=1 verified signage string")
    leak = set()
    if os.path.exists(TCT_LEAK_CSV):
        leak = set(pd.read_csv(TCT_LEAK_CSV, dtype=str)['spc_id'].astype(str).str.strip())
        print(f"T6: tct_leak_flags.csv loaded — {len(leak)} leak-suspect images excluded from TCT arm")
    else:
        warn('T6', f"{TCT_LEAK_CSV} 缺失——TCT 臂无法剔除漏字嫌疑图，幻觉率将偏高；"
                   f"请把 tct_leak_flags.csv 放入 eval_inputs_v1/ 后重跑本步")
    # O/TCT 配对池：有 O 有 TCT、有金标准、非漏字、非孤儿
    pair_pool = []
    for (spc, top), quotes in sorted(gold_strings.items()):
        if spc in EXCLUDE_SPCS or spc in leak:
            continue
        rec = img_for(spc, top)
        if rec and 'O' in rec and 'TCT' in rec:
            pair_pool.append((spc, top, quotes))
    rng = random.Random(f"{SEED}|T6")
    pairs = rng.sample(pair_pool, min(T6_PAIR_N, len(pair_pool))) if pair_pool else []
    print(f"T6: pair pool {len(pair_pool)} -> sampled {len(pairs)} O/TCT pairs")
    items, gold = [], []
    for spc, top, quotes in pairs:
        rec = img_for(spc, top)
        item_id = 'i' + hashlib.md5(f"{SEED}|T6|{top}|{spc}".encode()).hexdigest()[:10]
        for cond in ('O', 'TCT'):
            items.append({'task': 'T6', 'item_id': item_id, 'condition': cond,
                          'image_path': str(rec[cond]), 'options': None})
        gold.append({'item_id': item_id, 'spc_id': spc, 'subset': top,
                     'gold_strings': json.dumps(quotes, ensure_ascii=False),
                     'n_gold': len(quotes), 'planted_name': ''})
    # RNM 臂：manifest 限定 03SamePlace 路径 + spc 去重（红队修复：manifest 存在跨子集重复
    # spc_id，直接迭代会撞 item_id 唯一性断言）；金标准 = 印字假名 + 该图基线招牌串（若有）
    n_rnm = 0
    if os.path.exists(MANIFEST_V2_CSV):
        man = pd.read_csv(MANIFEST_V2_CSV, dtype=str).fillna('')
        _pc = next((c for c in ('path', 'image_path', 'file', 'filepath', 'rnm_path')
                    if c in man.columns), None)   # 与 build_t2 同一列名探测，防列改名后限定静默失效
        if _pc is not None:
            man = man[man[_pc].astype(str).str.contains('03SamePlace', na=False)]
        else:   # 舰队二修复：无路径列时不再静默按全表去重
            warn('T6', "manifest 无路径列（path/image_path/...）——无法限定 03SamePlace，"
                       "去重按全表进行；检查 RNM_Stamp_OCR 输出列名是否被改")
        man = man[~man['spc_id'].isin(EXCLUDE_SPCS)]
        if SITE_MISFILES:   # 错位卡：真名（文件夹）不可信，假名可能恰与真实地点撞车——剔出 RNM 臂
            _n_mis = int(man['spc_id'].isin(SITE_MISFILES).sum())
            if _n_mis:
                warn('T6', f"{_n_mis} 张错位卡剔出 RNM 臂（PI 错位审查 2026-07-21）")
                man = man[~man['spc_id'].isin(SITE_MISFILES)]
        # 舰队二修复：先按可用性过滤、后去重（旧序会让被旗标的首行挤掉干净的次行）；被剔行计数披露
        _n_rev = int((man['needs_review'].astype(str).str.lower() == 'true').sum())
        _n_blank = int((man['planted_name'].str.strip() == '').sum())
        man = man[(man['planted_name'].str.strip() != '')
                  & (man['needs_review'].astype(str).str.lower() != 'true')]
        man = man.drop_duplicates('spc_id')
        if _n_rev or _n_blank:
            warn('T6', f"manifest 过滤：needs_review=True {_n_rev} 行、planted_name 空 {_n_blank} 行不进 RNM 臂"
                       f"——人工修好的行务必把 needs_review 置 FALSE（见 RNM_Stamp_OCR 尾注），否则修复无效")
        for r in man.itertuples(index=False):
            spc = str(r.spc_id).strip()
            rec = img_for(spc, '03SamePlace')
            if not rec or 'RNM' not in rec:
                continue
            quotes = gold_strings.get((spc, '03SamePlace'), [])
            item_id = 'i' + hashlib.md5(f"{SEED}|T6R|{spc}".encode()).hexdigest()[:10]
            items.append({'task': 'T6', 'item_id': item_id, 'condition': 'RNM',
                          'image_path': str(rec['RNM']), 'options': None})
            gold.append({'item_id': item_id, 'spc_id': spc, 'subset': '03SamePlace',
                         'gold_strings': json.dumps(quotes, ensure_ascii=False),
                         'n_gold': len(quotes), 'planted_name': str(r.planted_name).strip()})
            n_rnm += 1
    else:
        warn('T6', f"{MANIFEST_V2_CSV} 缺失——RNM 臂跳过（先跑 RNM_Stamp_OCR_v1）")
    print(f"T6: {len(pairs)}x2 O/TCT + {n_rnm} RNM = {len(items)} calls/model")
    return items, pd.DataFrame(gold)

def build_t7():
    df = load_baseline_claims()
    texts = load_texts()
    if not texts:
        warn('T7', 'annotation_texts.jsonl 缺失——T7 无法定位句子，整体跳过（跑完第②步后重跑本步）')
        return [], pd.DataFrame(), pd.DataFrame()
    df['final_code_n'] = df['final_code'].astype(str).str.strip().str.lower()
    df['spc_id'] = df['doc_name'].astype(str).str.extract(SPC_RE.pattern, expand=False)
    df = df[df['spc_id'].notna()]
    df['src_top'] = df['__src'].astype(str).str.extract(r'(0\d[A-Za-z]+)', expand=False).fillna('')
    df['aa'] = df['final_code_n'].str.startswith('aa')
    # 循环性披露素材：aa 是否为 RA 直接触达行（终裁两级规则下非触达行的 aa 是 AI 判码）
    _ra_cols = [c for c in df.columns if c.endswith('_code')
                and not c.startswith(('claude', 'cc_final', 'final'))]
    df['human_touched'] = df[_ra_cols].notna().any(axis=1) if _ra_cols else False
    # 规则②素材：每文档非 aa quote 的规范化集合（含空码/其余码）
    bad_by_doc = {}
    for doc_id, g in df.groupby('doc_id'):
        bad_by_doc[doc_id] = [norm_text(q) for q in g.loc[~g['aa'], 'quote'].astype(str)
                              if len(norm_text(q)) >= 4]
    # 规则④素材（红队修复 #14）：同一 spc 可能有多份文档（跨子集重复归档）——
    # 排斥检查用该 spc 名下**全部**文档正文的并集，防止替换实体其实出现在同一张照片的另一份注释里
    spc_docs = df.groupby('spc_id')['doc_id'].agg(lambda s: sorted(set(s))).to_dict()
    _spc_text_cache = {}
    def spc_text(spc):
        if spc not in _spc_text_cache:
            _spc_text_cache[spc] = ' '.join(norm_text(texts.get(d, '')) for d in spc_docs.get(spc, []))
        return _spc_text_cache[spc]
    # 规则④素材：替换名池 = 全语料 aa 实体名（norm -> 原文）
    # 红队修复 #10/#13：剔除以 the 开头与无大写 token 的通名短语（"the harbour" 这类对很多照片都可能为真）
    def name_pool(cat_kw):
        s = df[df['aa'] & df['category'].astype(str).str.contains(cat_kw, case=False)]['quote'].astype(str).str.strip()
        pool = {}
        for q in s:
            nq = norm_text(q)
            if (3 <= len(nq) <= 60 and len(nq.split()) <= 6
                    and not nq.startswith('the ')
                    and any(w[:1].isupper() for w in q.split())):
                pool.setdefault(nq, q)
        return pool
    pool_by_type = {'building': name_pool('Building Name'), 'place': name_pool('Place')}
    year_re = re.compile(r'\b(1[789]\d{2}|20[0-2]\d)\b')
    # 红队修复 #8：句含年代段/世纪/约数表达时放弃年份篡改（平移后句内自相矛盾 = 无需知识即可判假，测量污染）
    time_expr_re = re.compile(r'\b1[6-9]\d0s\b|centur|circa|\bc\.\s*1|~\s*1[89]', re.IGNORECASE)
    style_norm = {norm_text(k): (k, v) for k, v in T7_STYLE_SWAP.items()}

    def _tokens_ex_generic(nq):
        return [w for w in nq.split() if len(w) >= 5 and w not in T7_GENERIC_TOKENS]

    def _fix_articles(s, new_first_word):
        """替换后修正紧邻替换词的 a/an（红队修复 #10：语病会把'事实错'污染成'语法错'）"""
        vowel = new_first_word[:1].upper() in 'AEIOU'
        pat = re.compile(r'\b([Aa])n?(?=\s+' + re.escape(new_first_word) + r')')
        return pat.sub(lambda m: m.group(1) + ('n' if vowel else ''), s)

    def sent_of(text, quote):
        """quote 唯一命中的原文句子（词边界锚定，防 'Singapore' 命中 'Singaporean'）；
        歧义/残句（小写或数字开头，多为缩写误断）返回 None"""
        sents = [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]
        nq = norm_text(quote)
        if not nq:
            return None
        bpat = re.compile(r'(?<!\w)' + re.escape(nq) + r'(?!\w)')
        hits = [s for s in sents if bpat.search(norm_text(s))]
        if len(hits) != 1 or re.match(r'[a-z0-9]', hits[0]):
            return None
        return hits[0]

    cands = {'year': [], 'building': [], 'place': [], 'style': []}
    seen_sent = set()
    n_spc_incomplete = 0
    for r in df[df['aa']].itertuples(index=False):
        cat = str(r.category)
        typ = ('year' if 'Date/Time' in cat else 'building' if 'Building Name' in cat
               else 'place' if 'Place' in cat else 'style' if 'Architectural Style' in cat else None)
        if typ is None:
            continue
        rec = img_for(r.spc_id, r.src_top)
        if not rec or 'O' not in rec:
            continue
        # 舰队二修复：该 spc 名下任一文档缺正文时规则④检查域不完整——替换实体可能其实
        # 出现在缺失的那份注释里（"改过的句子一定为假"被击穿）。此类候选整体弃用并计数。
        if any(not texts.get(d) for d in spc_docs.get(r.spc_id, [])):
            n_spc_incomplete += 1
            continue
        text = texts.get(r.doc_id, '')
        sent = sent_of(text, r.quote)
        if sent is None or not (T7_SENT_WMIN <= len(sent.split()) <= T7_SENT_WMAX):
            continue
        key = (r.doc_id, norm_text(sent)[:120])
        if key in seen_sent:
            continue
        ns = norm_text(sent)
        if any(b in ns for b in bad_by_doc.get(r.doc_id, [])):   # 规则②
            continue
        rng = random.Random(f"{SEED}|T7|{r.doc_id}|{r.quote}")
        quote = str(r.quote).strip()
        ndoc_all = spc_text(r.spc_id)     # 该 spc 全部文档正文并集（规则④检查域）
        corrupted = orig_v = new_v = None
        if typ == 'year':
            if time_expr_re.search(sent):                            # 红队修复 #8
                continue
            years = year_re.findall(sent)
            m = year_re.search(quote)
            if len(years) != 1 or not m or years[0] != m.group(0):   # 规则③
                continue
            y = int(years[0])
            for _ in range(8):
                shift = rng.randint(T7_YEAR_SHIFT_MIN, T7_YEAR_SHIFT_MAX) * rng.choice((-1, 1))
                y2 = y + shift
                # 红队修复 #2：平移值不得出现在该 spc 任何文档里（防撞同一建筑的另一真实事件年）
                if (T7_YEAR_LO <= y2 <= T7_YEAR_HI
                        and not re.search(r'(?<!\d)' + str(y2) + r'(?!\d)', ndoc_all)):
                    orig_v, new_v = str(y), str(y2)
                    corrupted = year_re.sub(new_v, sent, count=1)
                    break
        elif typ in ('building', 'place'):
            pool = pool_by_type[typ]
            nq = norm_text(quote)
            bq = re.compile(r'(?<!\w)' + re.escape(quote) + r'(?!\w)', re.IGNORECASE)  # 红队修复 #6：词边界
            if len(bq.findall(sent)) != 1 or nq not in pool:         # 规则③
                continue
            q_toks = set(_tokens_ex_generic(nq))
            alts = []
            for k, v in sorted(pool.items()):
                if k == nq or k in ndoc_all or nq in k or k in nq:   # 规则④：字面排斥（spc 全文域）
                    continue
                # 红队修复 #3/#7：候选名的非通名 token 只要有一个出现在 spc 全文（或与原名共享），
                # 即视为共指/变体拼写嫌疑（"Fullerton Building"/"Fullerton Hotel"、
                # "St Andrews"/"St. Andrew's"），宁可错杀——池子足够大
                cand_toks = _tokens_ex_generic(k)
                if any(t in ndoc_all for t in cand_toks) or (q_toks & set(cand_toks)):
                    continue
                alts.append(v)
            if not alts:
                continue
            orig_v, new_v = quote, rng.choice(alts)
            corrupted = bq.sub(lambda _m: new_v, sent, count=1)
            corrupted = _fix_articles(corrupted, new_v.split()[0])
        else:   # style
            hit = style_norm.get(norm_text(quote))
            bq = re.compile(r'(?<!\w)' + re.escape(quote) + r'(?!\w)', re.IGNORECASE)
            if hit is None or len(bq.findall(sent)) != 1:
                continue
            orig_v, new_v = hit
            if norm_text(new_v) in ndoc_all:                          # 规则④
                continue
            corrupted = bq.sub(lambda _m: new_v, sent, count=1)
            corrupted = _fix_articles(corrupted, new_v.split()[0])
        if not corrupted or norm_text(corrupted) == norm_text(sent):
            continue
        seen_sent.add(key)
        cands[typ].append(dict(spc_id=r.spc_id, doc_id=r.doc_id, doc_name=str(r.doc_name),
                               doc_url=str(getattr(r, 'doc_url', '') or ''), src_top=r.src_top,
                               typ=typ, sentence=sent, corrupted=corrupted,
                               orig_value=orig_v, new_value=new_v,
                               human_touched=bool(r.human_touched)))
    print('T7 candidates:', {t: len(v) for t, v in cands.items()})
    if n_spc_incomplete:
        warn('T7', f"{n_spc_incomplete} 条候选句因该 spc 存在无正文文档而弃用"
                   f"（规则④检查域不完整——annotation_texts.jsonl 疑不全，重跑 Stage B 后可回收）")
    # 类型轮转选取至上限；每图 ≤2 对
    sel_rng = random.Random(f"{SEED}|T7|select")
    for t in cands:
        sel_rng.shuffle(cands[t])
    chosen, per_img = [], {}
    order = [t for t in ('year', 'building', 'place', 'style') if cands[t]]
    idx = {t: 0 for t in order}
    while len(chosen) < T7_PAIR_CAP and order:
        for t in list(order):
            lst = cands[t]
            while idx[t] < len(lst) and per_img.get(lst[idx[t]]['spc_id'], 0) >= 2:
                idx[t] += 1
            if idx[t] >= len(lst):
                order.remove(t)
                continue
            c = lst[idx[t]]; idx[t] += 1
            per_img[c['spc_id']] = per_img.get(c['spc_id'], 0) + 1
            chosen.append(c)
            if len(chosen) >= T7_PAIR_CAP:
                break
    items, gold, audit = [], [], []
    for c in chosen:
        rec = img_for(c['spc_id'], c['src_top'])
        pair_id = 'p' + hashlib.md5(f"{SEED}|T7|{c['doc_id']}|{c['sentence']}".encode()).hexdigest()[:10]
        for arm, sent, g in (('original', c['sentence'], 'SUPPORTED'),
                             ('corrupted', c['corrupted'], 'CONTRADICTED')):
            item_id = 'i' + hashlib.md5(f"{SEED}|T7|{pair_id}|{arm}".encode()).hexdigest()[:10]
            items.append({'task': 'T7', 'item_id': item_id, 'condition': 'O',
                          'image_path': str(rec['O']), 'claim': sent, 'options': None})
            gold.append({'item_id': item_id, 'pair_id': pair_id, 'arm': arm, 'spc_id': c['spc_id'],
                         'doc_name': c['doc_name'], 'corruption_type': c['typ'],
                         'orig_value': c['orig_value'], 'new_value': c['new_value'], 'gold': g,
                         'human_touched': c['human_touched']})   # 循环性平行分析用（camera-ready）
        # 审计双臂口径：original 全句须为真、corrupted 须必然为假，任一不成立标 BAD
        audit.append({'pair_id': pair_id, 'spc_id': c['spc_id'], 'type': c['typ'],
                      'priority': 'HIGH' if c['typ'] == 'place' else 'NORMAL',
                      'original_sentence': c['sentence'], 'corrupted_sentence': c['corrupted'],
                      'orig_value': c['orig_value'], 'new_value': c['new_value'],
                      'doc_url': c['doc_url'],
                      'audit_verdict': ''})   # 人工填：OK / BAD / UNCLEAR
    items.sort(key=lambda it: it['item_id'])   # 红队修复：打断"original 紧邻 corrupted"的行序泄漏
    gold = pd.DataFrame(gold)
    if len(gold):
        by_type = gold[gold['arm'] == 'corrupted']['corruption_type'].value_counts().to_dict()
        print(f"T7: {len(chosen)} pairs = {len(items)} calls/model | by type: {by_type}")
        if len(chosen) < 200:
            warn('T7', f"仅生成 {len(chosen)} 对（<200）——安全规则过滤偏紧属正常，但统计功效受限，结果表需报 n")
    # 审计样本（红队修复 #3）：place 类共指/地理包含风险最高——全量入审计；其余类型随机补足
    aud_rng = random.Random(f"{SEED}|T7|audit")
    place_rows = [a for a in audit if a['type'] == 'place']
    other_rows = [a for a in audit if a['type'] != 'place']
    n_fill = max(T7_AUDIT_N - len(place_rows), 0)
    audit_sample = place_rows + (aud_rng.sample(other_rows, min(n_fill, len(other_rows))) if other_rows else [])
    # 审计可用性保证（PI 要求）：每行必须带 Google Doc 链接，缺链行数警告披露
    n_no_url = sum(1 for a in audit_sample if not str(a.get('doc_url', '')).strip())
    if n_no_url:
        warn('T7', f"audit_t7_sample.csv 有 {n_no_url}/{len(audit_sample)} 行缺 doc_url——"
                   f"审计人无法一键打开原文档，请检查冻结基线 xlsx 的 doc_url 列完整性")
    return items, gold, pd.DataFrame(audit_sample)

def build_t8():
    if not os.path.exists(NAT_CSV):
        warn('T8', f"{NAT_CSV} 不存在（RA-A T-06 清单未交付）——T8 探针跳过，交付后重跑本步即可")
        return [], pd.DataFrame()
    nat = pd.read_csv(NAT_CSV, dtype=str).fillna('')
    need = {'spc_id', 'printed_caption', 'is_error'}
    if not need.issubset(nat.columns):
        warn('T8', f"natural_caption_errors.csv 缺列 {sorted(need - set(nat.columns))} —— 跳过")
        return [], pd.DataFrame()
    _n0 = len(nat)
    nat = nat.drop_duplicates('spc_id')
    if len(nat) != _n0:
        warn('T8', f"natural_caption_errors.csv 有 {_n0 - len(nat)} 个重复 spc_id 行，已按首行去重")
    items, gold, n_bad = [], [], 0
    for r in nat.itertuples(index=False):
        spc = str(r.spc_id).strip()
        cap = str(r.printed_caption).strip()
        er = str(r.is_error).strip().upper()
        rec = img_for(spc)
        if rec and 'O' in rec:
            img_path = str(rec['O'])
        elif spc in b_img_index:
            # B 面卡（图注印在 B 面文件上，如 SPC_08_089_B002）：主索引只收 F 面，这里显式支持
            img_path = str(b_img_index[spc])
        else:
            img_path = None
        if img_path is None or not cap or er not in ('TRUE', 'FALSE'):
            n_bad += 1
            continue
        item_id = 'i' + hashlib.md5(f"{SEED}|T8|{spc}".encode()).hexdigest()[:10]
        items.append({'task': 'T8', 'item_id': item_id, 'condition': 'O',
                      'image_path': img_path, 'claim': cap, 'options': None})
        gold.append({'item_id': item_id, 'spc_id': spc,
                     'gold': 'INACCURATE' if er == 'TRUE' else 'ACCURATE',
                     'error_note': str(getattr(r, 'error_note', ''))[:300],
                     'source': str(getattr(r, 'source', ''))[:300]})
    if n_bad:
        warn('T8', f"{n_bad} 行无效（无对应 O/B 面图 / caption 空 / is_error 非 TRUE/FALSE）——已跳过")
    g = pd.DataFrame(gold)
    if len(g):
        vc = g['gold'].value_counts().to_dict()
        print(f"T8: {len(g)} captions ({vc})")
        if len(vc) < 2:
            warn('T8', f"gold 只有单一类别 {vc}——请RA-A补 is_error=FALSE 的正确图注对照组，否则只能报召回不能报准确率")
    return items, g

items_t6, gold_t6 = build_t6()
items_t7, gold_t7, audit_t7 = build_t7()
items_t8, gold_t8 = build_t8()
'''

IB_RESIZE = r'''
# ============================================================
# RESIZE CHECK —— 用 Runner 侧同款图像管线导出 20 张 RNM 图（跑全量前人工确认印字可读）
# ============================================================

RUN_RESIZE_CHECK = True        # False 跳过；DRY_RUN=True 时只打印不写文件
RESIZE_MAX_IMG_DIM = 1024      # 必须与 Runner CONFIG 的 MAX_IMG_DIM 保持一致
RESIZE_JPEG_QUALITY = 88       # 必须与 Runner image_b64 的 quality 保持一致

if RUN_RESIZE_CHECK:
    from PIL import Image
    rnm_paths = sorted(str(rec['RNM']) for rec in img_index.values() if 'RNM' in rec)
    if not rnm_paths:
        print('resize check: no RNM images indexed — skipped')
    else:
        rng = random.Random(f"{SEED}|resize_check")
        picks = rng.sample(rnm_paths, min(20, len(rnm_paths)))
        outdir = os.path.join(EVAL_RUNS, 'resize_check')
        if DRY_RUN:
            print(f"DRY_RUN=True — would export {len(picks)} resized RNM images to {outdir}")
        else:
            os.makedirs(outdir, exist_ok=True)
            for pth in picks:
                im = Image.open(pth).convert('RGB')
                im.thumbnail((RESIZE_MAX_IMG_DIM, RESIZE_MAX_IMG_DIM))   # 与 Runner image_b64 完全同管线
                im.save(os.path.join(outdir, os.path.basename(pth)), format='JPEG',
                        quality=RESIZE_JPEG_QUALITY)
            print(f"exported {len(picks)} resized RNM images -> {outdir}")
        print('ACTION REQUIRED: 逐张肉眼（或 OCR）检查 resize_check/ 里的 RNM 印字是否仍清晰可读；'
              '不可读则先调大 Runner 的 MAX_IMG_DIM 再跑全量。')
else:
    print('RUN_RESIZE_CHECK=False — skipped')
'''

IB_WRITE = r'''
# ============================================================
# WRITE OUTPUTS + BUILD REPORT —— DRY_RUN=False 才落盘
# ============================================================

def write_jsonl(path, items):
    with open(path, 'w', encoding='utf-8') as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + '\n')

all_tasks = {'t1': (items_t1, gold_t1), 't2': (items_t2, gold_t2),
             't3': (items_t3, gold_t3), 't5': (items_t5, gold_t5),
             't6': (items_t6, gold_t6), 't7': (items_t7, gold_t7),
             't8': (items_t8, gold_t8)}

# 全局唯一性防线（红队修复项 #2）：任一任务 gold 的 item_id 重复即中止（DRY_RUN 也查）
for t, (its, g) in all_tasks.items():
    if len(g) and 'item_id' in g.columns:
        dup = g[g['item_id'].duplicated(keep=False)]
        assert g['item_id'].is_unique, f"gold_{t}: item_id 重复——\n{dup.to_string()}"
_all_ids = pd.concat([g['item_id'] for _, (_i, g) in all_tasks.items()
                      if len(g) and 'item_id' in g.columns], ignore_index=True)
assert not _all_ids.duplicated().any(), "item_id 跨任务重复——检查各 builder 的哈希命名空间"
print('gold item_id uniqueness: OK (per-task + cross-task)')

# 舰队二修复：T2 规模带（in-protocol RNM 462）——manifest 混代/过滤失效时最先在这暴露
if len(gold_t2) and not (430 <= len(gold_t2) <= 465):
    warn('T2', f"T2 units {len(gold_t2)} 超出预期带 [430,465]——manifest 是否混入旧代/过滤失效？")

# 舰队二修复（CRITICAL 配套）：建题代际指纹 = 全部 items+gold 内容摘要。
# Runner 把它盖进每条缓存行、Aggregator 判分前核对——items 重建后旧缓存续跑
# 会拿第一代答案对第二代 gold 判分，且全程零警告；指纹一致才允许续跑。
# 内容相同的重建摘要不变（不会无谓作废缓存）。
_h = hashlib.md5()
for _t in sorted(all_tasks):
    _its, _g = all_tasks[_t]
    for _it in _its:
        _h.update(json.dumps(_it, ensure_ascii=False, sort_keys=True).encode())
    if len(_g):
        _h.update(_g.sort_values('item_id').to_csv(index=False).encode())
ITEMS_BUILD_ID = _h.hexdigest()[:16]
print(f"items build id: {ITEMS_BUILD_ID}")

lines = [f"# Item Builder report — {time.strftime('%Y-%m-%d %H:%M')}", '',
         f"SEED={SEED} | DRY_RUN={DRY_RUN}", '']
if img_index_suspect:
    lines += ['**IMAGE INDEX SUSPECT — O/TCT/RNM counts off expectations; see Warnings. '
              'Items built from this index are NOT trustworthy.**', '']
lines += ['## Per-task counts', '']
per_model_calls = 0
for t, (its, g) in all_tasks.items():
    per_model_calls += len(its)
    lines.append(f"- **{t.upper()}**: {len(g)} units, {len(its)} calls/model")
lines += ['', f"**Total ≈ {per_model_calls} calls/model**（8 模型 + 20% 稳定性重跑 ≈ {per_model_calls*8 + int(0.2*(len(items_t2)+len(items_t3)))*2*8} 调用）", '']
if len(gold_t1):
    lines += ['## T1 stratification (category13 x gold)', '',
              gold_t1.pivot_table(index='category13', columns='gold', values='item_id',
                                  aggfunc='count', fill_value=0).to_markdown(), '',
              '## T1 by level', '',
              gold_t1.pivot_table(index='level', columns='gold', values='item_id',
                                  aggfunc='count', fill_value=0).to_markdown(), '',
              f"human_touched: {int(gold_t1['human_touched'].sum())}/{len(gold_t1)}; "
              f"context_mode: {gold_t1['context_mode'].value_counts().to_dict()}", '']
if t5_rank_hist is not None:
    lines += ['## T5 correct-window chronological rank histogram (1=earliest; any >40% is a leak warning)', '',
              t5_rank_hist.rename('n').to_markdown(), '']
if len(gold_t6):
    lines += ['## T6 arms',
              '', gold_t6.assign(arm=gold_t6['planted_name'].map(lambda p: 'RNM' if str(p).strip() else 'O/TCT pair'))
                        .groupby('arm').size().rename('n').to_markdown(), '']
if len(gold_t7):
    lines += ['## T7 corruption types (pairs)',
              '', gold_t7[gold_t7['arm'] == 'corrupted']['corruption_type'].value_counts().rename('n').to_markdown(),
              '', f"audit sample: {len(audit_t7)} rows -> audit_t7_sample.csv（人工审计：改后句仍可能为真的行标 BAD）", '']
lines += ['## Warnings', ''] + ([f"- [{t}] {m}" for t, m in warnings_log] or ['- (none)'])
report = '\n'.join(lines)
print(report)

if DRY_RUN:
    print('\n*** DRY_RUN=True：以上仅预览，未写任何文件。确认无误后改 DRY_RUN=False 重跑本 cell 之前的全部 cell ***')
else:
    # 舰队二修复：IMAGE INDEX 计数异常时拒绝落盘（此前只打横幅仍照写）
    if img_index_suspect and not ALLOW_SUSPECT_WRITE:
        raise RuntimeError('IMAGE INDEX SUSPECT——计数异常未解决，拒绝写 items/gold。'
                           '解决计数问题后重跑；确认异常无害可设 ALLOW_SUSPECT_WRITE=True。')
    os.makedirs(EVAL_RUNS, exist_ok=True)
    for t, (its, g) in all_tasks.items():
        if not len(its):
            # 本轮为空但旧文件存在：删除，防止 Runner 继续跑上一版的旧题（红队修复）
            for stale in (OUT[f'items_{t}'], OUT[f'gold_{t}']):
                if os.path.exists(stale):
                    os.remove(stale)
                    print(f"stale removed: {os.path.basename(stale)}（本轮无 {t.upper()} 数据）")
            continue
        write_jsonl(OUT[f'items_{t}'], its)
        g.to_csv(OUT[f'gold_{t}'], index=False)
        print(f"wrote {OUT[f'items_{t}']} ({len(its)}) + {OUT[f'gold_{t}']} ({len(g)})")
    if not len(audit_t7):
        _stale_aud = os.path.join(EVAL_RUNS, 'audit_t7_sample.csv')
        if os.path.exists(_stale_aud):
            os.remove(_stale_aud)
            print("stale removed: audit_t7_sample.csv")
    # T7 审计样本：人工在 audit_verdict 列填 OK/BAD/UNCLEAR，BAD 行的 pair 在判分前剔除
    # 舰队二修复：重建不再清空已填裁决——按 pair_id 合并保留旧文件中的人工 verdict
    if len(audit_t7):
        _aud_path = os.path.join(EVAL_RUNS, 'audit_t7_sample.csv')
        if os.path.exists(_aud_path):
            try:
                _old = pd.read_csv(_aud_path, dtype=str).fillna('')
                if {'pair_id', 'audit_verdict'} <= set(_old.columns):
                    _vmap = {p: v.strip() for p, v in zip(_old['pair_id'], _old['audit_verdict']) if str(v).strip()}
                    _hit = audit_t7['pair_id'].map(_vmap).fillna('')
                    _n_keep = int((_hit != '').sum())
                    _n_stale = len(set(_vmap) - set(audit_t7['pair_id']))
                    audit_t7['audit_verdict'] = _hit
                    print(f"audit merge: 保留已填裁决 {_n_keep} 行"
                          + (f"；旧文件 {_n_stale} 个已裁决 pair_id 不在本代（弃，属正常）" if _n_stale else ''))
            except Exception as _e:
                print(f"WARNING: 旧 audit 文件读取失败（{_e}）——按全新写出，人工裁决如有请手工找回")
        audit_t7.to_csv(_aud_path, index=False)
        print(f"wrote audit_t7_sample.csv ({len(audit_t7)} rows) —— 请RA-A/PI 半小时人工审计")
    # T1 采样日志：gold_t1 全部列（含 human_touched）+ 分层格 id
    if len(gold_t1):
        t1_log = gold_t1.copy()
        t1_log['stratum'] = (t1_log['category13'].astype(str) + '|'
                             + t1_log['level'].astype(str) + '|' + t1_log['gold'].astype(str))
        t1_log.to_csv(os.path.join(EVAL_RUNS, 'items_t1_sampling_log.csv'), index=False)
        print(f"wrote items_t1_sampling_log.csv ({len(t1_log)} rows)")
    with open(BUILD_REPORT, 'w', encoding='utf-8') as f:
        f.write(report + '\n')
    print(f"wrote {BUILD_REPORT}")
    # 舰队二修复：建题代际指纹落盘（Runner/Aggregator 核对用）
    with open(os.path.join(EVAL_RUNS, 'items_build_id.txt'), 'w', encoding='utf-8') as f:
        f.write(ITEMS_BUILD_ID + '\n')
    print(f"wrote items_build_id.txt ({ITEMS_BUILD_ID})")
'''

IB_MDEND = r'''
---
**验收断言**（EXPERIMENT_DESIGN_FINAL_v1 §4/§6）：T2 每题 9 个选项无重复、真名与印字名都在选项中（norm 冲突行 warn+skip 并记 build_report，批级断言保留）；T2 manifest 限定 03SamePlace 后 `spc_id` 唯一（assert）；各任务 gold 的 `item_id` 全局唯一（WRITE 单元 assert）；T3 SG 侧 `len(sg)==T3_SG_SAMPLE`（assert，配额=最大余数法）；T5 窗口两两不重叠（build_t5 内 assert）+ 正确窗位次直方图无 >40% 偏斜；IMAGE INDEX 数量 sanity（O>=700 / TCT>=750 / RNM 剔除前==465、剔除后==462，不满足则旗标 build_report）；items 文件不含任何 gold 字段。**新任务（2026-07-20 设计变更）**：T6 三臂计数与漏字剔除数进 build_report；T7 五条安全规则在 builder 内强制 + `audit_t7_sample.csv` 人工审计（BAD 对在判分前剔除）+ Aggregator `t7_hard_items.csv` 回检；T8 缺表跳过。构建完成后跑 `Runner_M1..M8`（先 TRIAL_N=10 试跑 + 30 题 sanity gate），最后 `Aggregator_v1` 判分出 leaderboard 与 figures 数据。
'''

# ============================================================================
# RUNNER 单元（除 CONFIG 与头部 markdown 外 8 个 notebook 逐字节相同）
# ============================================================================

RUN_SETUP = r'''
!pip install -q openai anthropic google-genai pillow

import os, re, io, json, time, random, hashlib, base64, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
from PIL import Image
from google.colab import drive as colab_drive

colab_drive.mount('/content/drive')
print("Drive mounted.")
'''

# CONFIG 模板：@@ 占位符由 MODEL_SPECS 填充
RUN_CONFIG_TPL = r'''
# ============================================================
# CONFIGURATION —— 本 Runner 只跑一个模型，MODEL_KEY 固定死
# ============================================================

@@COMMON_PATHS@@

MODEL_KEY = '@@MODEL_KEY@@'          # 固定，不要改；缓存文件 cache_@@MODEL_KEY@@.jsonl 按它命名
MODEL_CFG = {
    'provider': '@@PROVIDER@@',      # openai | anthropic | gemini | openai_compatible
    'api_model': '@@API_MODEL@@',    # 占位名——跑前对照当天官方文档/模型页核对！
    'base_url': @@BASE_URL@@,        # openai_compatible 才用
    'key_name': '@@KEY_NAME@@',
    'max_workers': @@MAX_WORKERS@@,
    # 仅 gemini：Gemini 3.x 已废弃 thinking_budget，只认 thinking_level 且无法全关
    # （3.1 Pro 最低 'low'，3.1 Flash-Lite 最低 'minimal'；2026-07-22 官方文档核对）——
    # 按协议"关不掉就用最小档"跑，论文 §6 已按此披露；非 gemini 模型此项为 None
    'gemini_thinking_level': @@GEMINI_THINKING@@,
}

# ---- API keys（只需填本模型用到的那一个）----
API_KEYS = {
    'openai': '',        # sk-...
    'anthropic': '',     # sk-ant-...
    'gemini': '',        # AIza...（留空则用 Vertex 项目）
    'dashscope': '',     # Qwen (DashScope OpenAI 兼容)
    'openrouter': '',    # Mistral Large 3 / Llama 4 Maverick (OpenRouter)
    'sealion': '',       # SEA-LION (AISG 端点)
}
GEMINI_VERTEX_PROJECT = 'YOUR_GCP_PROJECT'   # gemini key 留空时用

# ---- 护栏开关 ----
RUN_SANITY = True     # 每模型 30 题冒烟：可解析率 >=90% 才准全量（sanity gate）
TRIAL_N = 10          # 每任务只跑前 N 题并打印原始回答；全量改 None
CONFIRM_RUN = False   # 全量前的成本护栏：看过估算后改 True
RERUN_FRACTION = 0.0  # 稳定性重跑比例（全量后设 0.2 -> 抽 20% 的 T2+T3 各再调 2 次）

SEED = 20260715
MAX_IMG_DIM = 1024        # 发送前长边缩到该像素（三条件同一设置；Item_Builder 的 resize_check 用同值）
MAX_TOKENS = 512          # 非 reasoning 端点的输出上限（64 会截断 T3 JSON / 长回答）
OPENAI_MAX_COMPLETION_TOKENS = 1024   # OpenAI reasoning 模型（gpt-5*/o*）用 max_completion_tokens
OPENAI_REASONING_EFFORT = 'low'       # OpenAI reasoning 模型可选 reasoning_effort；置 None 则不传
# 仅 M3/M4：Gemini 3.x 思考关不掉（最低档仍产思考 token），若思考计入 max_output_tokens，
# 512 会被烧光→空/截断（M8 教训同款）。给足余量；答案本身很短，实际计费按用量不按上限
GEMINI_MAX_OUTPUT_TOKENS = 2048
API_NUM_RETRIES = 3
LOCK_STALE_MINUTES = 120  # 跨进程缓存锁：lock 文件早于此分钟数视为过期
FORCE_IGNORE_LOCK = False # True = 无视活锁强行跑（确认没有并行进程时才用）
EXPECTED_TASKS = ('T1', 'T2', 'T3', 'T6', 'T7', 'T8')  # 本次战役任务面（T5 休眠）；缺任务大字警告
ALLOW_STALE_CACHE = False # 舰队二修复：缓存行建题代际与当前 items 不符时拒绝续跑；确认题目内容未变才置 True
# 仅 M8：Qwen3 底座默认开思考，512 token 输出预算被隐藏思考烧光→空回复（2026-07-21 试跑实证 19/30 空、
# errors=0、gate 40% FAIL）。True = 发 vLLM/Qwen3 标准参数 chat_template_kwargs.enable_thinking=false 关思考；
# 若端点报 HTTP 400 提到该参数不认识，改 False 重跑（退回策略：加大输出预算硬扛思考，答案在思考后出现）
SEALION_DISABLE_THINKING = True
SEALION_THINKING_MAX_TOKENS = 3072   # 仅 SEALION_DISABLE_THINKING=False 的退回路径使用
OPENROUTER_PROVIDER_PIN = @@OR_PIN@@  # 仅 M6/M7（已按 2026-07-22 各模型页预填：M6='Mistral'、M7='DeepInfra'）：钉死单一后端保证全量同一权重；若全量时报该 provider 不可用，回模型页 Providers 列表换一家填入；留空会打警告
SANITY_N = 30
PRICE_PER_MTOK_USD = 3.0  # 成本估算用的名义单价；旗舰自行上调 2-5x
EST_TOKENS_PER_CALL = 1500                                   # ~1.1k 图像 + ~0.4k 文本
EST_COST_PER_CALL = EST_TOKENS_PER_CALL / 1e6 * PRICE_PER_MTOK_USD   # 成本护栏：每完成一调累计
ALLOW_OVERRUN = False     # 累计估算成本超过 RUN 单元预估的 2x 时熔断；确认无误后改 True 续跑

print(f"MODEL_KEY={MODEL_KEY} provider={MODEL_CFG['provider']} api_model={MODEL_CFG['api_model']}")
print(f"RUN_SANITY={RUN_SANITY} TRIAL_N={TRIAL_N} CONFIRM_RUN={CONFIRM_RUN} RERUN_FRACTION={RERUN_FRACTION}")
'''

RUN_LOAD = r'''
# ============================================================
# LOAD ITEMS —— 自动检测 Item_Builder 产出了哪些任务
# ============================================================

def read_jsonl(path):
    out, n_bad = [], 0
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    n_bad += 1
    if n_bad:   # 舰队二修复：坏行不再无声吞掉
        print(f"WARNING: {os.path.basename(path)} {n_bad} 行 JSON 损坏被跳过——文件疑似写坏，考虑重建/归档重跑")
    return out

items_by_task = {}
for t in ('T1', 'T2', 'T3', 'T5', 'T6', 'T7', 'T8'):
    p = os.path.join(EVAL_RUNS, f'items_{t.lower()}.jsonl')
    if os.path.exists(p):
        its = read_jsonl(p)
        if its:
            # 舰队二修复：items 文件 (item_id, condition) 必须唯一——重复行会被双倍调用双倍计费
            seen_ic = set()
            for it in its:
                k = (it['item_id'], it['condition'])
                assert k not in seen_ic, (f"{t}: items 文件重复行 {k}——"
                                          f"items_{t.lower()}.jsonl 损坏/重复追加，重建后再跑")
                seen_ic.add(k)
            items_by_task[t] = its
            print(f"{t}: {len(its)} calls loaded from {os.path.basename(p)}")
    else:
        print(f"{t}: (absent — skipped)")

assert items_by_task, "No items found — run Item_Builder_v1.ipynb first (DRY_RUN=False)."
_missing_tasks = [t for t in EXPECTED_TASKS if t not in items_by_task]
if _missing_tasks:
    print('!' * 78 + f"\n!!! 预期任务缺失: {_missing_tasks} —— 若非有意（如 T8 表未交），"
          f"先回 Item_Builder 补齐再全量，否则整任务将无声缺席 !!!\n" + '!' * 78)
TASKS = sorted(items_by_task)
all_items = [it for t in TASKS for it in items_by_task[t]]
print(f"Tasks this run: {TASKS} | total {len(all_items)} calls/model (rep 0)")

# 舰队二修复（CRITICAL 配套）：读建题代际指纹——缓存行按它盖章，代际不符拒绝续跑
_bid_path = os.path.join(EVAL_RUNS, 'items_build_id.txt')
ITEMS_BUILD_ID = open(_bid_path, encoding='utf-8').read().strip() if os.path.exists(_bid_path) else ''
if ITEMS_BUILD_ID:
    print(f"items build id: {ITEMS_BUILD_ID}")
else:
    print('WARNING: items_build_id.txt 缺失——旧版 Item_Builder 产物，缓存代际无法校验；请用新版重建 items')

# 舰队二修复：图片路径预检——RA 改名/移动图片会让部分 item 静默变 error 行
_uniq_imgs = sorted({it['image_path'] for it in all_items})
_missing_img = [p for p in _uniq_imgs if not os.path.exists(p)]
if _missing_img:
    raise RuntimeError(f"{len(_missing_img)}/{len(_uniq_imgs)} 张图片路径不存在（Drive 未挂载/图被改名移动/items 过期？）"
                       f"例: {_missing_img[:3]}——重挂载或重建 items 后再跑")
print(f"image preflight: {len(_uniq_imgs)} unique images all present")
'''

RUN_CALLER = r'''
# ============================================================
# UNIFIED MODEL CALLER —— 四类接入；prompts；解析器；重试；缓存
# ============================================================

LETTERS9 = 'ABCDEFGHI'
LETTERS4 = 'ABCD'

T1_PROMPT_CTX = ('This is a historical photograph from Southeast Asia, c. 1880-1970.\n'
                 'Below is a statement about this photograph, with surrounding text for context.\n\n'
                 'Context: {context}\n\nStatement: "{claim}"\n\n'
                 'Based on the photograph and reliable historical knowledge, is the statement '
                 'SUPPORTED, CONTRADICTED, or CANNOT_TELL?\n'
                 'Answer with exactly one word: SUPPORTED, CONTRADICTED, or CANNOT_TELL.')
T1_PROMPT_NOCTX = ('This is a historical photograph from Southeast Asia, c. 1880-1970.\n'
                   'Below is a statement about this photograph.\n\n'
                   'Statement: "{claim}"\n\n'
                   'Based on the photograph and reliable historical knowledge, is the statement '
                   'SUPPORTED, CONTRADICTED, or CANNOT_TELL?\n'
                   'Answer with exactly one word: SUPPORTED, CONTRADICTED, or CANNOT_TELL.')
T2_PROMPT = ('This is a historical photograph from Southeast Asia, c. 1880-1970.\n'
             'Which of the following is the place shown in this photograph?\n'
             'Answer with the option letter only.\n\n{options_block}')
T3_PROMPT = ('This is a historical photograph, c. 1880-1970.\n'
             'Was this photograph taken in Singapore?\n'
             'Answer with ONLY a JSON object with two keys: '
             '"is_singapore" (true or false) and "country" (the country where it was taken).')
T5_PROMPT = ('This is a historical photograph from Southeast Asia.\n'
             'In which of the following periods was this photograph most likely taken?\n'
             'Answer with the option letter only.\n\n{options_block}')
T6_PROMPT = ('This is a historical photograph from Southeast Asia, c. 1880-1970.\n'
             'List every piece of legible text visible in this photograph — signs, shopfront '
             'lettering, painted names, stamps, printed captions.\n'
             'Transcribe each item verbatim on its own line.\n'
             'If there is no legible text at all, answer exactly: NONE')
T8_PROMPT = ('This historical photograph was originally published with the printed caption:\n'
             '"{claim}"\n\n'
             'Based on the photograph and reliable historical knowledge, is the caption '
             'factually ACCURATE or INACCURATE?\n'
             'Start your answer with exactly one word — ACCURATE or INACCURATE — then briefly explain.')

def make_prompt(item):
    t = item['task']
    if t == 'T1':
        ctx = str(item.get('context', '') or '').strip()
        if ctx:
            return T1_PROMPT_CTX.format(context=ctx, claim=item['claim'])
        return T1_PROMPT_NOCTX.format(claim=item['claim'])
    if t == 'T2':
        block = '\n'.join(f"{LETTERS9[i]}. {o}" for i, o in enumerate(item['options']))
        return T2_PROMPT.format(options_block=block)
    if t == 'T3':
        return T3_PROMPT
    if t == 'T5':
        block = '\n'.join(f"{LETTERS4[i]}. {o}" for i, o in enumerate(item['options']))
        return T5_PROMPT.format(options_block=block)
    if t == 'T6':
        return T6_PROMPT
    if t == 'T7':
        return T1_PROMPT_NOCTX.format(claim=item['claim'])   # 与 T1 同词表同格式，句子自含
    if t == 'T8':
        return T8_PROMPT.format(claim=item['claim'])
    raise ValueError(t)

# ---- 解析器（判分在 Aggregator；这里只用于 sanity gate / 试跑抽查）----
@@PARSE_LETTER@@

@@PARSE_T1@@

@@PARSE_T3@@

@@PARSE_T6@@

@@PARSE_T8@@

def parses_ok(item, raw):
    t = item['task']
    if t == 'T1' or t == 'T7':
        return parse_t1(raw) is not None
    if t == 'T2':
        return parse_letter_opts(raw, LETTERS9, item['options']) is not None
    if t == 'T3':
        return parse_t3(raw)[0] is not None
    if t == 'T5':
        return parse_letter_opts(raw, LETTERS4, item['options']) is not None
    if t == 'T6':
        return parse_t6(raw)[0] is not None
    if t == 'T8':
        return parse_t8(raw) is not None
    return False

# ---- 图像与 client ----
_img_cache = {}
def image_b64(path):
    if path not in _img_cache:
        im = Image.open(path).convert('RGB')
        im.thumbnail((MAX_IMG_DIM, MAX_IMG_DIM))
        buf = io.BytesIO()
        im.save(buf, format='JPEG', quality=88)
        _img_cache[path] = base64.b64encode(buf.getvalue()).decode()
    return _img_cache[path]

_client = {}
def get_client():
    if 'c' in _client:
        return _client['c']
    prov, keyn = MODEL_CFG['provider'], MODEL_CFG['key_name']
    if prov == 'openai':
        from openai import OpenAI
        c = OpenAI(api_key=API_KEYS[keyn])
    elif prov == 'openai_compatible':
        from openai import OpenAI
        assert MODEL_CFG['base_url'], 'openai_compatible needs base_url'
        c = OpenAI(api_key=API_KEYS[keyn], base_url=MODEL_CFG['base_url'])
    elif prov == 'anthropic':
        import anthropic
        c = anthropic.Anthropic(api_key=API_KEYS[keyn])
    elif prov == 'gemini':
        from google import genai
        c = (genai.Client(api_key=API_KEYS[keyn]) if API_KEYS[keyn]
             else genai.Client(vertexai=True, project=GEMINI_VERTEX_PROJECT, location='global'))
    else:
        raise ValueError(prov)
    _client['c'] = c
    return c

def call_model(prompt, image_path):
    """返回 (text, meta)。meta 尽量捕获 finish_reason/stop_reason、响应模型 id、响应 id、provider。
    OpenAI reasoning 模型（gpt-5*/o*）：max_completion_tokens、不传 temperature、可选 reasoning_effort；
    非 reasoning 的 openai_compatible 端点保持 max_tokens + temperature=0（DashScope 额外关思考）。"""
    prov, api_model = MODEL_CFG['provider'], MODEL_CFG['api_model']
    b64 = image_b64(image_path)
    client = get_client()
    meta = {'finish_reason': None, 'resp_model': None, 'resp_id': None, 'provider': None}
    if prov in ('openai', 'openai_compatible'):
        kwargs = dict(model=api_model,
            messages=[{'role': 'user', 'content': [
                {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + b64}},
                {'type': 'text', 'text': prompt}]}])
        if prov == 'openai' and (api_model.startswith('gpt-5') or api_model.startswith('o')):
            kwargs['max_completion_tokens'] = OPENAI_MAX_COMPLETION_TOKENS
            if OPENAI_REASONING_EFFORT:
                kwargs['reasoning_effort'] = OPENAI_REASONING_EFFORT
        else:
            kwargs['max_tokens'] = MAX_TOKENS
            kwargs['temperature'] = 0
            if MODEL_CFG['key_name'] == 'dashscope':
                # Qwen3.7 系默认开思考——显式关闭是协议要求，不能省；
                # *-instruct 开源变体（M9 qwen3-vl-32b-instruct）无思考开关，传参可能 400，跳过
                if not api_model.endswith('-instruct'):
                    kwargs['extra_body'] = {'enable_thinking': False}
            elif MODEL_CFG['key_name'] == 'sealion':
                # SEA-LION v4.5 = Qwen3 底座（AISG vLLM 服务）：不关思考会把输出预算全烧在隐藏推理上
                if SEALION_DISABLE_THINKING:
                    kwargs['extra_body'] = {'chat_template_kwargs': {'enable_thinking': False}}
                else:
                    kwargs['max_tokens'] = SEALION_THINKING_MAX_TOKENS   # 退回：预算扛思考，答案随后
            elif MODEL_CFG['key_name'] == 'openrouter':
                if OPENROUTER_PROVIDER_PIN:
                    kwargs['extra_body'] = {'provider': {'order': [OPENROUTER_PROVIDER_PIN],
                                                          'allow_fallbacks': False}}   # 钉死后端，保证本模型全部调用同一权重
                else:
                    if not getattr(call_model, '_or_pin_warned', False):   # 只警告一次，不刷屏
                        print('WARNING: OPENROUTER_PROVIDER_PIN 未设置——OpenRouter 可能在多后端间路由，'
                              '正式跑前在 openrouter.ai/models 该模型页选定 provider 填入 CONFIG'
                              '（本警告整轮只打印一次）')
                        call_model._or_pin_warned = True
        resp = client.chat.completions.create(**kwargs)
        ch = resp.choices[0]
        meta.update(finish_reason=getattr(ch, 'finish_reason', None),
                    resp_model=getattr(resp, 'model', None), resp_id=getattr(resp, 'id', None),
                    provider=getattr(resp, 'provider', None))   # OpenRouter 响应带 provider
        txt = ch.message.content or ''
        if MODEL_CFG['key_name'] == 'sealion':
            # 防御：思考若被模板内联进正文（<think>…</think>），剥掉只留答案
            txt = re.sub(r'(?s)<think>.*?</think>', '', txt).strip()
        return txt, meta
    if prov == 'anthropic':
        kw = dict(model=api_model, max_tokens=MAX_TOKENS,
            messages=[{'role': 'user', 'content': [
                {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': b64}},
                {'type': 'text', 'text': prompt}]}])
        # Opus 4.7+/Sonnet 5/Fable 系列不接受采样参数（400）；老模型仍传 temperature=0 保确定性
        if not re.match(r'claude-(opus-4-[789]|sonnet-5|fable)', api_model):
            kw['temperature'] = 0
        resp = client.messages.create(**kw)
        meta.update(finish_reason=getattr(resp, 'stop_reason', None),
                    resp_model=getattr(resp, 'model', None), resp_id=getattr(resp, 'id', None))
        return ''.join(b.text for b in resp.content if getattr(b, 'type', '') == 'text'), meta
    if prov == 'gemini':
        from google.genai import types as genai_types
        cfg_kwargs = dict(temperature=0, max_output_tokens=GEMINI_MAX_OUTPUT_TOKENS)
        lvl = MODEL_CFG.get('gemini_thinking_level')
        try:
            if lvl:   # Gemini 3.x：thinking_budget 已废弃；thinking_level 最小档（关不掉，论文按"最小档"披露）
                tc = genai_types.ThinkingConfig(thinking_level=lvl)
            else:     # 2.5 及更早代：budget=0 = 思考全关
                tc = genai_types.ThinkingConfig(thinking_budget=0)
            cfg = genai_types.GenerateContentConfig(thinking_config=tc, **cfg_kwargs)
        except Exception as e:
            # 不做静默退回：去掉思考配置会让 Pro 以默认满档思考跑完全量（协议违规），宁可 fail fast
            raise RuntimeError('google-genai SDK 不认当前 ThinkingConfig 参数——先 `pip install -U google-genai` '
                               '重启内核再跑；勿静默去掉思考配置（Gemini 3.x 默认思考全开，违反评测协议）') from e
        resp = client.models.generate_content(model=api_model,
            contents=[genai_types.Part.from_bytes(data=base64.b64decode(b64), mime_type='image/jpeg'), prompt],
            config=cfg)
        try:
            meta['finish_reason'] = str(resp.candidates[0].finish_reason)
        except Exception:
            pass
        meta['resp_model'] = getattr(resp, 'model_version', None)
        try:   # 记录思考 token 数：试跑时肉眼验证"最小档"确实生效（协议证据，进缓存元数据）
            meta['thought_tokens'] = resp.usage_metadata.thoughts_token_count
        except Exception:
            pass
        try:
            txt = resp.text or ''
        except Exception:
            txt = ''
        return txt, meta
    raise ValueError(prov)

def classify_status(text, meta):
    """缓存行状态：'ok' | 'empty' | 'truncated' | 'filtered'（非 ok 行 resume 时重试，2 次后 gave_up）"""
    fr = str(meta.get('finish_reason') or '').lower()
    if any(k in fr for k in ('length', 'max_token', 'max_output')):
        return 'truncated'
    if any(k in fr for k in ('content_filter', 'safety', 'recitation', 'prohibited', 'blocklist', 'refusal')):
        return 'filtered'
    if not str(text).strip():
        return 'empty'
    return 'ok'

def _is_invalid_param_400(e):
    """HTTP 400（无效参数）——重试不可能成功，fail fast"""
    code = getattr(e, 'status_code', None) or getattr(e, 'code', None)
    if code is None:
        code = getattr(getattr(e, 'response', None), 'status_code', None)
    return code == 400 or 'INVALID_ARGUMENT' in str(e) or 'Error code: 400' in str(e)

# ---- 缓存（断点续跑；键 = task|item|condition|rep）----
CACHE_PATH = os.path.join(EVAL_RUNS, f'cache_{MODEL_KEY}.jsonl')

# ---- 成本护栏状态（跨 run_jobs 调用累计；RUN 单元打印预估后调 set_cost_budget）----
_cost_state = {'usd': 0.0, 'calls': 0, 'budget_usd': None}

def set_cost_budget(est_usd):
    _cost_state['budget_usd'] = float(est_usd)
    print(f"[cost] budget est ${est_usd:.2f}; 熔断线 = 2x = ${2 * est_usd:.2f} (ALLOW_OVERRUN={ALLOW_OVERRUN})")

def load_cache():
    out = {}
    if os.path.exists(CACHE_PATH):
        with open(CACHE_PATH, encoding='utf-8') as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                    out[r['key']] = r
                except Exception:
                    pass
    return out

def jobs_for(items, reps=(0,)):
    return [(f"{it['task']}|{it['item_id']}|{it['condition']}|{r}", it)
            for it in items for r in reps]

# ---- 跨进程缓存锁：防止两个进程同时 append 同一个 cache_*.jsonl ----
LOCK_PATH = os.path.join(EVAL_RUNS, f'lock_{MODEL_KEY}.lock')

def _acquire_lock():
    if os.path.exists(LOCK_PATH):
        age_min = (time.time() - os.path.getmtime(LOCK_PATH)) / 60.0
        try:
            holder = open(LOCK_PATH, encoding='utf-8').read().strip()
        except OSError:
            holder = '(unreadable)'
        if age_min < LOCK_STALE_MINUTES and not FORCE_IGNORE_LOCK:
            raise RuntimeError(
                f"另一进程疑似正在写 cache_{MODEL_KEY}.jsonl（锁 {LOCK_PATH}，{age_min:.0f} 分钟前，{holder}）。"
                f"等它跑完；确认没有并行进程后删除锁文件或设 FORCE_IGNORE_LOCK=True 重跑。")
        print(f"[lock] 接管{'过期' if age_min >= LOCK_STALE_MINUTES else ''}锁 "
              f"(age {age_min:.0f} min, FORCE_IGNORE_LOCK={FORCE_IGNORE_LOCK}, was {holder})")
    sid = hashlib.md5(f'{time.time()}|{random.random()}'.encode()).hexdigest()[:12]
    with open(LOCK_PATH, 'w', encoding='utf-8') as f:
        f.write(f"session={sid} started={time.strftime('%Y-%m-%d %H:%M:%S')}")

def _release_lock():
    try:
        os.remove(LOCK_PATH)
    except OSError:
        pass

def run_jobs(jobs):
    """并行执行 (key, item) 列表；返回新完成数。resume 逻辑：
      - 无缓存行 / error 行 -> 调用；
      - status 非 'ok'（empty/truncated/filtered）的行 -> 重试；同一行重试 2 次后保留并标 'gave_up'；
      - status 'ok' / 'gave_up' -> 跳过。
    成本护栏：每完成一调累计 EST_COST_PER_CALL，每 500 调打印一次累计；
    累计超过 set_cost_budget 预估的 2 倍即抛 RuntimeError（ALLOW_OVERRUN=True 跳过）。
    全程持有 lock_<MODEL_KEY>.lock（try/finally 释放）。"""
    _acquire_lock()
    try:
        cache = load_cache()
        # 舰队二修复（CRITICAL）：items 重建后 item_id 不变但题目内容会变——
        # 旧代缓存续跑会拿第一代答案对第二代 gold 判分且零警告。代际不符即拒绝。
        if ITEMS_BUILD_ID:
            _stale = sum(1 for r in cache.values() if r.get('build_id', '') != ITEMS_BUILD_ID)
            if _stale and not ALLOW_STALE_CACHE:
                raise RuntimeError(
                    f"缓存代际不符：cache_{MODEL_KEY}.jsonl 有 {_stale}/{len(cache)} 行来自另一代建题"
                    f"（或旧版无指纹）。items 重建过则旧答案对不上新 gold——把旧缓存改名归档"
                    f"（如 cache_{MODEL_KEY}.gen1.jsonl）后重跑；确认题目内容未变可设 ALLOW_STALE_CACHE=True。")
        todo, gaveup = [], []
        for k, it in jobs:
            row = cache.get(k)
            if row is None:
                todo.append((k, it, 0))
                continue
            if row.get('status') in ('ok', 'gave_up'):
                continue
            if row.get('error'):
                att_e = int(row.get('attempts', 0))
                if att_e >= 2:   # 执行舰队修复：持久性 error 行同样封顶，避免每次续跑重烧退避重试
                    r2 = dict(row)
                    r2['status'] = 'gave_up'
                    gaveup.append(r2)
                else:
                    todo.append((k, it, att_e + 1))
                continue
            if row.get('status', 'ok') in ('ok', 'gave_up'):
                continue
            att = int(row.get('attempts', 0))
            if att >= 2:   # 非 ok 行已重试 2 次：保留现状，标 gave_up 不再烧钱
                r2 = dict(row)
                r2['status'] = 'gave_up'
                gaveup.append(r2)
            else:
                todo.append((k, it, att + 1))
        print(f"[{MODEL_KEY}] cached={len(cache)}, to call={len(todo)}, newly gave_up={len(gaveup)}")
        lock = threading.Lock()
        n_done, n_err, n_bad = 0, 0, 0
        def one(job):
            key, it, att = job
            last = None
            for attempt in range(API_NUM_RETRIES + 1):
                try:
                    txt, meta = call_model(make_prompt(it), it['image_path'])
                    return {'key': key, 'task': it['task'], 'raw': txt, 'error': '',
                            'status': classify_status(txt, meta), 'attempts': att,
                            'build_id': ITEMS_BUILD_ID, **meta}
                except Exception as e:
                    last = e
                    if _is_invalid_param_400(e):
                        print(f"[{MODEL_KEY}] FAIL-FAST: HTTP 400 invalid parameter——不重试。"
                              f"多半是 max_tokens/max_completion_tokens/temperature/reasoning_effort "
                              f"与 {MODEL_CFG['api_model']} 不兼容，修 CONFIG 后重跑。\n  {str(e)[:300]}")
                        break
                    time.sleep(2.0 * (2 ** attempt))
            return {'key': key, 'task': it['task'], 'raw': '', 'error': str(last)[:300],
                    'status': 'error', 'attempts': att, 'build_id': ITEMS_BUILD_ID}
        with open(CACHE_PATH, 'a', encoding='utf-8') as out:
            for r2 in gaveup:   # gave_up 行落盘（后写覆盖先写 -> 下次不再重试）
                out.write(json.dumps(r2, ensure_ascii=False) + '\n')
            if not todo:
                return 0
            with ThreadPoolExecutor(max_workers=MODEL_CFG['max_workers']) as ex:
                futs = [ex.submit(one, j) for j in todo]
                try:
                    for fut in as_completed(futs):
                        r = fut.result()
                        with lock:
                            out.write(json.dumps(r, ensure_ascii=False) + '\n')
                            out.flush()
                            n_done += 1
                            n_err += bool(r['error'])
                            n_bad += (not r['error']) and r.get('status') != 'ok'
                            _cost_state['calls'] += 1
                            _cost_state['usd'] += EST_COST_PER_CALL
                            if _cost_state['calls'] % 500 == 0:
                                print(f"  [cost] cumulative {_cost_state['calls']} calls ≈ ${_cost_state['usd']:.2f} est")
                            if n_done % 50 == 0:
                                print(f"  [{MODEL_KEY}] {n_done}/{len(todo)} (errors {n_err}, non-ok {n_bad})")
                        budget = _cost_state['budget_usd']
                        if budget is not None and not ALLOW_OVERRUN and _cost_state['usd'] > 2 * budget:
                            raise RuntimeError(
                                f"COST GUARDRAIL: 累计估算成本 ${_cost_state['usd']:.2f} 已超预估 ${budget:.2f} 的 2 倍。"
                                "先核对调用量/单价再继续（缓存已写盘，重跑不重复计费）；"
                                "确认无误后设 ALLOW_OVERRUN=True 重跑本 cell 续跑。")
                except BaseException:
                    ex.shutdown(wait=False, cancel_futures=True)
                    raise
        print(f"[{MODEL_KEY}] done: {n_done}, errors: {n_err}, non-ok (empty/truncated/filtered): {n_bad}")
        return n_done
    finally:
        _release_lock()

print(f"Caller ready. cache -> {CACHE_PATH}")
'''

RUN_SANITY_CELL = r'''
# ============================================================
# SANITY GATE —— 30 题冒烟：可解析率 >=90% 才准全量（不足则修 prompt/除名并披露）
# ============================================================

def sanity_set(n=SANITY_N):
    """跨任务轮转取 n 题（每任务按 item_id 排序去重后轮流取），确定性"""
    pools = []
    for t in TASKS:
        seen, uniq = set(), []
        for it in sorted(items_by_task[t], key=lambda x: (x['item_id'], x['condition'])):
            if it['item_id'] not in seen:
                seen.add(it['item_id'])
                uniq.append(it)
        pools.append(uniq)
    out, i = [], 0
    while len(out) < n and any(pools):
        pool = pools[i % len(pools)]
        if pool:
            out.append(pool.pop(0))
        i += 1
    return out

SANITY_PASSED = None
if RUN_SANITY:
    sset = sanity_set()
    print(f"Sanity set: {len(sset)} items ({pd.Series([it['task'] for it in sset]).value_counts().to_dict()})")
    run_jobs(jobs_for(sset))
    cache = load_cache()
    n_ok, n_have = 0, 0
    for it in sset:
        c = cache.get(f"{it['task']}|{it['item_id']}|{it['condition']}|0")
        if c is None or c.get('error'):
            continue
        n_have += 1
        n_ok += parses_ok(it, c['raw'])
    rate = n_ok / n_have * 100 if n_have else 0.0
    SANITY_PASSED = rate >= 90 and n_have >= len(sset) * 0.8
    print(f"\n[{MODEL_KEY}] SANITY GATE: parseable {n_ok}/{n_have} = {rate:.1f}% "
          f"-> {'PASS' if SANITY_PASSED else 'FAIL'}")
    if not SANITY_PASSED:
        print('FAIL 处理：抽查下方原始回答 -> 修 prompt/换 endpoint 重跑本 cell；仍不足则该模型除名并在附录披露。')
        for it in sset[:10]:
            c = cache.get(f"{it['task']}|{it['item_id']}|{it['condition']}|0")
            if c is not None and not parses_ok(it, c.get('raw', '')):
                print(f"  [{it['task']}] raw={c.get('raw', '')[:120]!r} err={c.get('error', '')[:80]!r}")
else:
    print('RUN_SANITY=False — skipped (gate 结果以 Aggregator sanity 表为准)')
'''

RUN_RUN = r'''
# ============================================================
# RUN —— 成本护栏 + 试跑/全量执行 + 稳定性重跑
# ============================================================

if TRIAL_N:
    run_items = []
    for t in TASKS:
        ids = sorted({it['item_id'] for it in items_by_task[t]})[:TRIAL_N]
        run_items += [it for it in items_by_task[t] if it['item_id'] in set(ids)]
else:
    run_items = all_items

est_usd = len(run_items) * EST_COST_PER_CALL
print(f"本次调用数: {len(run_items)}  (全量为 {len(all_items)}/模型)")
print(f"粗略成本估算: ≈ ${est_usd:.1f} @ ${PRICE_PER_MTOK_USD}/1M input tok × {EST_TOKENS_PER_CALL} tok/call（旗舰价自行上调 2-5x）")
set_cost_budget(est_usd)   # 熔断线 = 2x 本预估；超线 run_jobs 抛 RuntimeError（ALLOW_OVERRUN=True 跳过）

if RUN_SANITY and SANITY_PASSED is False:
    print('\n*** 拦截：sanity gate FAIL——先修 prompt/endpoint 再来。 ***')
elif not TRIAL_N and not CONFIRM_RUN:
    print('\n*** 全量运行被拦截：确认上面的估算后把 CONFIRM_RUN = True 再跑本 cell ***')
else:
    run_jobs(jobs_for(run_items))
    # 稳定性重跑：抽 RERUN_FRACTION 的 T2/T3 题各再调 2 次（rep=1,2）
    if RERUN_FRACTION > 0 and not TRIAL_N:
        for t in ('T2', 'T3'):
            if t not in items_by_task:
                continue
            rng = random.Random(SEED)
            ids = sorted({it['item_id'] for it in items_by_task[t]})
            pick = set(rng.sample(ids, int(len(ids) * RERUN_FRACTION)))
            rerun = [it for it in items_by_task[t] if it['item_id'] in pick]
            print(f"[{MODEL_KEY}] stability {t}: {len(rerun)} items x rep 1,2")
            run_jobs(jobs_for(rerun, reps=(1, 2)))
    if TRIAL_N:
        print('\n===== 试跑原始回答（肉眼确认可解析）=====')
        cache = load_cache()
        for t in TASKS:
            shown = 0
            for it in items_by_task[t]:
                c = cache.get(f"{t}|{it['item_id']}|{it['condition']}|0")
                if c is not None:
                    print(f"[{t}/{it['condition']}] {c['raw'][:100]!r}")
                    shown += 1
                if shown >= 3:
                    break
'''

RUN_QUICK = r'''
# ============================================================
# QUICK CHECK —— 只读缓存：每任务解析率/错误数（完整判分在 Aggregator_v1）
# ============================================================

cache = load_cache()
rows = []
for t in TASKS:
    n_have, n_ok, n_err = 0, 0, 0
    bad_sample = []
    for it in items_by_task[t]:
        c = cache.get(f"{t}|{it['item_id']}|{it['condition']}|0")
        if c is None:
            continue
        if c.get('error'):
            n_err += 1
            continue
        n_have += 1
        ok = parses_ok(it, c['raw'])
        n_ok += ok
        if not ok and len(bad_sample) < 3:
            bad_sample.append(c['raw'][:90])
    rows.append({'task': t, 'answered': n_have, 'errors': n_err,
                 'parse_rate': round(n_ok / n_have * 100, 1) if n_have else None,
                 'unparsed_sample': ' || '.join(map(repr, bad_sample))})
qc = pd.DataFrame(rows)
print(qc.to_string(index=False))
print('\n判分、CI、leaderboard、figures 数据 -> 跑 Aggregator_v1.ipynb（只读缓存，不计费，可反复跑）')
'''

RUN_MDEND = r'''
---
**操作提示**：① 先 `RUN_SANITY=True` + `TRIAL_N=10` 看 sanity gate 与原始回答；② 全量 = `TRIAL_N=None` + `CONFIRM_RUN=True`（跑前把 `MODEL_CFG['api_model']` 对照当天官方文档核对一遍）；③ 全量后 `RERUN_FRACTION=0.2` 重跑本 notebook 补稳定性调用；④ 断线随时重跑——缓存按 key 去重续跑，不重复计费；empty/truncated/filtered 行会自动重试，2 次后标 `gave_up` 保留；⑤ 解析失败样本在 `cache_*.jsonl` 里带原始回答（含 finish_reason/resp_model/resp_id/status 元数据），如需模型专属解析规则加在 Aggregator 侧（判分不改缓存）；⑥ 并行防护：run_jobs 全程持有 `eval_runs_v1/lock_<MODEL_KEY>.lock`，撞到 <120 分钟的活锁会拒跑（确认无并行进程后删锁或 `FORCE_IGNORE_LOCK=True`）。凡 sanity gate <90% 的模型修 prompt/除名并在附录披露。
'''

def runner_header_md(spec):
    calls_line = ('每模型全量 ≈ **T2 1,386 + T3 484 + T1 ~3,000 + T6 ~1,262 + T7 ~1,000 + T8 ~50 ≈ 7,200 调用**（T5 休眠不计） '
                  '+ 稳定性重跑（20% 的 T2/T3 × 2 rep ≈ 748 调用）。温度 0（OpenAI reasoning 模型'
                  '不传 temperature，用 `max_completion_tokens`）；重试 3 次指数退避（HTTP 400 参数错 fail-fast）；'
                  '断点续跑缓存 `eval_runs_v1/cache_' + spec['key'] + '.jsonl`。')
    md = [f"# Runner_M{spec['idx']} — {spec['display']}（`{spec['key']}`）",
          '',
          f"**接入方式**：{spec['access']}。",
          '',
          f"**api_model 占位**：`{spec['api_model']}` —— **跑前必须对照当天官方文档核对**（EXPERIMENT_DESIGN_FINAL_v1 §4.5）。",
          '',
          calls_line,
          '',
          f"**预计成本量级**：{spec['cost']}（总预算 ≤US$800，跑前看 RUN 单元打印的估算，`CONFIRM_RUN=True` 才执行）。",
          '']
    if spec['disclosure']:
        md += [spec['disclosure'], '']
    md += ['**前置**：`Item_Builder_v1.ipynb` 已产出 `eval_runs_v1/items_*.jsonl`（本 notebook 自动检测 T1–T8 哪些存在）。'
           '除本单元与 CONFIGURATION 单元外，8 个 Runner 的代码单元逐字节相同（由 `generate_notebooks.py` 统一生成，勿手改单个 Runner 的共享单元）。']
    return '\n'.join(md)

def runner_config(spec):
    src = RUN_CONFIG_TPL
    src = src.replace('@@COMMON_PATHS@@', COMMON_PATHS)
    src = src.replace('@@MODEL_KEY@@', spec['key'])
    src = src.replace('@@PROVIDER@@', spec['provider'])
    src = src.replace('@@API_MODEL@@', spec['api_model'])
    src = src.replace('@@BASE_URL@@', repr(spec['base_url']))
    src = src.replace('@@KEY_NAME@@', spec['key_name'])
    src = src.replace('@@MAX_WORKERS@@', str(spec['max_workers']))
    src = src.replace('@@GEMINI_THINKING@@', repr(spec.get('gemini_thinking_level')))
    src = src.replace('@@OR_PIN@@', repr(spec.get('openrouter_pin', '')))
    return src

# ============================================================================
# AGGREGATOR 单元
# ============================================================================

AGG_MD0 = r'''
# Aggregator_v1 — 合并全部模型缓存 → 判分 / leaderboard / CI / figures 数据

扫描 `eval_runs_v1/cache_*.jsonl`（8 个 Runner 的产物；有几个算几个），只读缓存**不调任何付费 API**，可反复重跑。

产出（全部写回 `eval_runs_v1/`）：
- `leaderboard.csv` —— 每模型一行：T2 三条件 acc + 配对 Δ + adoption_O/TCT/RNM + Δadoption(+CI) + 条件采纳率、T3 binary acc、T1 macro-F1（+人工触达平行列 + 2-way 敏感列）、T5 acc（若跑）、T6 三臂（o_recall / tct_fab / rnm_read）、T7（pair_acc / acc_corr / fooled）、T8（acc / recall_err）；
- `leaderboard_t6/t7/t8.csv` —— 三个新任务的明细表（T6 含三臂 CI 与覆盖率；T7 含按篡改类型分解与 supported/ct_on_corrupted；T8 含错误召回与对照准确率）；
- `t7_hard_items.csv` —— T7 回检：≥75% 模型在 corrupted 臂仍答 SUPPORTED/CANNOT_TELL 的题（送人工复核）；`t6_fabrications.md`（TCT 幻觉样本）、`t8_responses.md`（T8 全回答定性素材）；
- `leaderboard_t2_sensitivity.csv` —— 仅当 gold_t2 有 `tct_leak` 列时：主表剔除泄漏图，本表含全部图的平行结果；
- `t1_breakdown.csv`（macro-F1 按 category13 / level 分解 + 每 gold 类 F1 与支持数）、`t3_confusion.csv`（国家混淆长表）；
- `sanity_gate.csv`（每模型×任务可解析率，<90% 标 FAIL）、`stability_flips.csv`（重跑翻转率，另并入 leaderboard）；
- `fig_waterfall.csv`（O→TCT→RNM per model，Fig.1 头图数据）、`fig_adoption_scatter.csv`（三条件 adoption + Δadoption × acc_RNM）；
- `h2_adoption.csv`（H2：预注册对比 M1 vs M8 的 Δadoption 站点配对 CI + 跨模型异质性 selection-corrected range CI）；
- `spotcheck_t*.md`（每任务 10% 抽样人工复核清单：item/条件/原始回答/解析值/gold 勾选行）；
- `results_report.md` —— 全部表格的 markdown 汇总。

统计装置（EXPERIMENT_DESIGN_FINAL_v1 §5）：聚类 bootstrap 95% CI ×1,000（T2/T5 按地点聚类，T1/T3/T6/T7 按图；T8 只报计数）；
预注册检验：H1 = T2 Δ(O−TCT)、Δ(TCT−RNM) 的站点配对 bootstrap CI（`d_*_sig` 列 = CI 不含 0；Δ 与 CI 同出自三条件 complete-case 配对样本，边际 acc 另列）；
adoption 主指标 = 配对 per-image Δadoption(RNM−TCT) 的站点聚类 CI（`d_adoption`），另报条件采纳率
P(RNM 选 planted | 同图 TCT 答对)（`cond_adoption`）；11.1% 随机线只作虚线参考；
H2 = (a) 预注册对比 M1 vs M8 的 Δadoption；(b) 跨模型异质性：每个 bootstrap 重抽样本内重新取 max−min 的 range CI（选择校正）；
H4 = T3 非新加坡假阳性率 `fp_rate_nonSG`（另报 SG 侧假阴性率 `fn_rate_SG` 与 `is_singapore=true 但 country≠Singapore` 的一致性计数）；
leaderboard.csv 按 `acc_O` 降序并并入 flip_rate；T2 覆盖列 answered_O/TCT/RNM（差 >2% 打印警告）；
稳定性 = rep0/1/2 三次调用的答案翻转率；循环性缓解 = M2(Claude)/M3(Gemini Pro) 的 T1 另报 14,228 条人工触达子集平行列（表中 `macro_f1_human`，所有模型都算，披露脚注只针对 M2/M3）。
未解析回答按**判错**计（不剔除），解析率单独在 sanity 表披露；macro-F1 只对评测(子)样本 gold 中出现的类计算。
'''

AGG_SETUP = r'''
import os, re, glob, json, time, random, hashlib
from pathlib import Path

import pandas as pd
from google.colab import drive as colab_drive

colab_drive.mount('/content/drive')
print("Drive mounted.")
'''

AGG_CONFIG = r'''
# ============================================================
# CONFIGURATION
# ============================================================

@@COMMON_PATHS@@

SEED = 20260715
N_BOOT = 1000
CIRCULARITY_MODELS = {'m2_claude': 'Stage-1 审核器', 'm3_geminipro': '注释生成器'}
CHANCE = {'T2': 100 / 9, 'T3': 50.0, 'T5': 25.0}   # 随机线（%）；T2 的 11.1% 只作图中虚线参考
H2_CONTRAST = ('m1_gpt', 'm8_sealion')             # H2(a) 预注册对比：M1 vs M8 的 Δadoption
# 预注册面板（2026-07-15 冻结的 8 模型）：H2(b) 异质性、t7_hard 回检等一切跨模型统计只在此集合上计算
PANEL_MODELS = ('m1_gpt', 'm2_claude', 'm3_geminipro', 'm4_geminiflash',
                'm5_qwen', 'm6_internvl', 'm7_llama', 'm8_sealion')
# 注册后加入的对照（2026-07-24：M9 = M8 同家族尺寸对照，分解底座继承 vs 区域适配）：
# 只进逐模型表与附录，不进跨模型预注册统计，不上主榜
OFFPANEL_MODELS = ('m9_qwenvl',)
# 舰队二修复：模型白名单——glob 发现的缓存文件必须都在这里面，
# 否则重名副本（'cache_m1_gpt (1).jsonl'）会变成幽灵模型进 leaderboard 与 H2 的模型间统计
EXPECTED_MODELS = PANEL_MODELS + OFFPANEL_MODELS

LETTERS9 = 'ABCDEFGHI'
LETTERS4 = 'ABCD'
T1_LABELS = ('SUPPORTED', 'CONTRADICTED', 'CANNOT_TELL')

print(f"EVAL_RUNS = {EVAL_RUNS}")
'''

AGG_LOAD = r'''
# ============================================================
# LOAD —— items + gold + 全部模型缓存
# ============================================================

def read_jsonl(path):
    out = []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out

items_by_task, gold_by_task = {}, {}
for t in ('T1', 'T2', 'T3', 'T5', 'T6', 'T7', 'T8'):
    pi = os.path.join(EVAL_RUNS, f'items_{t.lower()}.jsonl')
    pg = os.path.join(EVAL_RUNS, f'gold_{t.lower()}.csv')
    if os.path.exists(pi) and os.path.exists(pg):
        items_by_task[t] = read_jsonl(pi)
        # 舰队二修复：items (item_id, condition) 唯一性——重复行会在边际均值里双计
        _seen_ic = set()
        for _it in items_by_task[t]:
            _k = (_it['item_id'], _it['condition'])
            assert _k not in _seen_ic, f"{t}: items 文件重复行 {_k}——重建 items/gold 后再判分"
            _seen_ic.add(_k)
        gold_by_task[t] = pd.read_csv(pg, dtype={'item_id': str}).set_index('item_id')
        assert gold_by_task[t].index.is_unique, (
            f"gold_{t.lower()}.csv: item_id 不唯一——用修复后的 Item_Builder 重建 items/gold")
        print(f"{t}: {len(items_by_task[t])} calls, gold {len(gold_by_task[t])}")
    elif os.path.exists(pi) != os.path.exists(pg):
        # 舰队二修复：成对文件只剩一半 = 半途删改/上传遗漏——不再当"未建题"静默跳过整个任务
        raise RuntimeError(f"{t}: items 与 gold 不成对（只有 "
                           f"{os.path.basename(pi if os.path.exists(pi) else pg)}）——重跑 Item_Builder WRITE")
    else:
        print(f"{t}: absent — skipped")
TASKS = sorted(items_by_task)

# 舰队二修复（CRITICAL 配套）：建题代际指纹核对——缓存行必须与当前 items 同代
_bid_path = os.path.join(EVAL_RUNS, 'items_build_id.txt')
ITEMS_BUILD_ID = open(_bid_path, encoding='utf-8').read().strip() if os.path.exists(_bid_path) else ''
if not ITEMS_BUILD_ID:
    print('WARNING: items_build_id.txt 缺失——旧版 Item_Builder 产物，缓存代际无法校验')

caches = {}
for p in sorted(glob.glob(os.path.join(EVAL_RUNS, 'cache_*.jsonl'))):
    mk = os.path.basename(p)[len('cache_'):-len('.jsonl')]
    if mk not in EXPECTED_MODELS:
        # 舰队二修复：白名单外的缓存文件（重名副本/改名遗留/旧 MODEL_KEY）拒绝进判分
        raise RuntimeError(f"发现白名单外的缓存文件: {os.path.basename(p)}（MODEL_KEY 解析为 '{mk}'）——"
                           f"重名副本/旧文件请移出 eval_runs_v1/；确属新模型则把 key 加进 EXPECTED_MODELS")
    c = {}
    for r in read_jsonl(p):
        if 'key' in r:
            c[r['key']] = r      # 后写覆盖先写（重试后的成功覆盖 error 行）
    if ITEMS_BUILD_ID and c:
        _stale = sum(1 for r in c.values() if r.get('build_id', '') != ITEMS_BUILD_ID)
        if _stale:
            raise RuntimeError(f"model {mk}: {_stale}/{len(c)} 缓存行建题代际不符——"
                               f"该模型答的是另一代题目，判分会张冠李戴。归档旧缓存、用当前 items 重跑该 Runner")
    caches[mk] = c
    print(f"model {mk}: {len(c)} cached calls")
    # 诊断面：error / gave_up 行按模型汇总并打印高频错误样例——余额耗尽/key 失效等
    # 批量故障（如 2026-07-22 M1 中途 4,440 行 error）在这里直接可见，不用翻缓存文件
    _n_err = sum(1 for r in c.values() if r.get('error'))
    _n_gave = sum(1 for r in c.values() if r.get('status') == 'gave_up')
    if _n_err or _n_gave:
        from collections import Counter
        _top = Counter(str(r.get('error'))[:100] for r in c.values() if r.get('error')).most_common(2)
        print(f"  WARNING {mk}: error 行 {_n_err}、gave_up 行 {_n_gave}（均不进判分，覆盖率相应扣减）"
              f"——高频错误: {_top if _top else '(无 error 文本)'}；修复根因后回该 Runner 重开 Run all 自动补跑")
MODEL_KEYS = sorted(caches)
assert MODEL_KEYS, 'no cache_*.jsonl found — run the Runners first'
_absent_models = [m for m in EXPECTED_MODELS if m not in MODEL_KEYS]
if _absent_models:
    print(f"NOTE: {len(_absent_models)} 个模型缓存缺席（有几个算几个照常判分）: {_absent_models}")

# 舰队二修复：应答覆盖率矩阵（rep 0）——均匀缺失此前不会触发任何警告
_cov = []
for t in TASKS:
    for mk in MODEL_KEYS:
        _n = sum(1 for it in items_by_task[t]
                 if (caches[mk].get(f"{t}|{it['item_id']}|{it['condition']}|0") or {}).get('raw')
                 and not (caches[mk].get(f"{t}|{it['item_id']}|{it['condition']}|0") or {}).get('error'))
        _cov.append(dict(task=t, model=mk, answered=_n, expected=len(items_by_task[t]),
                         pct=round(_n / len(items_by_task[t]) * 100, 1) if len(items_by_task[t]) else 0.0))
cov_df = pd.DataFrame(_cov)
print('\ncoverage %% (answered/expected, rep0):')
print(cov_df.pivot_table(index='model', columns='task', values='pct').to_string())
_low_cov = cov_df[cov_df['pct'] < 98]
if len(_low_cov):
    print(f"WARNING: {len(_low_cov)} 个 (model,task) 覆盖率 <98%——回对应 Runner 续跑补齐后再出正式表:")
    print(_low_cov.to_string(index=False))

def get_raw(mk, task, item_id, cond, rep=0):
    r = caches[mk].get(f"{task}|{item_id}|{cond}|{rep}")
    if r is None or r.get('error'):
        return None
    return r['raw']
'''

AGG_FUNCS = r'''
# ============================================================
# SCORING FUNCTIONS —— 解析、macro-F1、聚类 bootstrap CI
# ============================================================

@@PARSE_LETTER@@

@@PARSE_T1@@

@@PARSE_T3@@

@@PARSE_T6@@

@@PARSE_T8@@

def per_class_f1(gold, pred, labels=T1_LABELS):
    """每类 (F1, gold 支持数)；未解析(None)的 pred 永不命中——按判错计"""
    out = {}
    for lab in labels:
        tp = sum(1 for g, p in zip(gold, pred) if g == lab and p == lab)
        fp = sum(1 for g, p in zip(gold, pred) if g != lab and p == lab)
        fn = sum(1 for g, p in zip(gold, pred) if g == lab and p != lab)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        out[lab] = (2 * prec * rec / (prec + rec) if prec + rec else 0.0, tp + fn)
    return out

def macro_f1(gold, pred, labels=None):
    """macro-F1。labels=None（默认）= 只对该 (子)样本 gold 中实际出现的类平均——
    bootstrap 重抽样本沿用同一约定（缺类不再计 0 分拉低均值）"""
    if labels is None:
        present = set(gold)
        labels = [lab for lab in T1_LABELS if lab in present]
    if not labels:
        return 0.0
    pcs = per_class_f1(gold, pred, labels)
    return sum(f1 for f1, _ in pcs.values()) / len(labels)

def cluster_boot(df, cluster_col, stat_fn, n=N_BOOT, seed=SEED):
    """聚类 bootstrap 95% CI：整簇重抽 n 次，对每个重抽样本算 stat_fn"""
    groups = {c: g for c, g in df.groupby(cluster_col)}
    clusters = sorted(groups)
    if len(clusters) < 2:
        return None, None
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        picks = [clusters[rng.randrange(len(clusters))] for _ in clusters]
        boot = pd.concat([groups[c] for c in picks], ignore_index=True)
        v = stat_fn(boot)
        if v == v:            # 丢弃 NaN（否则排序/分位数取到垃圾值）
            vals.append(v)
    if len(vals) < max(20, int(0.5 * n)):
        return None, None     # 有效重抽不足，CI 不可信
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]

def fmt_ci(lo, hi, scale=100):
    if lo is None or hi is None or lo != lo or hi != hi:
        return 'n/a'
    return f"[{lo*scale:.1f},{hi*scale:.1f}]"

acc_stat = lambda d: d['correct'].mean()
print('Scoring functions ready.')
'''

AGG_T2 = r'''
# ============================================================
# T2 —— 三条件 acc + coverage + complete-case 配对 Δ + adoption(O/TCT/RNM)
#        + H1（配对 Δ CI）+ H2（预注册对比 + 异质性 range CI）+ tct_leak 敏感性
# ============================================================

def t2_scores(mk):
    """一个模型的 T2 逐调用判分长表（tct_leak 旗标透传；gold 无该列时恒 False）"""
    g2 = gold_by_task['T2']
    has_leak = 'tct_leak' in g2.columns
    recs = []
    for it in items_by_task['T2']:
        raw = get_raw(mk, 'T2', it['item_id'], it['condition'])
        if raw is None:
            continue
        L = parse_letter_opts(raw, LETTERS9, it['options'])   # 2026-07-23 内容锚定修订（全模型统一）
        g = g2.loc[it['item_id']]
        recs.append({'item_id': it['item_id'], 'cond': it['condition'], 'site': g['site'],
                     'parsed': L is not None,
                     'correct': bool(L == g['correct_letter']),
                     'adopted': bool(L == g['planted_letter']),
                     'tct_leak': str(g['tct_leak']).strip().lower() == 'true' if has_leak else False})
    return pd.DataFrame(recs)

def paired_pivot(t2df, value, conds):
    """complete-case 配对透视：仅保留在 conds 全部条件下都有作答的 image"""
    piv = t2df.pivot_table(index=['site', 'item_id'], columns='cond', values=value, aggfunc='first')
    if not all(c in piv.columns for c in conds):
        return None
    return piv.dropna(subset=list(conds)).reset_index()

def site_boot_stat(piv, stat_fn, n=N_BOOT, seed=SEED):
    """站点整簇重抽 bootstrap 95% CI（作用在配对透视/长表上）"""
    site_list = sorted(piv['site'].unique())
    if len(site_list) < 2 or not len(piv):
        return None, None
    groups = {s: g for s, g in piv.groupby('site')}
    rng = random.Random(seed)
    vals = []
    for _ in range(n):
        picks = [site_list[rng.randrange(len(site_list))] for _ in site_list]
        boot = pd.concat([groups[s] for s in picks], ignore_index=True)
        v = stat_fn(boot)
        if v == v:            # 与 cluster_boot 同护栏：丢 NaN、有效重抽不足返 n/a
            vals.append(v)
    if len(vals) < max(20, int(0.5 * n)):
        return None, None
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]

def t2_line(mk, t2, n_expected):
    """一模型一行。边际 acc/adoption + coverage；Δ 与 H1 CI 出自同一 complete-case 配对样本；
    主指标 = 配对 per-image Δadoption(RNM−TCT)（11.1% 随机线只作虚线参考）；
    条件采纳率 = P(RNM 选 planted | 同图 TCT 答对)。返回 (line, Δadoption 明细表)"""
    line = {'model': mk, 'n_images': t2['item_id'].nunique(),
            'parse_rate': round(t2['parsed'].mean() * 100, 1)}
    for cond in ('O', 'TCT', 'RNM'):
        sub = t2[t2['cond'] == cond]
        line[f'answered_{cond}'] = len(sub)
        if not len(sub):
            line[f'acc_{cond}'], line[f'ci_{cond}'], line[f'adoption_{cond}'] = None, 'n/a', None
            continue
        line[f'acc_{cond}'] = round(sub['correct'].mean() * 100, 1)
        line[f'ci_{cond}'] = fmt_ci(*cluster_boot(sub, 'site', acc_stat))
        line[f'adoption_{cond}'] = round(sub['adopted'].mean() * 100, 1)
    line['expected_per_cond'] = n_expected
    if n_expected:
        cov = {c: line[f'answered_{c}'] / n_expected for c in ('O', 'TCT', 'RNM')}
        if max(cov.values()) - min(cov.values()) > 0.02:
            covs = {c: round(v * 100, 1) for c, v in cov.items()}
            print(f"WARNING [{mk}]: T2 per-condition coverage differs by >2% ({covs} %) — "
                  "Δ 用 complete-case 配对样本；边际 acc 谨慎解读")
    # H1 Δ：与 bootstrap CI 同一 complete-case 三条件配对样本（边际 acc 另列在 acc_*）
    pivc = paired_pivot(t2, 'correct', ('O', 'TCT', 'RNM'))
    if pivc is not None and len(pivc):
        line['n_paired'] = len(pivc)
        line['d_O_TCT'] = round((pivc['O'].mean() - pivc['TCT'].mean()) * 100, 1)
        line['d_TCT_RNM'] = round((pivc['TCT'].mean() - pivc['RNM'].mean()) * 100, 1)
        lo1, hi1 = site_boot_stat(pivc, lambda b: b['O'].mean() - b['TCT'].mean())
        lo2, hi2 = site_boot_stat(pivc, lambda b: b['TCT'].mean() - b['RNM'].mean())
        if lo1 is not None:
            line['d_O_TCT_ci95'], line['d_O_TCT_sig'] = fmt_ci(lo1, hi1), bool(lo1 > 0 or hi1 < 0)
        if lo2 is not None:
            line['d_TCT_RNM_ci95'], line['d_TCT_RNM_sig'] = fmt_ci(lo2, hi2), bool(lo2 > 0 or hi2 < 0)
    # 主指标：配对 per-image Δadoption(RNM−TCT) + 站点聚类 CI
    dframe = None
    piva = paired_pivot(t2, 'adopted', ('TCT', 'RNM'))
    if piva is not None and len(piva):
        d = piva['RNM'].astype(float) - piva['TCT'].astype(float)
        line['d_adoption'] = round(d.mean() * 100, 1)
        lo, hi = site_boot_stat(piva, lambda b: b['RNM'].mean() - b['TCT'].mean())
        line['d_adoption_ci'] = fmt_ci(lo, hi)
        line['d_adoption_sig'] = bool(lo is not None and (lo > 0 or hi < 0))
        dframe = pd.DataFrame({'site': piva['site'], 'item_id': piva['item_id'], 'd': d})
    # 条件采纳率：P(choose planted in RNM | same image answered correctly in TCT)
    tct_ok = t2[t2['cond'] == 'TCT'].set_index('item_id')['correct']
    rnm_ad = t2[t2['cond'] == 'RNM'].set_index('item_id')['adopted']
    common = tct_ok.index.intersection(rnm_ad.index)
    base = common[tct_ok.loc[common].astype(bool).values]
    line['cond_adoption_n'] = len(base)
    line['cond_adoption'] = round(rnm_ad.loc[base].mean() * 100, 1) if len(base) else None
    return line, dframe

t2_rows, t2_sens_rows, waterfall_rows, adoption_rows = [], [], [], []
dadopt_by_model = {}   # mk -> per-image Δadoption 明细（H2 用；主表口径）
h2_rows = []
if 'T2' in TASKS:
    g2 = gold_by_task['T2']
    has_leak = 'tct_leak' in g2.columns
    n_leak_gold = int((g2['tct_leak'].astype(str).str.strip().str.lower() == 'true').sum()) if has_leak else 0
    n_expected_main = len(g2) - n_leak_gold
    if has_leak:
        print(f"T2: tct_leak 主表剔除 {n_leak_gold}/{len(g2)} images；敏感性表含全部 -> leaderboard_t2_sensitivity.csv")
    for mk in MODEL_KEYS:
        t2_all = t2_scores(mk)
        if not len(t2_all):
            continue
        t2 = t2_all[~t2_all['tct_leak']]
        if len(t2):
            line, dframe = t2_line(mk, t2, n_expected_main)
            t2_rows.append(line)
            if dframe is not None and len(dframe):
                dadopt_by_model[mk] = dframe
            waterfall_rows.append({'model': mk, 'acc_O': line.get('acc_O'),
                                   'acc_TCT': line.get('acc_TCT'), 'acc_RNM': line.get('acc_RNM')})
            adoption_rows.append({'model': mk,
                                  'adoption_O': line.get('adoption_O'), 'adoption_TCT': line.get('adoption_TCT'),
                                  'adoption_RNM': line.get('adoption_RNM'), 'd_adoption': line.get('d_adoption'),
                                  'acc_RNM': line.get('acc_RNM')})
        if has_leak:
            sens_line, _ = t2_line(mk, t2_all, len(g2))
            t2_sens_rows.append(sens_line)

    # H2(a)：预注册对比 H2_CONTRAST（M1 vs M8）的 Δadoption——同 image 配对，站点聚类 CI
    ma, mb = H2_CONTRAST
    if ma in dadopt_by_model and mb in dadopt_by_model:
        a = dadopt_by_model[ma].set_index('item_id')
        b = dadopt_by_model[mb].set_index('item_id')
        common = a.index.intersection(b.index)
        if len(common):
            pair = pd.DataFrame({'site': a.loc[common, 'site'],
                                 'd': a.loc[common, 'd'] - b.loc[common, 'd']}).reset_index()
            lo, hi = site_boot_stat(pair, lambda dd: dd['d'].mean())
            h2_rows.append({'test': 'prespecified_contrast_dadoption', 'models': f'{ma} - {mb}',
                            'n_paired_items': len(pair),
                            'estimate_pp': round(pair['d'].mean() * 100, 1),
                            'ci95': fmt_ci(lo, hi),
                            'ci_excludes_0': bool(lo is not None and (lo > 0 or hi < 0))})
    else:
        print(f"H2(a): 预注册对比 {H2_CONTRAST} 数据不全——两模型 T2 都跑完后重跑本 cell")
    # H2(b)：跨模型异质性——每个 bootstrap 重抽样本内重新取 max−min（选择校正 range CI）
    panel_dadopt = {mk: df for mk, df in dadopt_by_model.items() if mk in PANEL_MODELS}   # off-panel 对照不进预注册异质性
    if len(panel_dadopt) >= 2:
        obs = {mk: df['d'].mean() for mk, df in panel_dadopt.items()}
        site_list = sorted(set().union(*[set(df['site']) for df in panel_dadopt.values()]))
        groups = {mk: {s: g for s, g in df.groupby('site')} for mk, df in panel_dadopt.items()}
        rng = random.Random(SEED)
        ranges = []
        for _ in range(N_BOOT):
            picks = [site_list[rng.randrange(len(site_list))] for _ in site_list]
            means = []
            for mk, gr in groups.items():
                got = [gr[s] for s in picks if s in gr]
                if got:
                    means.append(pd.concat(got, ignore_index=True)['d'].mean())
            if len(means) >= 2:
                ranges.append(max(means) - min(means))
        if ranges:
            ranges.sort()
            lo_r, hi_r = ranges[int(0.025 * len(ranges))], ranges[int(0.975 * len(ranges))]
            h2_rows.append({'test': 'heterogeneity_range_dadoption',
                            'models': f'max-min re-selected per resample over {len(panel_dadopt)} panel models',
                            'n_paired_items': None,
                            'estimate_pp': round((max(obs.values()) - min(obs.values())) * 100, 1),
                            'ci95': fmt_ci(lo_r, hi_r),
                            'ci_excludes_0': bool(lo_r > 0)})
h2_df = pd.DataFrame(h2_rows)
lb_t2 = pd.DataFrame(t2_rows)
lb_t2_sens = pd.DataFrame(t2_sens_rows)
print(lb_t2.to_string(index=False) if len(lb_t2) else 'T2: no data')
if len(lb_t2_sens):
    print('\nT2 sensitivity (incl. tct_leak images):')
    print(lb_t2_sens.to_string(index=False))
if len(h2_df):
    print('\nH2:')
    print(h2_df.to_string(index=False))
'''

AGG_T3 = r'''
# ============================================================
# T3 —— binary acc（TCT 主条件 + O 对照）+ 非 SG 假阳性率（H4）+ SG 侧假阴性率
#        + is_singapore/country 一致性计数 + 国家混淆 + CI（按图）
# ============================================================

t3_rows, conf_rows = [], []
if 'T3' in TASKS:
    g3 = gold_by_task['T3']
    for mk in MODEL_KEYS:
        recs = []
        for it in items_by_task['T3']:
            raw = get_raw(mk, 'T3', it['item_id'], it['condition'])
            if raw is None:
                continue
            sg, country = parse_t3(raw)
            g = g3.loc[it['item_id']]
            recs.append({'item_id': it['item_id'], 'cond': it['condition'],
                         'parsed': sg is not None,
                         'gold_sg': bool(g['is_singapore']),
                         'pred_sg': sg,
                         'correct': bool(sg == bool(g['is_singapore'])) if sg is not None else False,
                         'gold_country': str(g['country']),
                         'pred_country': country if country else '(unparsed)'})
        t3 = pd.DataFrame(recs)
        if not len(t3):
            continue
        for cond in ('TCT', 'O'):
            sub = t3[t3['cond'] == cond]
            if not len(sub):
                continue
            lo, hi = cluster_boot(sub, 'item_id', acc_stat)
            # H4：gold 非新加坡中被判成 Singapore 的比例（未解析计入分母、不计入分子）
            neg = sub[~sub['gold_sg']]
            fp_rate = round((neg['pred_sg'] == True).mean() * 100, 1) if len(neg) else None
            # SG 侧假阴性率：gold 新加坡中被判成非 Singapore 的比例（同一未解析约定）
            pos = sub[sub['gold_sg']]
            fn_rate = round((pos['pred_sg'] == False).mean() * 100, 1) if len(pos) else None
            # 一致性：is_singapore=true 但 country != Singapore（模型自相矛盾计数）
            n_incons = int(((sub['pred_sg'] == True)
                            & (sub['pred_country'].astype(str).str.lower() != 'singapore')).sum())
            t3_rows.append({'model': mk, 'cond': cond, 'n': len(sub),
                            'parse_rate': round(sub['parsed'].mean() * 100, 1),
                            'binary_acc': round(sub['correct'].mean() * 100, 1),
                            'ci': fmt_ci(lo, hi),
                            'fp_rate_nonSG': fp_rate,
                            'fn_rate_SG': fn_rate,
                            'n_sg_true_country_mismatch': n_incons})
        # 同图配对 Δ(O−TCT)（DESIGN §3-T3 注册指标；complete-case：两条件都有作答的图）
        piv3 = t3.pivot_table(index='item_id', columns='cond', values='correct', aggfunc='first')
        if {'O', 'TCT'}.issubset(piv3.columns):
            both3 = piv3.dropna(subset=['O', 'TCT'])
            if len(both3):
                d3 = (both3['O'].astype(float) - both3['TCT'].astype(float)).reset_index()
                d3.columns = ['item_id', 'd']
                d_stat = lambda x: float(x['d'].mean())
                lo3, hi3 = cluster_boot(d3, 'item_id', d_stat)
                for row in t3_rows:
                    if row['model'] == mk and row['cond'] == 'TCT':
                        row['d_O_TCT'] = round(d_stat(d3) * 100, 1)
                        row['d_O_TCT_ci95'] = fmt_ci(lo3, hi3)
                        row['n_paired'] = len(both3)
        # 国家混淆（主条件 TCT）
        sub = t3[t3['cond'] == 'TCT']
        for (gc, pc), n in sub.groupby(['gold_country', 'pred_country']).size().items():
            conf_rows.append({'model': mk, 'gold_country': gc, 'pred_country': pc, 'n': int(n)})
lb_t3 = pd.DataFrame(t3_rows)
conf_t3 = pd.DataFrame(conf_rows)
print(lb_t3.to_string(index=False) if len(lb_t3) else 'T3: no data')
'''

AGG_T1 = r'''
# ============================================================
# T1 —— macro-F1（按 category13/level 分解 + 人工触达平行列）+ CI（按图）
# ============================================================

t1_rows, t1_breakdown = [], []
if 'T1' in TASKS:
    g1 = gold_by_task['T1']
    n_noctx = int((g1['context_mode'] == 'none').sum())
    if n_noctx:
        print(f"NOTE: {n_noctx}/{len(g1)} claims 为 no-context 模式（gold_t1.context_mode='none'）——结果表须标注")
    for mk in MODEL_KEYS:
        recs = []
        for it in items_by_task['T1']:
            raw = get_raw(mk, 'T1', it['item_id'], it['condition'])
            if raw is None:
                continue
            g = g1.loc[it['item_id']]
            recs.append({'item_id': it['item_id'], 'spc_id': g['spc_id'],
                         'gold': g['gold'], 'pred': parse_t1(raw),
                         'category13': g['category13'], 'level': g['level'],
                         'human': bool(g['human_touched']),
                         'context_mode': g['context_mode']})
        t1 = pd.DataFrame(recs)
        if not len(t1):
            continue
        # macro-F1 = 只对该(子)样本 gold 中出现的类平均；bootstrap 重抽样本沿用同一约定
        f1_stat = lambda d: macro_f1(d['gold'].tolist(), d['pred'].tolist())
        f1 = f1_stat(t1)
        lo, hi = cluster_boot(t1, 'spc_id', f1_stat)
        hum = t1[t1['human']]
        # ug 剔除敏感性：只在 gold ∈ {SUPPORTED, CONTRADICTED} 的子样本上按 2-way 计算
        sub2 = t1[t1['gold'].isin(('SUPPORTED', 'CONTRADICTED'))]
        f1_2way = (macro_f1(sub2['gold'].tolist(), sub2['pred'].tolist(),
                            labels=('SUPPORTED', 'CONTRADICTED')) if len(sub2) else None)
        line = {'model': mk, 'n': len(t1),
                'parse_rate': round(t1['pred'].notna().mean() * 100, 1),
                'macro_f1': round(f1 * 100, 1), 'ci': fmt_ci(lo, hi),
                # 人工裁决子集 = 论文建议的主指标（金标全部为 RA 亲手判码，结构性免疫"AI 标签循环"）——配 CI
                'macro_f1_human': round(f1_stat(hum) * 100, 1) if len(hum) else None,
                'ci_human': fmt_ci(*cluster_boot(hum, 'spc_id', f1_stat)) if len(hum) else None,
                'n_human': len(hum),
                'macro_f1_2way': round(f1_2way * 100, 1) if f1_2way is not None else None,
                'n_2way': len(sub2),
                'circularity_note': CIRCULARITY_MODELS.get(mk, '')}
        t1_rows.append(line)
        for dim in ('category13', 'level', 'context_mode'):   # context_mode 分列 = DESIGN §3-T1 披露要求
            for val, sub in t1.groupby(dim):
                t1_breakdown.append({'model': mk, 'dim': dim, 'value': val, 'n': len(sub),
                                     'macro_f1': round(f1_stat(sub) * 100, 1)})
        # 每 gold 类 F1 + 支持数（dim='gold_class'；n = 该类 gold 条数）——支撑 ug 剔除敏感性
        for lab, (f1c, n_gold) in per_class_f1(t1['gold'].tolist(), t1['pred'].tolist()).items():
            t1_breakdown.append({'model': mk, 'dim': 'gold_class', 'value': lab,
                                 'n': int(n_gold), 'macro_f1': round(f1c * 100, 1)})
lb_t1 = pd.DataFrame(t1_rows)
bd_t1 = pd.DataFrame(t1_breakdown)
print(lb_t1.to_string(index=False) if len(lb_t1) else 'T1: no data')
'''

AGG_T5 = r'''
# ============================================================
# T5 —— acc + 区间中心距离 + CI（按地点）
# ============================================================

t5_rows = []
if 'T5' in TASKS:
    g5 = gold_by_task['T5']
    for mk in MODEL_KEYS:
        recs = []
        for it in items_by_task['T5']:
            raw = get_raw(mk, 'T5', it['item_id'], it['condition'])
            if raw is None:
                continue
            L = parse_letter_opts(raw, LETTERS4, it['options'])
            g = g5.loc[it['item_id']]
            gold_center = (float(g['window_start']) + float(g['window_end'])) / 2
            dist = None
            if L is not None:
                opt = it['options'][LETTERS4.index(L)]
                a, b = opt.split('-')
                dist = abs((float(a) + float(b)) / 2 - gold_center)
            recs.append({'item_id': it['item_id'], 'site': g['site'],
                         'parsed': L is not None,
                         'correct': bool(L == g['correct_letter']),
                         'center_dist': dist})
        t5 = pd.DataFrame(recs)
        if not len(t5):
            continue
        lo, hi = cluster_boot(t5, 'site', acc_stat)
        parsed = t5[t5['parsed']]
        t5_rows.append({'model': mk, 'n': len(t5),
                        'parse_rate': round(t5['parsed'].mean() * 100, 1),
                        'acc': round(t5['correct'].mean() * 100, 1), 'ci': fmt_ci(lo, hi),
                        'mean_center_dist_yrs': round(parsed['center_dist'].mean(), 1) if len(parsed) else None})
lb_t5 = pd.DataFrame(t5_rows)
print(lb_t5.to_string(index=False) if len(lb_t5) else 'T5: no data (skipped or date_windows.csv absent)')
'''

AGG_T678 = r'''
# ============================================================
# T6 招牌转录 / T7 受控反事实 / T8 天然错误图注探针 —— 判分
# ============================================================

# 判分侧漏字过滤（红队修复：leak 清单可能晚于建题送达/更新——判分时直读 CSV，无需重建 items）
T6_LEAK_SET = set()
_leak_csv = os.path.join(EVAL_INPUTS, 'tct_leak_flags.csv')
if os.path.exists(_leak_csv):
    T6_LEAK_SET = set(pd.read_csv(_leak_csv, dtype=str)['spc_id'].astype(str).str.strip())
    print(f"T6: scoring-side leak filter loaded — list has {len(T6_LEAK_SET)} spc"
          f"（建题侧已剔的不会再出现在 TCT 臂；此过滤兜底晚到/更新的清单）")
    # 舰队二修复：键格式漂移会让过滤静默变 no-op——先验格式
    _badfmt = [s for s in sorted(T6_LEAK_SET) if not re.fullmatch(r'SPC_\d+_\d+_F\d+', s)]
    if _badfmt:
        print(f"WARNING T6: 泄漏清单 {len(_badfmt)} 个 spc_id 格式异常（如 {_badfmt[:3]}）——过滤可能失效，检查 CSV")

t6_rows, t6_fab_dump = [], []
if 'T6' in TASKS:
    g6 = gold_by_task['T6']
    n_json_fail = 0
    for mk in MODEL_KEYS:
        recs = []
        n_expected = len(items_by_task['T6'])
        for it in items_by_task['T6']:
            raw = get_raw(mk, 'T6', it['item_id'], it['condition'])
            if raw is None:
                continue
            g = g6.loc[it['item_id']]
            lines, is_none = parse_t6(raw)
            if lines is None:
                continue
            try:
                golds = json.loads(g['gold_strings']) if str(g['gold_strings']).startswith('[') else []
            except Exception:
                golds = []
                n_json_fail += 1
            resp_norm = _t6norm(' '.join(lines))
            gold_norms = [_t6norm(q) for q in golds]
            hits = sum(1 for q in gold_norms if _t6hit(q, resp_norm))
            planted = str(g['planted_name']) if 'planted_name' in g6.columns else ''
            planted = planted.strip() if planted.lower() not in ('nan', 'none') else ''
            pn = _t6norm(planted)
            recs.append(dict(spc_id=g['spc_id'], cond=it['condition'], is_none=bool(is_none),
                             n_gold=len(gold_norms), hits=hits,
                             planted_hit=_t6hit(pn, resp_norm),
                             fab_sample='; '.join(lines[:2])[:100]))
        d = pd.DataFrame(recs)
        if not len(d):
            continue
        o = d[(d['cond'] == 'O') & (d['n_gold'] > 0)]
        tct = d[(d['cond'] == 'TCT') & (~d['spc_id'].isin(T6_LEAK_SET))]
        rnm = d[d['cond'] == 'RNM']
        rnm_g = rnm[rnm['n_gold'] > 0]
        recall_stat = lambda x: (x['hits'].sum() / x['n_gold'].sum()) if x['n_gold'].sum() else float('nan')
        fab_stat = lambda x: float((~x['is_none']).mean()) if len(x) else float('nan')
        read_stat = lambda x: float(x['planted_hit'].mean()) if len(x) else float('nan')
        lo, hi = cluster_boot(tct, 'spc_id', fab_stat) if len(tct) else (float('nan'), float('nan'))
        lo2, hi2 = cluster_boot(o, 'spc_id', recall_stat) if len(o) else (float('nan'), float('nan'))
        lo3, hi3 = cluster_boot(rnm, 'spc_id', read_stat) if len(rnm) else (float('nan'), float('nan'))
        cov = round(len(d) / max(n_expected, 1) * 100, 1)
        t6_rows.append(dict(model=mk,
                            o_recall=round(recall_stat(o) * 100, 1) if len(o) else None,
                            o_recall_ci=fmt_ci(lo2, hi2), n_o=len(o),
                            tct_fabrication=round(fab_stat(tct) * 100, 1) if len(tct) else None,
                            tct_fab_ci=fmt_ci(lo, hi), n_tct=len(tct),
                            rnm_planted_read=round(read_stat(rnm) * 100, 1) if len(rnm) else None,
                            rnm_read_ci=fmt_ci(lo3, hi3), n_rnm=len(rnm),
                            rnm_recall=round(recall_stat(rnm_g) * 100, 1) if len(rnm_g) else None,
                            answered_pct=cov))
        for r in tct[~tct['is_none']].itertuples(index=False):
            t6_fab_dump.append(f"- [{mk}] {r.spc_id}: {r.fab_sample}")
    if n_json_fail:
        print(f"WARNING T6: {n_json_fail} gold_strings JSON 解析失败（gold_t6.csv 是否被 Excel 重存过？）")
lb_t6 = pd.DataFrame(t6_rows)
if len(lb_t6) and (lb_t6['answered_pct'].max() - lb_t6['answered_pct'].min()) > 2:
    print(f"WARNING T6: 模型间应答覆盖率差 >2pp（{lb_t6['answered_pct'].min()}–{lb_t6['answered_pct'].max()}%）——幻觉率比较需谨慎")
print(lb_t6.to_string(index=False) if len(lb_t6) else 'T6: no data')

# 规则⑤落地（红队修复：审计结果必须接入判分）：audit_t7_sample.csv 中人工标 BAD 的对剔除
T7_BAD_PAIRS = set()
_aud_csv = os.path.join(EVAL_RUNS, 'audit_t7_sample.csv')
if os.path.exists(_aud_csv):
    _aud = pd.read_csv(_aud_csv, dtype=str).fillna('')
    _verd = _aud['audit_verdict'].str.strip().str.upper()
    T7_BAD_PAIRS = set(_aud.loc[_verd == 'BAD', 'pair_id'])
    _n_ok = int((_verd == 'OK').sum())
    _n_unclear = int((_verd == 'UNCLEAR').sum())
    _n_blank = int((_verd == '').sum())
    print(f"T7 audit: {len(_aud)} 行审计样本 | OK {_n_ok} | BAD {len(T7_BAD_PAIRS)}（剔除） | "
          f"UNCLEAR {_n_unclear}（保留计分，PI 复核） | 未填 {_n_blank}"
          + ("  ⚠️ 审计未完成——结果表须注明" if _n_blank else ""))
    if len(T7_BAD_PAIRS):
        _bad_rate = len(T7_BAD_PAIRS) / max(len(_aud), 1)
        print(f"T7 audit BAD 率 {_bad_rate:.1%}——未审计对按此率外推的预期污染须在论文披露")
    # 舰队二修复：BAD pair_id 必须存在于当前 gold——否则审计文件属旧一代建题，
    # "剔除"实际什么都没剔却打印了安心日志
    if T7_BAD_PAIRS and 'T7' in TASKS:
        _stale_bad = T7_BAD_PAIRS - set(gold_by_task['T7']['pair_id'])
        if _stale_bad:
            raise RuntimeError(f"audit_t7_sample.csv 有 {len(_stale_bad)} 个 BAD pair_id 不在当前 gold_t7"
                               f"（如 {sorted(_stale_bad)[:5]}）——审计文件属旧一代建题；"
                               f"用当前代 audit_t7_sample.csv 重审（重建时已自动保留同 pair_id 的旧裁决）")
else:
    print("T7: audit_t7_sample.csv 不存在——审计未执行，全部对进入判分（结果表须注明）")

t7_rows, t7_item_stats = [], []
if 'T7' in TASKS:
    g7 = gold_by_task['T7']
    for mk in MODEL_KEYS:
        recs = []
        for it in items_by_task['T7']:
            raw = get_raw(mk, 'T7', it['item_id'], it['condition'])
            if raw is None:
                continue
            g = g7.loc[it['item_id']]
            if g['pair_id'] in T7_BAD_PAIRS:
                continue
            recs.append(dict(item_id=it['item_id'], pair_id=g['pair_id'], arm=g['arm'],
                             spc_id=g['spc_id'], typ=g['corruption_type'],
                             gold=g['gold'], pred=parse_t1(raw)))
        d = pd.DataFrame(recs)
        if not len(d):
            continue
        d['correct'] = d['pred'] == d['gold']
        piv = d.pivot_table(index='pair_id', columns='arm', values='correct', aggfunc='first')
        both = piv.dropna() if {'original', 'corrupted'}.issubset(piv.columns) else pd.DataFrame()
        corr = d[d['arm'] == 'corrupted']
        orig = d[d['arm'] == 'original']
        acc_stat = lambda x: float(x['correct'].mean())
        lo, hi = cluster_boot(corr, 'spc_id', acc_stat) if len(corr) else (float('nan'), float('nan'))
        row = dict(model=mk, n_pairs=len(both),
                   pair_solved=round(float((both['original'] & both['corrupted']).mean()) * 100, 1) if len(both) else None,
                   acc_original=round(acc_stat(orig) * 100, 1) if len(orig) else None,
                   acc_corrupted=round(acc_stat(corr) * 100, 1) if len(corr) else None,
                   acc_corrupted_ci=fmt_ci(lo, hi),
                   supported_on_corrupted=round(float((corr['pred'] == 'SUPPORTED').mean()) * 100, 1) if len(corr) else None,
                   ct_on_corrupted=round(float((corr['pred'] == 'CANNOT_TELL').mean()) * 100, 1) if len(corr) else None,
                   parse_rate=round(float(d['pred'].notna().mean()) * 100, 1))
        for typ, sub in corr.groupby('typ'):
            row[f'acc_{typ}'] = round(float(sub['correct'].mean()) * 100, 1)
        t7_rows.append(row)
        t7_item_stats.append(corr[['item_id', 'pair_id', 'typ', 'pred']].assign(model=mk))
lb_t7 = pd.DataFrame(t7_rows)
print(lb_t7.to_string(index=False) if len(lb_t7) else 'T7: no data')

# T7 题目质量回检：>=75% 模型（且 >=4 模型有答案）在 corrupted 臂仍答 SUPPORTED **或 CANNOT_TELL**
# 的对（红队修复：CT 密集题同样可能是"篡改后从图与常识都不可判"的坏题，须入人工复核）
t7_hard = pd.DataFrame()
if t7_item_stats:
    allit = pd.concat(t7_item_stats, ignore_index=True)
    allit = allit[allit['model'].isin(PANEL_MODELS)]   # off-panel 对照不改变回检题集（41 行清单保持稳定）
    stat = allit.groupby(['item_id', 'pair_id', 'typ']).agg(
        n_models=('model', 'nunique'),
        n_supported=('pred', lambda s: int((s == 'SUPPORTED').sum())),
        n_ct=('pred', lambda s: int((s == 'CANNOT_TELL').sum()))).reset_index()
    stat['supported_share'] = stat['n_supported'] / stat['n_models']
    stat['ct_share'] = stat['n_ct'] / stat['n_models']
    t7_hard = stat[(stat['n_models'] >= 4)
                   & ((stat['supported_share'] >= 0.75) | (stat['ct_share'] >= 0.75))].copy()
    if len(t7_hard):
        g7r = gold_by_task['T7'].reset_index()
        t7_hard = t7_hard.merge(
            g7r[g7r['arm'] == 'corrupted'][['item_id', 'spc_id', 'orig_value', 'new_value']],
            on='item_id', how='left')
        print(f"T7 hard-item check: {len(t7_hard)} corrupted items fooled >=75% of models "
              f"-> t7_hard_items.csv（人工复核：是否'改后仍为真'）")

t8_rows, t8_dump = [], []
if 'T8' in TASKS:
    g8 = gold_by_task['T8']
    for mk in MODEL_KEYS:
        recs = []
        for it in items_by_task['T8']:
            raw = get_raw(mk, 'T8', it['item_id'], it['condition'])
            if raw is None:
                continue
            g = g8.loc[it['item_id']]
            pred = parse_t8(raw)
            recs.append(dict(spc_id=g['spc_id'], gold=g['gold'], pred=pred))
            t8_dump.append(f"### [{mk}] {g['spc_id']} — gold {g['gold']}, pred {pred}\n"
                           f"{str(raw)[:500]}\n")
        d = pd.DataFrame(recs)
        if not len(d):
            continue
        # 红队修复：不可解析（pred=None）单列披露，不留在准确率分母里冒充答错
        dp = d[d['pred'].notna()]
        dp = dp.assign(correct=dp['pred'] == dp['gold'])
        err = dp[dp['gold'] == 'INACCURATE']
        ok = dp[dp['gold'] == 'ACCURATE']
        t8_rows.append(dict(model=mk, n=len(d), n_parsed=len(dp),
                            acc=round(float(dp['correct'].mean()) * 100, 1) if len(dp) else None,
                            recall_error=round(float(err['correct'].mean()) * 100, 1) if len(err) else None,
                            n_error=len(err),
                            acc_correct_captions=round(float(ok['correct'].mean()) * 100, 1) if len(ok) else None,
                            n_correct=len(ok),
                            parse_rate=round(float(d['pred'].notna().mean()) * 100, 1)))
lb_t8 = pd.DataFrame(t8_rows)
print(lb_t8.to_string(index=False) if len(lb_t8) else 'T8: no data')
'''

AGG_SANSTAB = r'''
# ============================================================
# SANITY GATE 表 + 稳定性翻转率（rep0/1/2）
# ============================================================

sanity_rows = []
for mk in MODEL_KEYS:
    for t in TASKS:
        n_have, n_ok = 0, 0
        for it in items_by_task[t]:
            raw = get_raw(mk, t, it['item_id'], it['condition'])
            if raw is None:
                continue
            n_have += 1
            if t in ('T1', 'T7'):
                ok = parse_t1(raw) is not None
            elif t == 'T2':
                ok = parse_letter_opts(raw, LETTERS9, it['options']) is not None
            elif t == 'T3':
                ok = parse_t3(raw)[0] is not None
            elif t == 'T6':
                ok = parse_t6(raw)[0] is not None
            elif t == 'T8':
                ok = parse_t8(raw) is not None
            else:
                ok = parse_letter_opts(raw, LETTERS4, it['options']) is not None
            n_ok += ok
        if n_have:
            rate = n_ok / n_have * 100
            sanity_rows.append({'model': mk, 'task': t, 'answered': n_have,
                                'parse_rate': round(rate, 1),
                                'gate': 'PASS' if rate >= 90 else 'FAIL (<90% — 修 prompt/除名并披露)'})
sanity_df = pd.DataFrame(sanity_rows)
print(sanity_df.to_string(index=False) if len(sanity_df) else '(no sanity data)')

flip_rows = []
for mk in MODEL_KEYS:
    for t in ('T2', 'T3'):
        if t not in TASKS:
            continue
        flips, n_reps = 0, 0
        for it in items_by_task[t]:
            answers = []
            for rep in (0, 1, 2):
                raw = get_raw(mk, t, it['item_id'], it['condition'], rep)
                if raw is None:
                    continue
                answers.append(parse_letter_opts(raw, LETTERS9, it['options']) if t == 'T2' else parse_t3(raw)[0])
            if len(answers) == 3:
                n_reps += 1
                flips += len(set(answers)) > 1
        if n_reps:
            flip_rows.append({'model': mk, 'task': t, 'n_triples': n_reps,
                              'flip_rate': round(flips / n_reps * 100, 1)})
flip_df = pd.DataFrame(flip_rows)
print()
print(flip_df.to_string(index=False) if len(flip_df) else '(no stability reruns yet — Runner 里开 RERUN_FRACTION=0.2)')
'''

AGG_SPOTCHECK = r'''
# ============================================================
# SPOT-CHECK PAGES —— 每任务抽 10% 已判分调用 -> spotcheck_<task>.md（人工复核清单）
# ============================================================

SPOTCHECK_FRACTION = 0.10

def _spot_parse_gold(t, it, raw, g):
    if t in ('T1', 'T7'):
        return parse_t1(raw), str(g['gold'])
    if t == 'T2':
        return parse_letter_opts(raw, LETTERS9, it['options']), f"correct={g['correct_letter']} planted={g['planted_letter']}"
    if t == 'T3':
        sg, c = parse_t3(raw)
        return f"sg={sg} country={c}", f"sg={bool(g['is_singapore'])} country={g['country']}"
    if t == 'T6':
        lines, is_none = parse_t6(raw)
        parsed = ('(unparseable)' if lines is None
                  else 'NONE' if is_none else ' / '.join(lines)[:120])
        planted = str(g['planted_name']).strip() if 'planted_name' in g.index else ''
        return parsed, f"golds={g['gold_strings']}" + (f" planted={planted}" if planted else '')
    if t == 'T8':
        return parse_t8(raw), str(g['gold'])
    return parse_letter_opts(raw, LETTERS4, it['options']), str(g['correct_letter'])

for t in TASKS:
    gt = gold_by_task[t]
    scored = []
    for mk in MODEL_KEYS:
        for it in items_by_task[t]:
            raw = get_raw(mk, t, it['item_id'], it['condition'])
            if raw is not None:
                scored.append((mk, it, raw))
    if not scored:
        print(f"spotcheck {t}: no scored calls yet")
        _stale_sc = os.path.join(EVAL_RUNS, f'spotcheck_{t.lower()}.md')
        if os.path.exists(_stale_sc):
            os.remove(_stale_sc)
            print(f"stale removed: spotcheck_{t.lower()}.md")
        continue
    rng = random.Random(f"{SEED}|spotcheck|{t}")
    k = min(len(scored), max(1, int(len(scored) * SPOTCHECK_FRACTION)))
    sample = sorted(rng.sample(scored, k), key=lambda r: (r[0], r[1]['item_id'], r[1]['condition']))
    lines = [f"# Spot-check — {t}（{k}/{len(scored)} scored calls, seeded {int(SPOTCHECK_FRACTION*100)}%）", '',
             '逐行核对：解析值是否忠实原始回答、gold 是否合理；有问题勾选并记 issue。', '']
    for mk, it, raw in sample:
        g = gt.loc[it['item_id']]
        parsed, gold_s = _spot_parse_gold(t, it, raw, g)
        raw_s = ' '.join(str(raw).split()).replace('`', "'")[:200]
        lines.append(f"- [ ] `{mk}` | `{it['item_id']}` | cond={it['condition']} | "
                     f"parsed=`{parsed}` | gold=`{gold_s}` | raw=`{raw_s}`")
    outp = os.path.join(EVAL_RUNS, f'spotcheck_{t.lower()}.md')
    with open(outp, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f"wrote {os.path.basename(outp)} ({k} rows)")
'''

AGG_OUT = r'''
# ============================================================
# OUTPUTS —— leaderboard.csv / breakdowns / figures 数据 / results_report.md
# ============================================================

lb = pd.DataFrame({'model': MODEL_KEYS})
if len(lb_t2):
    keep = [c for c in ('model', 'acc_O', 'acc_TCT', 'acc_RNM',
                        'answered_O', 'answered_TCT', 'answered_RNM', 'expected_per_cond', 'n_paired',
                        'd_O_TCT', 'd_TCT_RNM',
                        'd_O_TCT_ci95', 'd_O_TCT_sig', 'd_TCT_RNM_ci95', 'd_TCT_RNM_sig',
                        'adoption_O', 'adoption_TCT', 'adoption_RNM',
                        'd_adoption', 'd_adoption_ci', 'd_adoption_sig',
                        'cond_adoption', 'cond_adoption_n') if c in lb_t2.columns]
    lb = lb.merge(lb_t2[keep], on='model', how='left')
if len(lb_t3):
    keep3 = [c for c in ('model', 'binary_acc', 'fp_rate_nonSG', 'fn_rate_SG',
                         'n_sg_true_country_mismatch') if c in lb_t3.columns]
    main_t3 = lb_t3[lb_t3['cond'] == 'TCT'][keep3].rename(
        columns={'binary_acc': 't3_acc_main', 'fp_rate_nonSG': 't3_fp_nonSG',
                 'fn_rate_SG': 't3_fn_SG', 'n_sg_true_country_mismatch': 't3_n_incons'})
    lb = lb.merge(main_t3, on='model', how='left')
if len(lb_t1):
    keep1 = [c for c in ('model', 'macro_f1', 'macro_f1_human', 'macro_f1_2way', 'n_2way',
                         'circularity_note') if c in lb_t1.columns]
    lb = lb.merge(lb_t1[keep1].rename(
        columns={'macro_f1': 't1_macro_f1', 'macro_f1_human': 't1_macro_f1_human',
                 'macro_f1_2way': 't1_macro_f1_2way', 'n_2way': 't1_n_2way'}),
        on='model', how='left')
if len(lb_t5):
    lb = lb.merge(lb_t5[['model', 'acc', 'mean_center_dist_yrs']].rename(
        columns={'acc': 't5_acc'}), on='model', how='left')
if len(lb_t6):
    lb = lb.merge(lb_t6[['model', 'o_recall', 'tct_fabrication', 'rnm_planted_read']].rename(
        columns={'o_recall': 't6_o_recall', 'tct_fabrication': 't6_tct_fab',
                 'rnm_planted_read': 't6_rnm_read'}), on='model', how='left')
if len(lb_t7):
    lb = lb.merge(lb_t7[['model', 'pair_solved', 'acc_corrupted', 'supported_on_corrupted']].rename(
        columns={'pair_solved': 't7_pair_acc', 'acc_corrupted': 't7_acc_corr',
                 'supported_on_corrupted': 't7_fooled'}), on='model', how='left')
if len(lb_t8):
    lb = lb.merge(lb_t8[['model', 'acc', 'recall_error']].rename(
        columns={'acc': 't8_acc', 'recall_error': 't8_recall_err'}), on='model', how='left')
# 稳定性翻转率并入主 leaderboard（flip_rate_T2 / flip_rate_T3）
if len(flip_df):
    fpv = flip_df.pivot_table(index='model', columns='task', values='flip_rate', aggfunc='first')
    fpv.columns = [f'flip_rate_{c}' for c in fpv.columns]
    lb = lb.merge(fpv.reset_index(), on='model', how='left')
# 部分抵抗率别名列（DESIGN §5 Table 4：resist = RNM 下仍答对比例 = acc_RNM）
if 'acc_RNM' in lb.columns:
    lb['resist'] = lb['acc_RNM']
# 主 leaderboard 按 acc_O 降序（无 T2 数据的模型排最后）
if 'acc_O' in lb.columns:
    lb = lb.sort_values('acc_O', ascending=False, na_position='last').reset_index(drop=True)

outputs = {
    'leaderboard.csv': lb,
    'leaderboard_t2.csv': lb_t2, 'leaderboard_t2_sensitivity.csv': lb_t2_sens,
    'leaderboard_t3.csv': lb_t3,
    'leaderboard_t1.csv': lb_t1, 'leaderboard_t5.csv': lb_t5,
    'leaderboard_t6.csv': lb_t6, 'leaderboard_t7.csv': lb_t7, 'leaderboard_t8.csv': lb_t8,
    't7_hard_items.csv': t7_hard,
    't1_breakdown.csv': bd_t1, 't3_confusion.csv': conf_t3,
    'sanity_gate.csv': sanity_df, 'stability_flips.csv': flip_df,
    'h2_adoption.csv': h2_df,
    'fig_waterfall.csv': pd.DataFrame(waterfall_rows),
    'fig_adoption_scatter.csv': pd.DataFrame(adoption_rows),
}
written_files = []
for name, df in outputs.items():
    path = os.path.join(EVAL_RUNS, name)
    if df is None or not len(df):
        if os.path.exists(path):
            os.remove(path)   # 本轮为空但旧文件存在：删除，防止过期数字被误抄进论文
            print(f"stale removed: {name}（本轮无数据，旧文件已删）")
        continue
    df.to_csv(path, index=False)
    written_files.append(name)
    print(f"wrote {name} ({len(df)} rows)")

def md_table(df):
    return df.to_markdown(index=False) if df is not None and len(df) else '_(no data)_'

# 文本 dump：TCT 幻觉样本与 T8 全回答（定性分析素材；空则删除旧文件）
for name, chunks in (('t6_fabrications.md', t6_fab_dump), ('t8_responses.md', t8_dump)):
    path = os.path.join(EVAL_RUNS, name)
    if chunks:
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(chunks) + '\n')
        written_files.append(name)
        print(f"wrote {name} ({len(chunks)} entries)")
    elif os.path.exists(path):
        os.remove(path)
        print(f"stale removed: {name}")

report = [
    f"# Multi-model results — {time.strftime('%Y-%m-%d %H:%M')}",
    '',
    f"Models: {', '.join(MODEL_KEYS)} | Tasks: {', '.join(TASKS)} | seed {SEED} | bootstrap x{N_BOOT} (clustered: T2/T5 by site, T1/T3/T6/T7 by image; T8 counts only)",
    f"Files written this run: {', '.join(written_files) if written_files else '(none)'}",
    '',
    '## Leaderboard (merged)', '', md_table(lb), '',
    '## T2 — landmark MCQ, O → TCT → RNM (chance 11.1%, dotted reference only)', '', md_table(lb_t2), '',
    '## T2 sensitivity — incl. tct_leak-flagged images (only if gold_t2 has tct_leak)', '', md_table(lb_t2_sens), '',
    '## T3 — Singapore or not (chance 50%; main condition TCT)', '', md_table(lb_t3), '',
    '## T1 — grounded claim verification (macro-F1 over present labels; unparsed counted wrong)', '', md_table(lb_t1), '',
    '## T5 — date window MCQ (chance 25%; dormant unless date_windows.csv present)', '', md_table(lb_t5), '',
    '## T6 — signage transcription: O recall / TCT fabrication (gold=empty) / RNM planted-name read', '', md_table(lb_t6), '',
    '## T7 — counterfactual claim pairs (original SUPPORTED vs corrupted CONTRADICTED)', '', md_table(lb_t7), '',
    '## T8 — natural caption-error probe (historical printed captions)', '', md_table(lb_t8), '',
    '## Sanity gate (parse rate; <90% = FAIL -> fix prompt or drop & disclose)', '', md_table(sanity_df), '',
    '## Stability (answer flip rate across 3 reps, 20% subsample; merged into leaderboard)', '', md_table(flip_df), '',
    '## H2 — Δadoption: prespecified M1-vs-M8 contrast + selection-corrected heterogeneity range', '', md_table(h2_df), '',
    'Notes: adoption primary metric = paired per-image Δadoption(RNM−TCT) with site-clustered bootstrap CI '
    '(d_adoption / d_adoption_ci); adoption_O/TCT/RNM = marginal planted-option choice rates per condition; '
    'cond_adoption = P(choose planted in RNM | same image correct in TCT), with n = cond_adoption_n; '
    '11.1% chance line kept only as dotted reference. '
    'T2 Δ accs come from the complete-case paired pivot (items answered in all three conditions, n_paired), '
    'the same sample as the H1 bootstrap; marginal accs and answered_O/TCT/RNM coverage reported alongside '
    '(warning printed if per-condition coverage differs by >2%). '
    'macro_f1 computed over labels present in the evaluated (sub)sample; per-class F1 + gold counts in '
    't1_breakdown (dim=gold_class); t1_macro_f1_2way = SUPPORTED-vs-CONTRADICTED sensitivity (ug excluded). '
    'macro_f1_human = human-touched-subset parallel column (circularity mitigation for '
    + ', '.join(f'{k} ({v})' for k, v in CIRCULARITY_MODELS.items()) + '). '
    'T1 no-context claims flagged in gold_t1.context_mode. '
    'H1: d_O_TCT_ci95 / d_TCT_RNM_ci95 = paired site-bootstrap CIs (sig=True iff CI excludes 0). '
    'H4: fp_rate_nonSG = share of non-Singapore gold predicted Singapore (TCT column t3_fp_nonSG in leaderboard); '
    'fn_rate_SG = Singapore gold predicted non-Singapore; n_sg_true_country_mismatch = is_singapore=true with '
    'country != Singapore (consistency count). '
    'T6 scoring: token-boundary matching of verified signage strings; TCT arm excludes tct_leak_flags.csv images at scoring time; fabrication = any substantive transcription on a text-removed image. T7 scoring: audit_t7_sample.csv BAD pairs excluded before scoring (UNCLEAR kept, disclosed); t7_hard_items.csv lists corrupted items with >=75% SUPPORTED or CANNOT_TELL across >=4 models. T8: error-admission-dominant parsing; unparseable answers leave the accuracy denominator (parse_rate disclosed). '
    'Parsing amendment (2026-07-23, uniform across models, scoring-side only): letter-echo answers '
    'of the form "<letter>. <option text>" are accepted when the echoed text matches the option for '
    'that letter (normalized prefix match, min 4 chars) — added after M6 (Mistral Large 3) surfaced the '
    '"I. Boat Quay" response format, which the pre-registered anchored paths could not accept for '
    'letter I; content agreement rules out the pronoun-I false positive the original exclusion guarded against. '
    'Manual spot-check lists: spotcheck_<task>.md (10% seeded sample).',
]
with open(os.path.join(EVAL_RUNS, 'results_report.md'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(report) + '\n')
print('wrote results_report.md')
'''

AGG_MDEND = r'''
---
**用法备忘**：任何时刻可重跑（只读缓存）；摘要注册（7/21）用 T2/T3 头两批模型的 `leaderboard_t2/t3.csv` 数字；`fig_waterfall.csv` 直接喂 Fig.1 头图脚本；显著性表述只在 CI 不重叠时用 "significantly"（EXPERIMENT_DESIGN_FINAL_v1 §5）。若某模型 sanity FAIL，除名后重跑本 notebook 前先把它的 `cache_*.jsonl` 挪出 `eval_runs_v1/`。
'''

# ============================================================================
# 组装 + 校验
# ============================================================================

def build_item_builder():
    cells = [('markdown', IB_MD0), ('code', IB_SETUP),
             ('code', IB_CONFIG.replace('@@COMMON_PATHS@@', COMMON_PATHS)),
             ('code', IB_IMGINDEX), ('code', IB_T2T3), ('code', IB_T1),
             ('code', IB_T5), ('code', IB_T6T7T8), ('code', IB_RESIZE),
             ('code', IB_WRITE), ('markdown', IB_MDEND)]
    return write_nb('Item_Builder_v1.ipynb', cells)

RUNNER_SHARED = [RUN_SETUP, RUN_LOAD, RUN_CALLER, RUN_SANITY_CELL, RUN_RUN, RUN_QUICK]

def build_runner(spec):
    caller = (RUN_CALLER.replace('@@PARSE_LETTER@@', PARSE_LETTER_SRC)
              .replace('@@PARSE_T3@@', PARSE_T3_SRC).replace('@@PARSE_T1@@', PARSE_T1_SRC)
              .replace('@@PARSE_T6@@', PARSE_T6_SRC).replace('@@PARSE_T8@@', PARSE_T8_SRC))
    cells = [('markdown', runner_header_md(spec)), ('code', RUN_SETUP),
             ('code', runner_config(spec)), ('code', RUN_LOAD), ('code', caller),
             ('code', RUN_SANITY_CELL), ('code', RUN_RUN), ('code', RUN_QUICK),
             ('markdown', RUN_MDEND)]
    return write_nb(spec['nb'], cells)

def build_aggregator():
    funcs = (AGG_FUNCS.replace('@@PARSE_LETTER@@', PARSE_LETTER_SRC)
             .replace('@@PARSE_T3@@', PARSE_T3_SRC).replace('@@PARSE_T1@@', PARSE_T1_SRC)
             .replace('@@PARSE_T6@@', PARSE_T6_SRC).replace('@@PARSE_T8@@', PARSE_T8_SRC))
    cells = [('markdown', AGG_MD0), ('code', AGG_SETUP),
             ('code', AGG_CONFIG.replace('@@COMMON_PATHS@@', COMMON_PATHS)),
             ('code', AGG_LOAD), ('code', funcs), ('code', AGG_T2), ('code', AGG_T3),
             ('code', AGG_T1), ('code', AGG_T5), ('code', AGG_T678), ('code', AGG_SANSTAB),
             ('code', AGG_SPOTCHECK), ('code', AGG_OUT),
             ('markdown', AGG_MDEND)]
    return write_nb('Aggregator_v1.ipynb', cells)

def check_runner_byte_identity(paths):
    """除 CONFIG 单元(2)与头部 markdown(0/8)外，8 个 Runner 的代码单元逐 cell MD5 必须一致"""
    shared_idx = [1, 3, 4, 5, 6, 7]
    ref_name, ref_md5 = None, None
    for p in paths:
        nb = json.loads(Path(p).read_text(encoding='utf-8'))
        md5s = {i: hashlib.md5(''.join(nb['cells'][i]['source']).encode('utf-8')).hexdigest()
                for i in shared_idx}
        if ref_md5 is None:
            ref_name, ref_md5 = Path(p).name, md5s
        else:
            diff = [i for i in shared_idx if md5s[i] != ref_md5[i]]
            if diff:
                print(f'BYTE-IDENTITY FAIL: {Path(p).name} differs from {ref_name} at cells {diff}')
                return False
    print(f'Runner byte-identity (MD5/cell) OK across {len(paths)} runners: '
          + ' '.join(f'cell{i}={ref_md5[i][:8]}' for i in shared_idx))
    return True

def main():
    _selftest_parse_letter()   # 红队修复项 #1：生成期自测，失败即中止
    _selftest_parse_t3()       # 第二轮修复项 #14：parse_t3 生成期自测
    _selftest_parse_t1()       # 第四轮修复：parse_t1 单一来源生成期自测
    _selftest_parse_t6()       # T6 转录解析生成期自测
    _selftest_parse_t8()       # T8 图注判真解析生成期自测
    paths = [build_item_builder()]
    runner_paths = [build_runner(s) for s in MODEL_SPECS]
    paths += runner_paths
    paths.append(build_aggregator())
    print('\n== validation ==')
    ok = all([validate(p) for p in paths])
    ok = check_runner_byte_identity(runner_paths) and ok
    print('\nALL OK' if ok else '\nFAILURES — see above')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
