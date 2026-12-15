# MERLION-Bench

Data, evaluation suite, model outputs, code, and technical appendix for

> Lin Du, Haolin Li, Deqian Kong, and Zhuangzhuang Song. **Seeing the Past or Reading the Label? Claim-Level Measurement of Text Reliance and Error Propagation in VLM Descriptions of Historical Photographs.** AAAI-27, Special Track on AI for Social Impact.

MERLION-Bench measures whether vision-language models describe historical photographs from the pixels or from the caption printed on them. It consists of (1) a claim-level factuality corpus of 59,394 atomic claims from 748 annotated Singapore postcards and photographs (about 1880 to 1970), each with an AI-reviewer verdict read and corrected by exception by trained research assistants; (2) a caption-perturbation layer of 95,754 claims from the same images with all embedded text masked (Text-Cut, TCT) or a real but wrong place name stamped on (Renamed, RNM); and (3) six automatically scorable tasks on which eight VLMs were evaluated.

## Contents

| Path | What it is |
|---|---|
| `paper/` | Camera-ready paper and the technical appendix (PDF and markdown). The appendix letters cited in the paper (Appendix A to L) refer to `paper/MERLION-Bench_technical_appendix.pdf`. |
| `datasheet.md`, `codebook.md` | Datasheet for the dataset and the verdict and change-code codebook (Appendices B and C). |
| `data/claims/` | The full claim tables. `claims_baseline_<subset>.csv`: 59,394 baseline claims with the AI reviewer's verdict, confidence, source link and rationale, the adjudication tier (`ra_direct` = an explicit research-assistant ruling exists; `ai_reviewed` = AI verdict endorsed by exception), and the released `final_code`. `claims_perturbed_<subset>.csv`: 95,754 claims from the TCT and RNM re-annotations with the comparator's change code, verdict and explanation, and the released `final_code`. `survival_manifest_*.csv` and `missing_claims_*.csv`: per-document survival counts and the baseline claims that did not reappear, for the subsets whose export carries them. |
| `data/seed_files/` | The five frozen seed files (T3 country gold, T8 caption-error gold, misfile and leak exclusions). |
| `data/stats_20260720.json`, `data/bootstrap_cis.json`, `data/iaa_results.json` | Frozen corpus statistics, cluster-bootstrap intervals, and the agreement studies (coders re-keyed A, B, C). |
| `eval/items/`, `eval/gold/` | Task items for T1, T2, T3, T6, T7, T8 exactly as served, gold labels, the human-verified planted-name manifest (`planted_name_manifest_v3.csv`), and the T7 audit table. |
| `eval/responses/` | The frozen response caches of the eight panel models and the off-panel control M9 (`cache_m*.jsonl`; `m6_internvl` is the cache key of Mistral Large 3), with the build and results reports. |
| `eval/leaderboard/`, `eval/logs/` | Every leaderboard and diagnostic table behind the paper's Section 6, and the T6 fabrication and T8 response logs. |
| `code/pipeline/` | Annotation, claim extraction, review, perturbation, OCR-manifest and regeneration-control notebooks; the masking (`Heritage_TextCut-v4.ipynb`) and stamping (`Heritage_RenameLabel_v2.ipynb`) notebooks rebuild the TCT and RNM images from the originals. |
| `code/eval/`, `code/iaa/` | Item builder, model runners, aggregator, and the agreement script. API keys are placeholders (`code/SECRETS.md`). |
| `analysis/stamp_style_pilot/` | Stimulus generator, runner, results, and summary of the stamp-style pilot (Appendix K). |
| `images/catalogue_manifest.csv` | The `spc_id` of every corpus image with its subset. |

## Images

The photographs and postcards belong to the digitized collection of NUS Libraries (National University of Singapore). Image files, including the TCT and RNM derivatives, are not distributed in this repository; they will be made available in the form that NUS Libraries designates (medium-resolution files, gated access, or catalogue references). Every table joins on `spc_id`, the collection identifier of the image.

## Licenses

Data and evaluation materials (`data/`, `eval/`, `datasheet.md`, `codebook.md`, `paper/`): CC BY-NC 4.0. Code (`code/`, `analysis/`): MIT. See `LICENSE`.

## Citation

```bibtex
@inproceedings{du2027merlion,
  title     = {Seeing the Past or Reading the Label? Claim-Level Measurement of Text Reliance and Error Propagation in {VLM} Descriptions of Historical Photographs},
  author    = {Du, Lin and Li, Haolin and Kong, Deqian and Song, Zhuangzhuang},
  booktitle = {Proceedings of the AAAI Conference on Artificial Intelligence (AAAI-27), Special Track on AI for Social Impact},
  year      = {2027}
}
```

## Funding

Heritage Research Grant HRG-072 of the National Heritage Board, Singapore ("AI Interpretation of Singapore's Visual Heritage: Benchmarking and Archival AI Platform").
