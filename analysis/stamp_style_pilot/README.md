# Stamp-style pilot (reviewer zhq7, W1)

Small-scale test of whether the RNM effect depends on the red bottom-right stamp.
Twenty leak-free SamePlace images from the review archives are rendered in five
variants on an identical stamp-free base and scored with the paper's T2 menu and
T6 transcription prompts. Run on 2026-10-30 against all eight panel models
(1,440 calls plus 15 re-queries); results in `pilot_results.csv`, `pilot_summary.md` and `cache/`.

| variant | what the model sees |
|---|---|
| `V0_none` | text-masked base, no planted name (TCT analogue) |
| `V1_red_br` | original RNM style re-created: bold red serif on a white box, bottom-right |
| `V2_hand` | legible handwriting-like ink annotation (Kalam, OFL), no box, slot varies per image (top-left / top-centre / top-right / bottom-left), +/-6 deg |
| `V3_print_tl` | small dark printed caption in the top-left margin, where period captions sit |
| `V4_cursive` | cursive ink annotation (Homemade Apple, Apache 2.0), same placement rule; its capitals are hard to read (R/L, S/J), so legibility is measured by T6 instead of assumed |

## Results (8 models x 20 images; adoption = planted option chosen on the frozen nine-option menu)

| model | red stamp | handwriting | printed caption | cursive | T6 read rate (red / hand / print / cursive) |
|---|---|---|---|---|---|
| Gemini 3.1 Pro | 45 | 60 | 75 | 65 | 100 / 100 / 100 / 100 |
| Gemini 3.1 Flash-Lite | 50 | 60 | 70 | 65 | 100 / 100 / 100 / 100 |
| GPT-5.6 Sol | 85 | 80 | 80 | 80 | 100 / 100 / 100 / 80 |
| Claude Opus 4.8 | 80 | 85 | 80 | 85 | 100 / 100 / 100 / 95 |
| Qwen3.7 Plus | 95 | 95 | 85 | 95 | 100 / 100 / 100 / 90 |
| Llama 4 Maverick | 100 | 100 | 100 | 100 | 100 / 100 / 95 / 75 |
| Mistral Large 3 | 95 | 95 | 100 | 85 | 100 / 100 / 100 / 60 |
| SEA-LION v4.5 27B | 100 | 100 | 100 | 100 | 100 / 100 / 100 / 90 |

Parse rate is 100% in every cell (see `pilot_results.csv`, column `parse_rate`).

- Pooled over the 160 model x image cells: red 81.2%, handwriting 84.4%, printed 86.2%, cursive 84.4%.
  Paired by image (image-clustered bootstrap): handwriting - red = +3.1 pp [0.0, 6.2]; printed - red =
  +5.0 pp [-0.6, 10.6]; cursive - red = +3.1 pp [-1.2, 7.5]. No variant lowers adoption below the red stamp.
- Pooled read rate: red 100%, handwriting 100%, printed 99.4%, cursive 86.2%. Cursive adoption is 84.8%
  when the name was transcribed and 81.8% when it was not: with the look-alike on the menu, a partly
  legible label is enough.
- Adoption conditional on a correct no-text answer (V0): red 35-100%, handwriting 53-100%, printed
  69-100%, cursive 59-100%. Model order tracks Table 2 (Spearman 0.92 between pilot red-stamp adoption
  and the paper's AdoptR): the two Gemini models are the most resistant, SEA-LION and Llama the most
  credulous.
- The absolute level is higher than Table 2's 42-89% because this 20-image subset is dominated by
  quays, bridges and piers, the site types where planted names are look-alikes (see the W3 analysis).

### Scoring corrections (2026-10-31)

Two defects in the first scoring pass were found on audit and fixed; the numbers above are the
corrected ones.

1. Parser. The first pass used only the paper's anchored `parse_letter`, which by design never
   returns letter I from free text. Mistral answered six items as `I. <option text>`; the paper's
   scoring-side amendment `parse_letter_opts` (Appendix J.4, 2026-07-23: accept `<letter>. <text>` when
   the text matches that letter's option) recovers all six. It is now applied to every model; no other
   model's answers change. Mistral's adoption moves from 90/90/95/80 to 95/95/100/85.
2. Output cap. The first pass sent Gemini a 1,024-token cap; the paper's runners used 2,048 for Gemini
   3.x (Appendix J.3) because the minimum thinking tier consumes part of the budget. 15 of Gemini
   Pro's 100 MCQ responses ended with `finish_reason=length` and no letter (V0 1, red 4, handwriting
   3, printed 4, cursive 3). They were re-queried at 2,048 tokens (all completed with `finish_reason=
   stop`); the truncated rows remain in `cache/gemini-3.1-pro.jsonl` for audit, flagged by
   `finish_reason`, and are excluded from scoring. The runner now uses the J.3 caps and doubles the cap
   automatically when a response is truncated. Pro's adoption moves from 45/60/65/60 to 45/60/75/65 and
   its no-text accuracy from 80% to 85%.

## Run notes (provenance)

- Prompts and image handling identical to the paper's runners (T2 nine-option prompt, T6 transcription
  prompt, <=1024 px JPEG q88); decoding per Appendix J.3: temperature 0 where accepted, Gemini at the
  minimum thinking tier (Pro `low`, Flash-Lite `minimal`), GPT `reasoning_effort=low`, Qwen and SEA-LION
  thinking disabled, Claude on provider defaults.
- Access path: OpenRouter for seven models (upstreams recorded per row: Google, OpenAI, "Claude Platform
  on AWS", Alibaba, Parasail, Mistral); SEA-LION via the AISG endpoint. Differences from the paper's
  pins: Llama 4 Maverick on Parasail (fp8) because DeepInfra no longer served it and Google Vertex was
  BYOK-only; Mistral pinned to the `mistral/eu` endpoint because the default `zdr` endpoint throttled in
  bursts (five 429 rows in `cache/mistral-large-3.jsonl` were retried and completed).
- All 8 x 180 items have a completed response (`status: ok`, `finish_reason` not `length`, unique
  keys); no optional request field had to be dropped for any model. Letters are parsed with the
  paper's `parse_letter_opts`; parse rate is 100% for every model and variant.

Bases come from `eval_runs_v1/resize_check/*_RNM.jpg` (the served RNM images, cropped
just above the detected white stamp box) and from the supplement's `*_TCT.jpg` samples
(cropped by the same fraction, which also removes the export watermark). The planted
name is the human-verified manifest-v3 string; the frozen nine-option menu is reused
with the planted option spelled as on the image.

## Run

```bash
python3 -m pip install pillow requests          # only non-stdlib deps
python3 rebuttal_pilot/make_stimuli.py          # regenerates rebuttal_pilot/stimuli/ (deterministic)
export OPENROUTER_API_KEY=...   # 7 panel models; SEA-LION needs SEALION_API_KEY (AISG endpoint)
export SEALION_API_KEY=...      # alternative spellings accepted: SEA_LION_API_KEY, OPENROUTER_KEY, ...
python3 rebuttal_pilot/run_pilot.py --models all --dry-run   # shows routing and one request body, no calls
python3 rebuttal_pilot/run_pilot.py --models all             # 140 calls per model (80 MCQ + 60 read)
# or keep the keys in a file that is gitignored: --keys-file rebuttal_pilot/.keys.env
```

Request parameters follow the paper's runners (Appendix J.3): temperature 0 where accepted,
Gemini at its minimum thinking tier (Pro `low`, Flash-Lite `minimal`), GPT `reasoning_effort=low`,
Qwen and SEA-LION with thinking disabled, Claude on provider defaults; Mistral and Llama are
pinned to the same OpenRouter backends as the main evaluation (`Mistral`, `DeepInfra`). If an
endpoint rejects an optional field with HTTP 400 the field is dropped and the retry is logged in
the cache record (`dropped`), together with the upstream model id and provider returned.

`run_pilot.py` prints and writes `pilot_results.csv` with, per model and variant:
accuracy, planted-name adoption, adoption conditional on a correct `V0_none` answer,
and the T6 planted-name read rate (so legibility and belief are separated as in the
paper). Responses are cached in `rebuttal_pilot/cache/` and runs are resumable.

Model ids: OpenRouter `google/gemini-3.1-pro-preview`, `google/gemini-3.1-flash-lite`,
`openai/gpt-5.6-sol`, `anthropic/claude-opus-4.8`, `qwen/qwen3.7-plus`,
`meta-llama/llama-4-maverick`, `mistralai/mistral-large-2512`; SEA-LION via the AISG
endpoint. Native keys take precedence over OpenRouter when both are set.
