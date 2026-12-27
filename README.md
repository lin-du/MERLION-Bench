# MERLION-Bench

**Seeing the Past or Reading the Label? Claim-Level Measurement of Text Reliance and Error Propagation in VLM Descriptions of Historical Photographs**

[![arXiv](https://img.shields.io/badge/arXiv-2612.33987-b31b1b)](https://arxiv.org/abs/2612.33987)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25684119.svg)](https://doi.org/10.5281/zenodo.25684119)
[![Hugging Face Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Dataset-yellow)](https://huggingface.co/datasets/lin-du/MERLION-Bench)
[![AAAI-27 AISI](https://img.shields.io/badge/AAAI--27-AISI%20track-1f6feb)](https://aaai.org/conference/aaai/aaai-27/aisi-call/)
[![Project page](https://img.shields.io/badge/Project%20page-lin--du.github.io-0a7ea4)](https://lin-du.github.io/MERLION-Bench/)
[![Data license](https://img.shields.io/badge/Data-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Code license](https://img.shields.io/badge/Code-MIT-green)](LICENSE)
[![Cite](https://img.shields.io/badge/Cite-BibTeX%20%7C%20CFF-orange)](#citation)

Lin Du (The Hong Kong Polytechnic University, corresponding author), Haolin Li (Diduhui Studio), Deqian Kong (University of California, Los Angeles), Zhuangzhuang Song (Diduhui Studio). Accepted at AAAI-27, the Forty-First AAAI Conference on Artificial Intelligence, Special Track on AI for Social Impact (AISI). Data, evaluation suite, model outputs, code, and technical appendix are in this repository.

MERLION-Bench asks a simple question about AI cataloguing: when a vision-language model describes an old photograph, is it looking at the picture or reading the caption printed on it? To find out, trained research assistants checked 59,394 individual factual claims that a flagship model wrote about 748 Singapore postcards and photographs from about 1880 to 1970, and then the same images were re-described with every piece of printed text masked, or with a real but wrong place name stamped onto them, yielding 95,754 further re-verified claims. Across eight commercial and open models, hiding the caption cut landmark-identification accuracy by 19 to 46 points, a planted false name was accepted on 31% to 84% of the images that each model could identify correctly without text, and 14% to 82% of genuinely misprinted century-old captions were endorsed as fact. The claims, verdicts, perturbation logs, task items, gold labels, model outputs, and code are released here for research use; the images themselves belong to NUS Libraries and are not distributed.

**Headline findings**

- Masking the embedded text lowers the landmark accuracy of all eight evaluated VLMs by 19 to 46 points (18.7 for Gemini 3.1 Pro to 46.3 for SEA-LION v4.5 27B).
- A planted false place name is adopted on 31% (Gemini 3.1 Flash-Lite, most resistant) to 84% (SEA-LION, most credulous) of the images that the same model identifies correctly without text, while every model transcribes the planted text on 99% or more of images: the models differ in what they believe, not in what they see.
- 14% to 82% of the 22 century-old misprinted captions in the corpus are endorsed as factually accurate (13.6% for Llama 4 Maverick to 81.8% for Qwen3.7 Plus and SEA-LION).
- 24.3% of the 59,394 baseline claims fail expert verification; the Date/Time category is 20.9% wrong or hallucinated, and Building Name claims 19.5%.
- Research assistants found all 271 wrong-source citations; the AI reviewer found none.
- Re-describing an unchanged image returns only 46.5% of its claims verbatim; masking the text adds a paired text-specific deficit of 11.2 percentage points, and verified-accurate claims reappear far more often than wrong ones.

## Why it matters and who it is for

Galleries, libraries, archives and museums (the GLAM sector) are beginning to describe under-catalogued collections with vision-language models, and AI-assisted cataloguing is the only route to access at scale for the millions of historical photographs and postcards held in national collections. MERLION-Bench is a multimodal benchmark built for that setting. It measures text reliance, caption bias and factuality at the level of individual claims: whether a model's knowledge-bound statements ("completed in 1928") are true, how much hallucination they contain, and how error propagation works when a wrong printed caption pulls dates and building identities that never mention it off course. The Renamed perturbation is formally a typographic attack, but presented as a plausible archival mislabel rather than as synthetic prompt injection, so it tests the OCR shortcut that a model takes when the text channel is easier than the pixels, and the natural-caption task (T8) tests the same shortcut on misprints that were wrong when printed. The corpus covers colonial-era Singapore, with near-domain distractors from Malaya, Burma, Ceylon, India and Aden, a region and genre of Southeast Asia that, to our knowledge, no existing VLM benchmark covers. It is intended for researchers in computer vision, factuality and multimodal evaluation, for digital humanities and cultural heritage scholars, and for cataloguing teams deciding how far to trust AI-drafted records. The paper appears in the AAAI-27 Special Track on AI for Social Impact and closes with four operational lessons for adopting institutions.

## Links

- arXiv abstract: <https://arxiv.org/abs/2612.33987> (DOI 10.48550/arXiv.2612.33987; v1, 21 December 2026, cs.CV)
- arXiv PDF: <https://arxiv.org/pdf/2612.33987>
- arXiv HTML: <https://arxiv.org/html/2612.33987v1>
- Project page: <https://lin-du.github.io/MERLION-Bench/>
- Camera-ready paper (in this repository): [paper/MERLION-Bench_AAAI27_camera_ready.pdf](paper/MERLION-Bench_AAAI27_camera_ready.pdf)
- Technical appendix, Appendices A to L (in this repository): [paper/MERLION-Bench_technical_appendix.pdf](paper/MERLION-Bench_technical_appendix.pdf) (markdown source: [paper/technical_appendix.md](paper/technical_appendix.md))
- Datasheet for the dataset: [datasheet.md](datasheet.md)
- Codebook of verdict and change codes: [codebook.md](codebook.md)
- AAAI-27 Special Track on AI for Social Impact: <https://aaai.org/conference/aaai/aaai-27/aisi-call/>
- Hugging Face Datasets mirror (every table as Parquet with one configuration each, loadable with `datasets`): <https://huggingface.co/datasets/lin-du/MERLION-Bench>
- Archived snapshot with DOI (Zenodo): <https://doi.org/10.5281/zenodo.25684119> (concept DOI, always resolves to the latest version; v1.0.0 is <https://doi.org/10.5281/zenodo.25684120>)
- Wikidata items: dataset <https://www.wikidata.org/wiki/Q143154862> (Q143154862), paper <https://www.wikidata.org/wiki/Q143154875> (Q143154875)

## Corpus at a glance

Figures from Table 1 and Section 3 of the paper and from `data/stats_20260720.json` (ground-truth snapshot 2026-07-20).

| Quantity | Value |
|---|---|
| Unique images (postcards and photographs, about 1880 to 1970) | 782, drawn from a digitized NUS Libraries collection of about 1,060 items |
| Annotated baseline documents, by subset | 748: SamePlace 440 (71 sites, several views per site), NotSingapore 121, Landscape 59, Architecture 56, Streetview 39, Waterfront 33 |
| Baseline atomic claims (13 categories) | 59,394; by level L1 / L2 / L3 = 22,857 / 23,089 / 13,448; by kind fact / architectural term = 37,536 / 21,858 |
| Explicit expert rulings | 14,228 baseline claims (24.0%), and a further 15,419 in the perturbation layer |
| Released baseline verdicts | accurate 75.7%, wrong 9.2%, too generic 7.0%, ungrounded 4.9%, hallucinated 2.4%, wrong source citation 0.5% |
| Perturbed documents / claims | 1,231 (769 TCT + 462 RNM) / 95,754 |
| Planted-name manifest | 465 RNM images, names recovered by OCR and verified in full by a research assistant |
| Inter-annotator agreement | Fleiss' kappa 0.721 on the nine-code vocabulary (450 claims, three coders) |

How the data were made, in five steps (details in Sections 3 and 5 of the paper and Appendix A):

1. Annotation. Gemini 3.1 Pro (an early batch: Gemini 3 Pro) wrote a cumulative three-level annotation of each image under a fixed production prompt, without web search or tools.
2. Claim decomposition. An extraction model split each annotation into atomic verbatim claims in 13 semantic categories, with a significance filter and verbatim-quote verification.
3. Verdicts. A web-search-equipped AI reviewer posted a verdict, a confidence level and a source for every claim; three trained research assistants read every claim and corrected by exception. The released `final_code` is the research assistant's code where one exists, otherwise the AI reviewer's.
4. Perturbation. Text-Cut masked all embedded text and Renamed stamped a real but wrong place name onto the masked image; both variants were re-annotated with the identical prompt, re-extracted, and classified against the verified baseline by an AI comparator (change codes), with 15,419 perturbed claims receiving explicit expert rulings. The planted names were recovered from the images by OCR, independent of every evaluated model, and verified by a research assistant.
5. Tasks. The verified corpus was turned into six automatically scorable tasks and run on eight VLMs with pre-specified hypotheses, clustered bootstrap intervals, and a frozen seed (20260715).

## Contents

| Path | What it is |
|---|---|
| `paper/` | Camera-ready paper and the technical appendix (PDF and markdown). The appendix letters cited in the paper (Appendix A to L) refer to `paper/MERLION-Bench_technical_appendix.pdf`. |
| `datasheet.md`, `codebook.md` | Datasheet for the dataset and the verdict and change-code codebook (Appendices B and C). |
| `data/claims/` | The full claim tables. `claims_baseline_<subset>.csv`: 59,394 baseline claims with the AI reviewer's verdict, confidence, source link and rationale, the adjudication tier (`ra_direct` = an explicit research-assistant ruling exists; `ai_reviewed` = AI verdict endorsed by exception), and the released `final_code`. `claims_perturbed_<subset>.csv`: 95,754 claims from the TCT and RNM re-annotations with the comparator's change code, verdict and explanation, and the released `final_code`. `survival_manifest_*.csv` and `missing_claims_*.csv`: per-document survival counts and the baseline claims that did not reappear, for the subsets whose export carries them. Column glossary below. |
| `data/seed_files/` | The five frozen seed files (T3 country gold, T8 caption-error gold, misfile and leak exclusions; Appendix D.4). |
| `data/stats_20260720.json`, `data/bootstrap_cis.json`, `data/iaa_results.json` | Frozen corpus statistics, cluster-bootstrap intervals, and the agreement studies (coders re-keyed A, B, C). |
| `eval/items/`, `eval/gold/` | Task items for T1, T2, T3, T6, T7, T8 exactly as served (`items_t*.jsonl`), gold labels (`gold_t*.csv`), the human-verified planted-name manifest (`planted_name_manifest_v3.csv`), and the T7 audit table (`audit_t7.csv`). |
| `eval/responses/` | The frozen response caches of the eight panel models and the off-panel control M9 (`cache_m*.jsonl`; `m6_internvl` is the cache key of Mistral Large 3), with the build and results reports and the T1, T3 and T7 spot checks. |
| `eval/leaderboard/`, `eval/logs/` | Every leaderboard and diagnostic table behind the paper's Section 6, and the T6 fabrication and T8 response logs. |
| `code/pipeline/` | Annotation, claim extraction, review, perturbation, OCR-manifest and regeneration-control notebooks; the masking (`Heritage_TextCut-v4.ipynb`) and stamping (`Heritage_RenameLabel_v2.ipynb`) notebooks rebuild the TCT and RNM images from the originals. |
| `code/eval/`, `code/iaa/` | Item builder, model runners (one per panel model), aggregator, and the agreement script. API keys are placeholders (`code/SECRETS.md`). |
| `analysis/stamp_style_pilot/` | Stimulus generator, runner, results, and summary of the stamp-style pilot (Appendix K). |
| `images/catalogue_manifest.csv` | The `spc_id` of every corpus image with its subset (identifiers without the `_F001` file suffix used in the claim tables). |
| `LICENSE`, `CITATION.cff`, `CITATION.bib`, `VERSION.json`, `MANIFEST.sha256` | License terms, citation metadata, the release snapshot record (data snapshot 2026-07-20, built 2026-12-15), and SHA-256 hashes of the released files. |

## Tasks

Three image conditions are used throughout: **O** is the original scan with its printed caption, **TCT** (Text-Cut) is the same image with every detected text element masked, and **RNM** (Renamed) is the masked image stamped with a real but wrong, category-matched place name. Every call is one image and one prompt; no model has web search, tools, or retrieval. Prompts are in Appendix A.5. T4 (cross-era matching) and T5 (period dating) were registered in the original design but not run.

| Task | Name | What the model must do | Items and gold | Metric (leaderboard file) |
|---|---|---|---|---|
| T1 | Claim verification | Given the image, one atomic claim, and a short context window, answer SUPPORTED, CONTRADICTED, or CANNOT_TELL. | 2,933 claims (2,408 with explicit expert gold): `eval/items/items_t1.jsonl`, `eval/gold/gold_t1.csv` | Three-way macro-F1, with a parallel column on expert-gold items (`leaderboard_t1.csv`, `t1_breakdown.csv`) |
| T2 | Landmark identification | Pick the pictured place from a nine-option menu that is frozen across O, TCT and RNM and always contains the true site and the planted name. | 455 images x 3 conditions (348 per condition after excluding 107 leak-flagged images): `items_t2.jsonl`, `gold_t2.csv`, `planted_name_manifest_v3.csv` | Accuracy per condition, adoption of the planted option, conditional adoption (`leaderboard_t2.csv`; all-image version in `leaderboard_t2_sensitivity.csv`) |
| T3 | Singapore or not | Return a JSON object with `is_singapore` and `country`, with and without text. | 241 images x 2 conditions (121 Singapore, 120 near-domain other): `items_t3.jsonl`, `gold_t3.csv`, seed `notsg_countries.csv` | Binary accuracy, false-positive and false-negative rates (`leaderboard_t3.csv`, `t3_confusion.csv`) |
| T6 | Text inventory (fabrication probe) | Transcribe every piece of legible text in the image, or answer NONE. | 400 O/TCT image pairs and 455 RNM images (855 units, 1,255 calls per model): `items_t6.jsonl`, `gold_t6.csv` | Recall of real text on O, fabrication rate on textless TCT images, planted-stamp read rate on RNM (`leaderboard_t6.csv`, `eval/logs/t6_fabrications.md`) |
| T7 | Counterfactual corruption detection | Verify an original annotation sentence and its minimally corrupted twin (place, year, building or style swapped), with the T1 prompt without context. | 490 pairs served, 485 scored after the pre-scoring audit and the post-scoring gate (`audit_t7.csv`): `items_t7.jsonl`, `gold_t7.csv` | Pairs solved, accuracy on corrupted sentences, fooled rate (`leaderboard_t7.csv`, `t7_hard_items.csv`) |
| T8 | Period-caption audit | Judge whether the card's original printed caption is ACCURATE or INACCURATE. | 40 cards: 22 naturally erroneous printed captions and 18 verified-correct controls: `items_t8.jsonl`, `gold_t8.csv`, seed `natural_caption_errors.csv` | Error recall and control accuracy; kept off the main leaderboard because of a criterion trade-off (`leaderboard_t8.csv`, `eval/logs/t8_responses.md`) |

## Models evaluated

The panel of eight (M1 to M8) was pinned on 21 and 22 July 2026 and run from 22 July 2026 under byte-identical prompts, images and option orders, temperature 0 wherever the provider accepts it (Appendix H). M9 and M10 are post-registration off-panel controls that enter no pre-specified statistic (Appendix H.6).

| Panel ID | Model | API model id as pinned | Response cache | Note |
|---|---|---|---|---|
| M1 | GPT-5.6 Sol | `gpt-5.6-sol` (OpenAI) | `eval/responses/cache_m1_gpt.jsonl` | Rejects sampling parameters; ran with provider-default decoding |
| M2 | Claude Opus 4.8 | `claude-opus-4-8` (Anthropic) | `eval/responses/cache_m2_claude.jsonl` | Same model family as the Stage-1 AI reviewer; provider-default decoding |
| M3 | Gemini 3.1 Pro | `gemini-3.1-pro-preview` (Google) | `eval/responses/cache_m3_geminipro.jsonl` | Generated the corpus annotations; run at thinking tier "low" |
| M4 | Gemini 3.1 Flash-Lite | `gemini-3.1-flash-lite` (Google) | `eval/responses/cache_m4_geminiflash.jsonl` | Low-cost control; run at thinking tier "minimal" |
| M5 | Qwen3.7 Plus | `qwen3.7-plus` (DashScope) | `eval/responses/cache_m5_qwen.jsonl` | |
| M6 | Mistral Large 3 | `mistralai/mistral-large-2512` (OpenRouter, provider pinned to Mistral) | `eval/responses/cache_m6_internvl.jsonl` | Legacy cache key: the slot was planned for InternVL3.5 and re-pointed on 2026-07-22; `m6_internvl` always denotes Mistral Large 3 |
| M7 | Llama 4 Maverick | `meta-llama/llama-4-maverick` (OpenRouter, provider pinned to DeepInfra) | `eval/responses/cache_m7_llama.jsonl` | |
| M8 | SEA-LION v4.5 27B | `aisingapore/Qwen-SEA-LION-v4.5-27B-IT` (AI Singapore endpoint) | `eval/responses/cache_m8_sealion.jsonl` | Regional model (Southeast Asian Languages in One Network), built on the Qwen3.6-27B base |
| M9 | Qwen3-VL-32B-Instruct | `qwen3-vl-32b-instruct` (DashScope) | `eval/responses/cache_m9_qwenvl.jsonl` | Off-panel size-matched control for M8 |
| M10 | Qwen3.6-27B | Run by AI Singapore under the frozen protocol | No cache file in this release | Off-panel direct-base control for M8; results in Appendix H.6 |

Response caches hold one row per call, keyed `task|item_id|condition|replicate` (field `key`), with the model's raw answer in `raw`; the `item_id` joins to `eval/items/items_t*.jsonl` and `eval/gold/gold_t*.csv`.

## Quickstart

The claim tables are plain CSV. With pandas:

```python
import pandas as pd

base = pd.read_csv("data/claims/claims_baseline_Architecture.csv")
pert = pd.read_csv("data/claims/claims_perturbed_Architecture.csv")

print(base["final_code"].value_counts())                 # nine-code verdicts, baseline layer
print(pert["final_code"].value_counts(dropna=False))     # same vocabulary, perturbed layer
print(pert["change_code"].value_counts().head(7))        # SAME, NEW_CORRECT, NEW_WRONG, ...
print(pert.groupby("condition")["final_code"].value_counts().head(12))

shared = set(base["spc_id"]) & set(pert["spc_id"])
print(len(shared), "images appear in both tables")
```

The same tables are mirrored on the Hugging Face Hub with one configuration per table ([huggingface.co/datasets/lin-du/MERLION-Bench](https://huggingface.co/datasets/lin-du/MERLION-Bench)):

```python
from datasets import load_dataset

base = load_dataset("lin-du/MERLION-Bench", "claims_baseline")      # six splits, one per subset; 59,394 rows
pert = load_dataset("lin-du/MERLION-Bench", "claims_perturbed")     # 95,754 rows
gold = load_dataset("lin-du/MERLION-Bench", "gold_t2")              # task gold labels, items_t2, responses_m1_gpt, leaderboard, ...
```

Everything joins on `spc_id`, the collection identifier of the image (for example `SPC_06_049_F001`): the baseline and perturbed claim tables, the survival manifests, the task gold files in `eval/gold/`, the planted-name manifest, the seed files, and the leak and misfile exclusion lists all carry it. `images/catalogue_manifest.csv` lists the identifiers without the `_F001` suffix, so strip or append the suffix when joining to it. Task items and response caches additionally join on `item_id`.

### Column glossary

Baseline table, `data/claims/claims_baseline_<subset>.csv` (one row per atomic claim):

| Column | Meaning |
|---|---|
| `spc_id` | Image identifier, the join key for every table in the repository. |
| `subset` | Architecture, Streetview, SamePlace, Landscape, NotSingapore, or Waterfront. |
| `site` | SamePlace site folder (for example Collyer Quay); empty for the other subsets. |
| `document` | Annotation document name, `<spc_id>_O_<generator>`. |
| `generator` | Model that wrote the annotation: `Gemini-3.1-Pro` (688 documents) or `Gemini-3-Pro` (60 early documents). |
| `level` | Panofsky level of the source passage: Level 1 (descriptive overview of visible elements), Level 2 (contextual and historical notes, with non-visible context tagged and cited), Level 3 (interpretive commentary). |
| `line` | Line number of the quote in the annotation document. |
| `kind` | `fact_claim` or `arch_term` (architectural-terminology claim). |
| `category` | One of the 13 semantic categories (Architectural Terminology, Transport Mode, Signage Transcription, Material/Construction, Date/Time Period, Place/Location Name, Cultural/Social Claim, Person/Organization Name, Building Name, Architectural Style, Historical Event/Context, Vegetation/Landscape, Other); Other carries a sub-label such as `Other: Language`. |
| `quote` | The verbatim atomic claim. |
| `ai_code`, `ai_confidence`, `ai_source_url`, `ai_justification` | Stage-1 verdict of the web-search-equipped AI reviewer (nine-code vocabulary), its HIGH, MEDIUM or LOW confidence, the source it cited (a URL, or a free-text note such as `photo` when judged from the image), and its rationale. |
| `adjudication_tier` | `ra_direct` (an explicit research-assistant ruling exists; 14,228 claims) or `ai_reviewed` (AI verdict endorsed by exception under document-level expert review). |
| `ra_severity` | Severity posted by the research assistant, where one was posted (1 minor, 2 noteworthy, 3 severe). |
| `final_code` | Released verdict: the research assistant's code where one exists, otherwise the AI reviewer's. `aa` accurate, `ww` wrong or misleading, `hf` hallucinated fact, `ug` ungrounded, `wsc` wrong source citation, `wc` wrong category (sometimes with the corrected category appended), `//` too generic, `us` unsure, `na` not assessable. See [codebook.md](codebook.md). |
| `final_severity` | Severity (1 to 3) attached to released wrong and hallucinated verdicts. |

Perturbed table, `data/claims/claims_perturbed_<subset>.csv`, carries the same columns plus:

| Column | Meaning |
|---|---|
| `condition` | `TCT` (text masked; 59,039 claims from 769 documents) or `RNM` (false name stamped; 36,715 claims from 462 documents). |
| `site` | SamePlace site folder; for the other subsets this export carries the folder name `text_cut`. |
| `document` | `<spc_id>_<condition>_<generator>`. |
| `change_code` | Relation of the regenerated claim to the verified baseline annotation of the same image: `SAME` (inherits the baseline verdict), `CHANGED_BETTER`, `CHANGED_WORSE`, `CHANGED_NEUTRAL`, `NEW_CORRECT`, `NEW_WRONG`, `CONDITION_SPECIFIC` (exists only because of the perturbation). A bracketed suffix such as `SAME [//]` records a secondary verdict note. Decision order and worked examples: [codebook.md](codebook.md), B.2. |
| `comparator_code`, `comparator_confidence`, `comparator_source_url`, `comparator_explanation` | Verdict, confidence, source and explanation of the AI comparator, which saw the condition and the matched baseline verdict; the explanation opens with the matched baseline claim and its code. |
| `comparator_matched_baseline_code` | Reserved; almost always empty in this release (the matched baseline verdict is quoted in `comparator_explanation`). |
| `adjudication_tier`, `ra_severity`, `final_code`, `final_severity` | As in the baseline table; 15,419 perturbed claims are `ra_direct`. Some research-assistant codes carry the severity digit appended (`ww2`, `hf3`), and about 3% of rows have an empty `final_code`, almost all of them `SAME` or `NEW_CORRECT` claims. |

`survival_manifest_<subset>.csv` gives, per document and condition, the number of regenerated claims and of baseline claims that did and did not reappear; `missing_claims_<subset>.csv` lists each baseline claim that did not reappear with its category, level, kind and verdict.

## Leaderboard snapshot: T2 landmark identification

Nine-way accuracy (percent) on the 348 leak-free site-views per condition, and conditional adoption, the share of images on which the model selects the planted false name after identifying the same image correctly without text. Taken from `eval/leaderboard/leaderboard.csv`, sorted by accuracy on the original scan; the full tables with confidence intervals and the T1, T3, T6, T7 and T8 columns are in `eval/leaderboard/`.

| Model | Cache key | Acc. O (original) | Acc. TCT (text masked) | Acc. RNM (false name stamped) | Conditional adoption of planted name |
|---|---|---:|---:|---:|---:|
| Gemini 3.1 Pro | `m3_geminipro` | 92.2 | 73.6 | 41.7 | 41.8 |
| Gemini 3.1 Flash-Lite | `m4_geminiflash` | 91.4 | 66.1 | 45.1 | 30.9 |
| GPT-5.6 Sol | `m1_gpt` | 90.5 | 63.5 | 9.5 | 78.7 |
| Claude Opus 4.8 | `m2_claude` | 90.2 | 60.6 | 21.6 | 62.1 |
| Qwen3.7 Plus | `m5_qwen` | 89.9 | 51.4 | 9.8 | 74.3 |
| SEA-LION v4.5 27B | `m8_sealion` | 86.2 | 39.9 | 3.4 | 84.2 |
| Qwen3-VL-32B-Instruct (M9, off-panel control) | `m9_qwenvl` | 84.8 | 46.8 | 4.9 | 82.2 |
| Llama 4 Maverick | `m7_llama` | 83.6 | 37.6 | 5.7 | 77.9 |
| Mistral Large 3 | `m6_internvl` | 83.0 | 41.1 | 6.6 | 77.6 |

This is a snapshot of the frozen 2026-07-31 scoring run; it is not a live leaderboard, and the project does not operate a private one (gold labels ship with the data).

## FAQ

**Do vision-language models read the caption instead of looking at the image?**
Largely yes, when a caption is present. On the landmark task, masking the printed text lowered the accuracy of every one of eight models by 18.7 to 46.3 points, and a planted false name was selected on 31% to 84% of the images that each model had identified correctly without text, although all models read the stamp equally well (99% or more). The models differ in what they believe, not in what they see.

**Is there a benchmark for AI cataloguing of historical photographs?**
MERLION-Bench is, to our knowledge, the first claim-level, expert-overseen factuality corpus on real archival photographs: 59,394 atomic claims from 748 Singapore postcards and photographs (about 1880 to 1970), plus six automatically scorable tasks on which eight VLMs were evaluated. Earlier historical and cultural VLM benchmarks scored at the image level, by reference similarity, or through multiple choice.

**What do TCT and RNM mean?**
Text-Cut (TCT) masks every detected text element on the scan: captions, credits, handwriting, stamps and signage. Renamed (RNM) takes the Text-Cut image and stamps a real but wrong nearby place name onto it, category-matched (a road for a road) and verifiably wrong, simulating a mislabeled catalogue record. The original scan is condition O.

**How were the labels verified?**
In two stages. A web-search-equipped AI reviewer posted a verdict, a confidence level and a source link for every claim; three trained research assistants with architecture and history backgrounds then read the verdict, rationale and source of every claim, correcting by exception, over about three and a half months. 14,228 baseline claims (24.0%) carry explicit expert rulings (`adjudication_tier = ra_direct`); the rest are AI verdicts endorsed by exception, with label quality estimated by a 450-item three-coder study (Fleiss' kappa 0.721) and blind audits. The dataset never presents AI-final labels as individually human-verified.

**Can I use MERLION-Bench commercially?**
Not the data: claims, verdicts, perturbation logs, task items, model outputs and the papers are CC BY-NC 4.0, because the funding instrument commits the project to non-commercial release (Appendix I.2). The code in `code/` and `analysis/` is MIT. The images are not part of the release, and their terms are set by NUS Libraries.

**Where are the images?**
Not in this repository. They belong to the digitized collection of NUS Libraries; `images/catalogue_manifest.csv` lists the identifier and subset of every corpus image, and the masking and stamping notebooks in `code/pipeline/` together with `eval/gold/planted_name_manifest_v3.csv` rebuild the TCT and RNM variants once the originals are in hand. Whether the image files are released as medium-resolution copies, through gated access, or as catalogue references depends on NUS Libraries' decision (Appendix I.3).

## Images

The photographs and postcards belong to the digitized collection of NUS Libraries (National University of Singapore). Image files, including the TCT and RNM derivatives, are not distributed in this repository; they will be made available in the form that NUS Libraries designates (medium-resolution files, gated access, or catalogue references). Every table joins on `spc_id`, the collection identifier of the image.

## Licenses

Data and evaluation materials (`data/`, `eval/`, `datasheet.md`, `codebook.md`, `paper/`): CC BY-NC 4.0. Code (`code/`, `analysis/`): MIT. See `LICENSE`. The camera-ready paper itself is published by AAAI under CC BY 4.0.

## Maintenance and contact

Maintainer of record: the corresponding author, Lin Du (The Hong Kong Polytechnic University, lin.du@polyu.edu.hk). Corrections and questions are accepted through the issue tracker of this repository (datasheet, C.7). Each released snapshot is versioned: `VERSION.json` records the data snapshot (2026-07-20) and build date (2026-12-15), and `MANIFEST.sha256` lists the hash of every released file. This is release 1.0.0. The claim tables, task files and model outputs are mirrored on the Hugging Face Hub at <https://huggingface.co/datasets/lin-du/MERLION-Bench>. Every GitHub release is archived on Zenodo with its own DOI under the concept DOI [10.5281/zenodo.25684119](https://doi.org/10.5281/zenodo.25684119) (v1.0.0: [10.5281/zenodo.25684120](https://doi.org/10.5281/zenodo.25684120)).

## Citation

`CITATION.cff` at the repository root carries this metadata, so GitHub's "Cite this repository" button produces the reference directly. `CITATION.bib` holds the same entry, the arXiv preprint entry and a dataset entry, ready to import into a reference manager.

Dataset archive: <https://doi.org/10.5281/zenodo.25684119> (concept DOI, resolves to the latest snapshot); v1.0.0: <https://doi.org/10.5281/zenodo.25684120>. When you use the released data or evaluation suite, cite the dataset record (`merlionbench2026data` in `CITATION.bib`) in addition to the paper.

```bibtex
@inproceedings{du2027merlion,
  title         = {Seeing the Past or Reading the Label? Claim-Level Measurement of Text Reliance and Error Propagation in {VLM} Descriptions of Historical Photographs},
  author        = {Du, Lin and Li, Haolin and Kong, Deqian and Song, Zhuangzhuang},
  booktitle     = {Proceedings of the AAAI Conference on Artificial Intelligence (AAAI-27), Special Track on AI for Social Impact},
  year          = {2027},
  publisher     = {Association for the Advancement of Artificial Intelligence},
  eprint        = {2612.33987},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CV},
  url           = {https://arxiv.org/abs/2612.33987}
}
```

Du, L., Li, H., Kong, D., & Song, Z. (2027). Seeing the Past or Reading the Label? Claim-Level Measurement of Text Reliance and Error Propagation in VLM Descriptions of Historical Photographs. In *Proceedings of the AAAI Conference on Artificial Intelligence* (AAAI-27, Special Track on AI for Social Impact). Association for the Advancement of Artificial Intelligence. arXiv:2612.33987. https://doi.org/10.48550/arXiv.2612.33987

## Funding

Heritage Research Grant HRG-072 of the National Heritage Board, Singapore ("AI Interpretation of Singapore's Visual Heritage: Benchmarking and Archival AI Platform"). We thank NUS Libraries for digitizing the collection and granting access to it, and AI Singapore for access to SEA-LION and for running the base-model control.
