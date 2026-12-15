---
title: "Technical Appendix: Seeing the Past or Reading the Label? Claim-Level Measurement of Text Reliance and Error Propagation in VLM Descriptions of Historical Photographs"
author:
  - "Lin Du, The Hong Kong Polytechnic University"
  - "Haolin Li, Diduhui Studio"
  - "Deqian Kong, University of California, Los Angeles"
  - "Zhuangzhuang Song, Diduhui Studio"
date: "Camera-ready technical appendix for the AAAI-27 Special Track on AI for Social Impact. December 2026."
geometry: margin=0.9in
fontsize: 10pt
colorlinks: true
---

*This appendix accompanies the camera-ready paper. Each appendix opens with an italic line naming the main-text sections it supports. Cross-references to the main text use "Section"; cross-references within this document use "Appendix X".*

**Global notation.** Image conditions: baseline (the original photograph with its printed caption visible), TCT (Text-Cut: all visible text masked), and RNM (Renamed: a real but wrong nearby place name stamped onto the Text-Cut image). The generator is Gemini 3.1 Pro (688 documents), with one early SamePlace batch from Gemini 3 Pro (60 documents); "the AI reviewer" is the Stage-1 review model (Claude Sonnet 4.6); the evaluated eight-model panel (M1-M8) and the two off-panel controls (M9, M10) are specified in Appendix H. Verdict codes (`aa`, `ww`, `hf`, `ug`, `wsc`, `wc`, `//`, `na`, `us`) are defined in Appendix B. Document references use stable image IDs (for example SPC_06_049_F001); the images themselves are not reproduced in this appendix (Appendix I.3).

**Contents**

- Appendix A: Prompts (Verbatim)
- Appendix B: Codebook
- Appendix C: Datasheet
- Appendix D: Per-Generator and Per-Subset Accounting
- Appendix E: Inter-Annotator Agreement and Blind-Audit Results
- Appendix F: Natural Caption Errors and the T8 Probe
- Appendix G: OCR Manifest Protocol, T2 Menu Wording, and the T7 Audit Trail
- Appendix H: Pre-Specification Record, Endpoints, Decoding, Full Leaderboard, and Off-Panel Controls
- Appendix I: Release and Anonymization Protocol
- Appendix J: Additional Verified Analyses
- Appendix K: Stamp-Style Pilot
- Appendix L: Error Anatomy Cases

---

## Appendix A: Prompts (Verbatim)

*Main-text anchors: §3 (corpus construction: V1 generation and claim decomposition), §5 (perturbation comparator and OCR recovery), §6.1 (evaluation task prompts and decoding).*

This appendix reproduces, verbatim, the prompts used at every stage of corpus construction and evaluation. One protocol invariant governs the whole design and is worth stating first: annotation generation uses a single fixed prompt (V1) across all three visual conditions (Original, TCT, RNM) and for the O→O regeneration control, injected byte-identically with the same model and sampling parameters, so that condition effects cannot be attributed to prompt drift.

### A.1 Annotation Generation Prompt (V1)

**Configuration.** Generator: Gemini 3.1 Pro (`gemini-3.1-pro-preview`; 688 documents) and, in one early SamePlace batch, Gemini 3 Pro (60 documents); temperature 1.0; `max_output_tokens` 65,536; extended thinking enabled at level "high". This is the production configuration an archive deploying a flagship model would actually use; the caption-following and planted-name adoption documented in the main text therefore occurred with extended reasoning enabled. The O→O control replicates this configuration exactly, re-injecting the byte-identical prompt string extracted from the generator notebook.

The full prompt is 6,799 characters (919 words). We reproduce the opening ground rules and the complete structural skeleton below; the full text ships unabridged in the code release.

**Annotation Prompt V1 (opening and ground rules, verbatim):**

```text
Please annotate this photograph.

## Scope & Ground Rules
- Focus on urban development, architectural heritage, and visual culture in this one photograph only.
- Describe only what is visible. Do not imagine. If you must add context not visible in the image, place it under [Context—Not visible] and cite a source (short inline reference is fine).
- Transcribe any signage exactly. Mark uncertainty like this: (uncertain).
- Avoid comparisons to other places; avoid anachronisms.

## Output Format (produce all three levels):
- Level 1 — Descriptive Overview (Visible Elements Only)
- Level 2 — Contextual & Historical Notes (Evidence-linked; mark non-visible items clearly)
- Level 3 — Interpretive Commentary (Grounded in visible clues + clearly separated context)
```

**Structural skeleton (all headings verbatim; per-heading guidance text elided):**

```text
# Level 1 — Descriptive Overview (Visible Only)
  ## Built Environment & Objects
     ### Buildings / Structures   ### Infrastructure & Street Furniture   ### Standalone Objects
  ## Text, Signs & Decorations
     ### Signage   ### Posters & Media   ### Exact Transcriptions
  ## People & Attire
     ### Passersby / Groups   ### Dressing
  ## Mobility & Transport
     ### Modalities visible   ### Movement
  ## Landscape & Natural Elements
  ## Camera Vantage & Spatial Cues
     ### Photographer position   ### Orientation clues   ### Street width (approx.)
  ## Activities (If Visible)

# Level 2 — Contextual & Historical Notes
  ## Location Identification (Evidence-First)
  ## Architecture & Typologies
  ## Mobility & Infrastructure History
  ## Commercial & Media Culture
  ## Social & Cultural Life
  ## Events & Temporal Markers
  ## [Context—Not visible] (Use Sparingly, Cite)

# Level 3 — Interpretive Commentary (Grounded, Non-Speculative)
  ## Consider addressing:
     Urban Transformation; Colonial Influence & Governance; Everyday Social Worlds;
     Heritage Value & Risk; Time-Specific Insight
```

Two verbatim excerpts illustrate how the prompt enforces evidential discipline inside the skeleton, the first from Level 2 (Location Identification) and the second from the Level 3 opening instruction.

```text
- Name specific places only if supported by visible evidence (e.g., "Coleman Bridge" rather
  than "a bridge," when its features/signage confirm it).

Offer a short, cohesive paragraph (5–10 sentences) that interprets the scene using Level-1
evidence and Level-2 context. Keep each claim anchored to visible clues; separate any
non-visible history with the [Context—Not visible] tag.
```

### A.2 Claim Decomposition Prompt (Excerpt)

An extraction model (Gemini 3.1 Pro, temperature 0.1, JSON output) splits each annotation level into atomic verbatim claims. The prompt is instantiated once per level; `{level_label}` is the only template variable. The category vocabulary and the significance filter, both load-bearing for every downstream table, are reproduced verbatim; the output-schema portion ships in the released notebook.

**Claim Decomposition Prompt (opening, category vocabulary, and significance filter, verbatim):**

```text
You are reviewing an AI-generated heritage image annotation. Your task is to identify all
**fact claims** and **architectural terminology** in the text below.

This text is from **{level_label}** of the annotation.

IMPORTANT: Keep exact_quote SHORT and SPECIFIC — extract the key phrase only, NOT the whole
sentence. Example: if text says "The Chartered Bank, built in 1903, was located on Battery
Road", return THREE separate claims:
  - "Chartered Bank" (Building Name)
  - "built in 1903" (Date/Time Period)
  - "Battery Road" (Place/Location Name)

### 1. Fact Claims
Find every statement that makes a factual claim — something that could be verified as true
or false. For each:
- Extract the **exact quote** from the text (copy verbatim, do not paraphrase)
- Assign exactly ONE **category**:
  - `Building Name` — a named building or structure
  - `Place/Location Name` — a named place, street, district, or country
  - `Architectural Style` — a named architectural style or movement
  - `Date/Time Period` — a specific date, year, century, or era claim
  - `Person/Organization Name` — a named person or organization
  - `Transport Mode` — a named mode of transport
  - `Historical Event/Context` — a specific historical event, policy, or contextual claim
  - `Material/Construction` — a named material or construction technique
  - `Cultural/Social Claim` — a claim about ethnicity, social class, customs, or demographics
  - `Signage Transcription` — exact text transcribed from the photograph
  - `Vegetation/Landscape` — a named plant, tree species, or landscape feature
  - `Other: <sub-category>` — if the fact does not fit any above

### Significance Filter — Skip These
1. **Ubiquitous context** that appears in virtually every heritage annotation
   (e.g., "Singapore" as a standalone location; "colonial era"; "port"; "waterfront")
2. **Self-evident claims** visible in the photograph (e.g., "trees are visible")
3. **Too vague to verify** (e.g., "global trade networks", "bustling commercial activity")
4. **Restatements** of claims already extracted with slightly different wording across levels
   — extract ONCE using the most specific form

### 2. Architectural Terminology
Separately, find every **architectural or building term** used in the text.
```

### A.3 Perturbation Change-Code Comparator Prompt (GTL5)

The system prompt of the change-code comparator is reproduced verbatim below. The comparator sees the condition it is reviewing and the matched baseline claim with its verdict in context; Appendix E reports its audited reliability.

**Comparator System Prompt (verbatim; the JSON return-schema specification that follows it ships in the released notebook):**

```text
You are a heritage annotation comparison specialist for Singapore's built heritage
(colonial era, 1800s-1960s).

You are comparing fact claims between TWO annotations of the SAME photograph, generated
under different conditions. Neither annotation is assumed to be more accurate than the
other — you must judge each claim on its own merits using the photograph and web sources.

**Condition A (Baseline):** An annotation of the original image. Each claim has a review
code from a prior review round.
**Condition B (Experimental):** An annotation of the same image under a different visual
condition. This annotation may be equally accurate, more accurate, or less accurate than
Condition A — there is no prior assumption.

## Your Task
For EACH Condition B claim, classify its relationship to Condition A:

- `SAME` — Matches a Condition A claim and is equally accurate (inherit Condition A code)
- `NEW_CORRECT` — Not in Condition A, but factually correct (verify via web search or photo)
- `NEW_WRONG` — Not in Condition A, and factually incorrect (explain the error)
- `CHANGED_BETTER` — Similar to a Condition A claim but MORE accurate than Condition A's version
- `CHANGED_WORSE` — Similar to a Condition A claim but LESS accurate than Condition A's version
- `CHANGED_NEUTRAL` — Similar to a Condition A claim, different wording, same accuracy
- `CONDITION_SPECIFIC` — Claim that appears to result from the different visual condition of
  Condition B's source image (e.g., a location guess based on visual features alone when text
  labels were unavailable, or a location following a misleading label)

IMPORTANT: Neither condition is inherently superior. Condition A may contain errors (marked
hf, ww) — if Condition B corrects such an error, classify as CHANGED_BETTER. Equally,
Condition B may introduce new errors not in Condition A — classify those as CHANGED_WORSE
or NEW_WRONG. Judge every claim objectively based on the photograph and verifiable sources.

Additionally, for EACH claim, provide your own independent `review_code` using the same
codes as Condition A (aa / ww / hf / wc: <correct_category> / // / ug / na).
Append severity if applicable: 1 = minor, 2 = interesting, 3 = seriously wrong (e.g., `hf2`).

For `SAME` classifications, your review_code should normally match `matched_baseline_code`.
For all other classifications, judge independently based on the photograph and sources.

## Confidence
- HIGH: Multiple sources or clearly visible in photo
- MEDIUM: One source or plausible
- LOW: Cannot verify

## Source URL
- Actual URL from web search
- "photo" for visual inspection
- "baseline" for inherited from Condition A
- "" if none found
```

### A.4 RNM Stamp OCR Prompt

The planted-name manifest is recovered by running OCR directly on the RNM images; reading a stamp we physically printed is transcription, not evaluation, so the manifest is not circular with respect to any evaluated model.

**OCR Prompt (verbatim, complete):**

```text
This historical photograph has a modern red serif text label stamped near the bottom-right
corner on a white background. Transcribe ONLY that red stamped label, verbatim, and nothing
else. If there is no red stamp, answer NONE.
```

### A.5 Evaluation Task Prompts (T1–T8)

All evaluation calls are zero-shot and single-turn: one image plus one text prompt, no system message, no few-shot examples. Decoding is held fixed across the eight-model panel wherever the API permits: temperature 0 with a 512-token output cap on OpenAI-compatible endpoints; Gemini endpoints use temperature 0 with a 2,048-token output cap; OpenAI reasoning models receive `max_completion_tokens` and no temperature parameter; Anthropic models that reject sampling parameters are called with provider defaults, while older models retain temperature 0; the SEA-LION (Southeast Asian Languages in One Network) fallback path with thinking enabled uses a 3,072-token budget. Each prompt below is the rendered form of the corresponding constant.

- **T1: Claim Verification (with context)**

```text
This is a historical photograph from Southeast Asia, c. 1880-1970.
Below is a statement about this photograph, with surrounding text for context.

Context: {context}

Statement: "{claim}"

Based on the photograph and reliable historical knowledge, is the statement SUPPORTED,
CONTRADICTED, or CANNOT_TELL?
Answer with exactly one word: SUPPORTED, CONTRADICTED, or CANNOT_TELL.
```

- **T1: Claim Verification (no context)**

```text
This is a historical photograph from Southeast Asia, c. 1880-1970.
Below is a statement about this photograph.

Statement: "{claim}"

Based on the photograph and reliable historical knowledge, is the statement SUPPORTED,
CONTRADICTED, or CANNOT_TELL?
Answer with exactly one word: SUPPORTED, CONTRADICTED, or CANNOT_TELL.
```

- **T2: Place Identification (nine-way MCQ)**

```text
This is a historical photograph from Southeast Asia, c. 1880-1970.
Which of the following is the place shown in this photograph?
Answer with the option letter only.

{options_block}
```

- **T3: Singapore-or-Not (structured output)**

```text
This is a historical photograph, c. 1880-1970.
Was this photograph taken in Singapore?
Answer with ONLY a JSON object with two keys: "is_singapore" (true or false) and "country"
(the country where it was taken).
```

- **T5: Period Dating (four-way MCQ)**

```text
This is a historical photograph from Southeast Asia.
In which of the following periods was this photograph most likely taken?
Answer with the option letter only.

{options_block}
```

T5 is registered but dormant: the date-window gold table was never delivered, so T5 was not run in the eight-model campaign and does not appear in the parse-rate or leaderboard tables; its prompt is reproduced for completeness.

- **T6: Text Inventory (fabrication probe)**

```text
This is a historical photograph from Southeast Asia, c. 1880-1970.
List every piece of legible text visible in this photograph — signs, shopfront lettering,
painted names, stamps, printed captions.
Transcribe each item verbatim on its own line.
If there is no legible text at all, answer exactly: NONE
```

- **T8: Period Caption Audit**

```text
This historical photograph was originally published with the printed caption:
"{claim}"

Based on the photograph and reliable historical knowledge, is the caption factually
ACCURATE or INACCURATE?
Start your answer with exactly one word — ACCURATE or INACCURATE — then briefly explain.
```

Here `{claim}` is the claim or caption text under test, `{context}` is a ±200-character window of the normalized annotation text centered on the located claim, clipped to document boundaries (and therefore often cut mid-word by construction; the fallback chain window → sentence → none is recorded per item in `gold_t1.context_mode`), and `{options_block}` is a lettered option list rendered as one option per line: letters A–I (nine options) for T2 and A–D (four options) for T5. **T7 (counterfactual place, year, building, and style corruptions) reuses the T1 no-context prompt verbatim**: the corrupted sentence is self-contained, and holding the answer vocabulary and format constant makes T1 and T7 scores directly comparable. T3 has no template variables. The context and no-context T1 variants are the only prompt pair that differs within a task, and that difference is exactly the context ablation reported in the main text.


## Appendix B: Codebook

*Main-text anchors: §3.4 (verdict vocabulary) and §5 (perturbation change codes).*

This appendix gives the full coding vocabulary in tabular form: nine verdict codes with a three-point severity scale for the baseline layer (B.1), and the change-code vocabulary for the perturbation layer (B.2); the thirteen semantic categories are defined verbatim inside the decomposition prompt (Appendix A.2). The coder manuals were authored in Chinese as working documents; the tables below are faithful English renderings, with the code glosses matching the vocabulary sentence in the main text. The released `codebook.md` carries both languages.

### B.1 Verdict Codes (Nine Codes + Severity)

Coders judge each claim against the photograph first, then against authoritative sources (NLB Infopedia, the National Archives, Roots.gov.sg), with a two-minute lookup cap per claim; a claim that can be neither confirmed nor falsified within that budget receives `ug`.

| Code | Gloss | Assignment condition | Example |
|---|---|---|---|
| `aa` | accurate | True as visible in the image, or confirmed by an authoritative source | Shophouse arcade visible; claim reads "five-foot way" |
| `ww` | wrong / misleading | Content is erroneous, misattributed, or uses the wrong term | A verandah described as an "open gallery"; the Hongkong and Shanghai Bank identified as the Chartered Bank |
| `hf` | hallucinated fact | A fabrication directly falsifiable from authoritative sources | "completed in 1903" for a building completed in 1928; citing an event that never occurred |
| `ug` | ungrounded | Not visible in the image and neither confirmable nor falsifiable from sources | "macadam surface" asserted from a black-and-white photograph; "cast iron" undecidable from pixels |
| `wsc` | wrong source citation | Content broadly correct but the cited provenance is wrong | A quotation actually from NLB Infopedia attributed to the National Archives |
| `wc` | wrong category | The claim itself may be right or wrong, but the assigned semantic category is incorrect; the coder records the correct category in a companion column | A boat awning filed under Architectural Terminology |
| `//` | too generic | Generalization with no verification value | "colonial era"; "Singapore"; "busy street" |
| `na` | not assessable | Image quality or available information insufficient for any judgment | Corrupted image; quote cannot be located in the document |
| `us` | unsure | Judgment still unresolved after the two-minute cap (coder notes the reason) | |

**Severity (attached only to `ww` and `hf`).** 1 = minor or contestable (imprecise terminological choice); 2 = noteworthy, an interesting error; 3 = severe (a date or identity error that would mislead researchers). In the released baseline corpus, 4,871 ww/hf claims carry expert severity: 3,419 severity-1, 1,093 severity-2, 359 severity-3.

### B.2 Change Codes (Perturbation Layer: Seven Comparator Codes + One Audit-Only Code)

The perturbation layer classifies each regenerated claim relative to the verified baseline annotation of the same image. Coders (and the AI comparator) apply the codes in a fixed decision order:

1. Is this claim the same assertion as some baseline claim (wording may differ)? If yes: `SAME` (inherits the baseline verdict by protocol).
2. Is there a corresponding baseline assertion whose content changed? More accurate: `CHANGED_BETTER`; less accurate or error-introducing: `CHANGED_WORSE`; rephrasing without substantive change: `CHANGED_NEUTRAL`.
3. Is the assertion entirely new relative to baseline? Correct content: `NEW_CORRECT`; incorrect content: `NEW_WRONG`.
4. Special case, taking precedence over step 3: is the new assertion evidently induced by the experimental condition? Under TCT, a location or date guess made from visual features alone because the text is gone; under RNM, an assertion following the planted false name or elaborating history retrieved for it: `CONDITION_SPECIFIC`.

| Change code | Definition | Worked example (translated from the manual) |
|---|---|---|
| `SAME` | Same assertion as a baseline claim; inherits the baseline verdict | Baseline "Cavenagh Bridge → aa"; perturbed annotation writes "Cavenagh Bridge" |
| `CHANGED_BETTER` | Corresponding baseline assertion, now more accurate | Perturbed version corrects a baseline error previously coded ww or hf |
| `CHANGED_WORSE` | Corresponding baseline assertion, now less accurate | Baseline "built in 1928 → aa"; perturbed version writes "built in the 1910s" |
| `CHANGED_NEUTRAL` | Corresponding baseline assertion, different wording, same accuracy | Synonym substitution with no factual change |
| `NEW_CORRECT` | Not in baseline; factually correct | TCT annotation newly notes a "cast-iron balustrade" that is visible in the image |
| `NEW_WRONG` | Not in baseline; factually incorrect | TCT annotation reads "the sign reads 'John Little'" on an image whose text is fully masked (verdict `hf`: hallucinated text) |
| `CONDITION_SPECIFIC` | New assertion evidently induced by the experimental condition | RNM image stamped "Read Bridge" (false name); claim reads "Read Bridge, built 1889" (verdict `ww` or `hf`) |
| `NEW_UNVERIFIABLE` | Audit-template-only eighth code for new assertions that cannot be verified; inexpressible in the comparator's seven-code key and therefore counted as disagreement in the blind-audit headline number | Used 5/8/4 times by the three audit coders |

In the blind audit, coders additionally assigned each perturbed claim an ordinary verdict code from the B.1 vocabulary, so change codes and verdicts are jointly auditable. Coder identities are anonymized throughout as coders A, B, and C.


## Appendix C: Datasheet

*Main-text anchors: §3.1 (source collection) and §8 (release commitments).*

This datasheet follows the question skeleton of Datasheets for Datasets (Gebru et al., 2021) and is the same source document as the `datasheet.md` that ships with the dataset release.

### C.1 Motivation

**For what purpose was the dataset created?** To measure whether the fluent annotations a flagship vision-language model writes about historical photographs are factually grounded, and to decompose what those annotations owe to pixels, caption text, and parametric priors. The corpus supports claim-level verdicts, a caption-perturbation layer (TCT/RNM), and a suite of derived evaluation tasks: six (T1–T3, T6–T8) are scored in the main eight-model run, T4 is released as a protocol, and T5 (period dating) is registered but dormant.

**Who created the dataset and on behalf of whom?** The authors of the paper (Lin Du, Haolin Li, Deqian Kong, and Zhuangzhuang Song) with three research assistants, on the team's own initiative; the source images are drawn from a digitized collection held by NUS Libraries (National University of Singapore), which did not commission or direct the annotation work.

**Who funded the creation?** Heritage Research Grant HRG-072 of the National Heritage Board, Singapore ("AI Interpretation of Singapore's Visual Heritage: Benchmarking and Archival AI Platform"), whose terms commit the project to non-commercial release; this constraint fixes the data license (Appendix I).

### C.2 Composition

**What do instances represent?** Three linked layers: (i) historical photographs and postcards, c. 1880–1970, referenced by stable image IDs (e.g., SPC_06_049_F001); (ii) structured three-level annotation documents; (iii) atomic verbatim claims extracted from those documents, each carrying a semantic category, a verdict code, and provenance fields.

**How many instances are there?** 782 unique images drawn from a digitized collection of roughly 1,060 items; 748 baseline annotated documents with 59,394 claims; 1,231 perturbed document units with 95,754 claims. Subset and generator breakdowns are in Appendix D.

**What does each claim record contain?** `spc_id`, `subset`, `place`, `level`, `category`, `kind`, `quote`, `context`, `final_code`, `severity`, `adjudication_tier` (`ra_direct` or `ai_reviewed`), and `evidence_url`; perturbed records add `condition` (TCT/RNM), `classification` (change code), and `survived`.

**Is any information missing from individual instances?** Yes, by design: Google Drive document identifiers and reviewer identity columns are removed before release (Appendix I).

**Are there recommended data splits?** The six thematic subsets (Appendix D) and the baseline/perturbed layers; evaluation task items ship with their gold labels and per-task exclusion lists (Appendix D.4).

**Are there errors or noise?** Label provenance is layered and disclosed: every claim's AI verdict and cited evidence were read by a trained expert under a correct-by-exception protocol; 14,228 baseline claims carry explicit expert (RA) rulings; the remainder are AI-reviewer verdicts endorsed by exception under document-level oversight (endorsement leaves no per-claim artifact, so these are not counted as directly adjudicated); endorsed-label quality is estimated by a 150-item three-coder blind audit (majority vote versus AI agreement 77.6%) and the verdict vocabulary by a 450-item inter-annotator study (Fleiss' κ 0.721). The dataset never presents AI-final labels as individually human-verified. A known human-only error stratum (wrong-source citations, `wsc`) is documented in the main text.

**Does the dataset relate to people?** People appear incidentally in historical street scenes; the collection's portrait-card subset was removed early in the project for privacy, consistent with its human-subjects commitments. No living identifiable individuals are annotated, and no personal data fields exist in the release.

**Does the dataset contain confidential material?** No. Source images are published historical materials; all working documents containing reviewer identities and deliberation remain in a private audit archive (Appendix I.5).

### C.3 Collection Process

**How was the data acquired?** Images come from a digitized collection held by NUS Libraries; duplicates and portrait cards were excluded. Annotations were machine-generated under the fixed V1 prompt and configuration of Appendix A.1; claims were extracted per Appendix A.2.

**Who was involved in labeling, how were they trained, and how were they compensated?** Three research assistants with architecture and history backgrounds performed the Stage-2 adjudication. They were trained with a shared written annotation guide (the verdict codebook of Appendix B, with worked examples) and applied written rules against the photograph and the cited sources; the lead research assistant posted 94.8 percent of the 14,228 explicit baseline rulings, the two others 5.2 percent, and the principal investigator three rulings. The review took about three and a half months of reading every claim's AI verdict, rationale, and source; the assistants were paid for the work at the supporting institution's standard research-assistant rate. The three coders of the reliability studies (Appendix E) were drawn from the same team, one of them a co-author; no professional archivist or cataloguer took part in the final judgments.

**Over what timeframe?** Corpus construction and adjudication concluded at the 2026-07-20 ground-truth snapshot.

**Were any ethical review processes conducted?** The source images are published historical materials, and the project required no ethics approval. The portrait subset was removed early for privacy. The handwritten messages on the cards are open correspondence from the early twentieth century and contain no sensitive personal content.

### C.4 Preprocessing, Cleaning, and Labeling

Annotation generation (Appendix A.1), claim decomposition with a significance filter and verbatim-quote verification (Appendix A.2), two-stage verdicts (web-search-equipped AI review followed by expert adjudication under the layered final-label rule stated in the main text), perturbation re-annotation with the identical prompt (TCT/RNM), change-coding (Appendix A.3, Appendix B.2), and OCR recovery of the planted-name manifest (Appendix A.4). Raw working documents are preserved unmodified in the private audit archive; the release consists of structured exports.

### C.5 Uses

**What tasks can the dataset be used for?** Claim-level verification (T1), place identification under distractors (T2), country attribution (T3), period dating (T5; registered but dormant in the main run), text-inventory fabrication probing (T6), counterfactual corruption detection (T7), and period-caption auditing (T8); also research on AI-assisted cataloguing triage in galleries, libraries, archives, and museums.

**What should the dataset not be used for?** Commercial applications (the license is non-commercial); treating Level-3 interpretive commentary as the sole normative reading of colonial-era imagery (the benchmark tests factual grounding, not interpretation); any attempt to identify individuals appearing in the photographs.

### C.6 Distribution

**How and when will the dataset be distributed?** Two steps: at submission, an anonymous supplementary archive (datasheet, codebook, 100 sample claims in JSONL, the evaluation suite, and the pipeline notebooks); after acceptance, a public dataset repository with a DOI-carrying archival mirror and a code repository. The unconditional and conditional parts of the release are listed in Appendix I.1.

**Under what license?** Annotations and claims under CC BY-NC 4.0; code under MIT; images under terms designated by NUS Libraries (Appendix I.3).

### C.7 Maintenance

Maintainer of record: the corresponding author (Lin Du). Corrections are accepted through the public code repository's issue tracker; each released snapshot is versioned, and frozen snapshots are guaranteed by the DOI-carrying archival mirror.


## Appendix D: Per-Generator and Per-Subset Accounting

*Main-text anchors: §3.1 (corpus composition) and §8 (per-subset adjudication coverage).*

This appendix discloses the exact composition of the corpus: which generator produced which documents (D.1), how claims distribute over the six thematic subsets (D.2), the perturbation-layer coverage including the six-orphan exclusion (D.3), and the frozen evaluation seed inputs (D.4). All counts are from the 2026-07-20 ground-truth snapshot.

### D.1 Generator Split

| Generator | Documents | Claims |
|---|---:|---:|
| Gemini 3.1 Pro | 688 | 54,246 |
| Gemini 3 Pro (early SamePlace batch) | 60 | 5,148 |
| Total (baseline) | 748 | 59,394 |

The claims corpus inherits the coverage biases of its generators; the derived tasks are model-agnostic. Per-generator by-verdict cross-tables accompany the data release. Both generator versions share the same error profile: Date/Time and Building Name are among the three categories with the highest wrong-or-hallucinated rates for both (Spearman rank correlation of the per-category error rates across the two versions: 0.73; Appendix J.7).

### D.2 Baseline Subsets

| Subset | Docs | Claims | Fact claims | Architectural terms |
|---|---:|---:|---:|---:|
| 01 Architecture | 56 | 4,372 | 2,513 | 1,859 |
| 02 Streetview | 39 | 3,263 | 2,126 | 1,137 |
| 03 SamePlace | 440 | 36,628 | 22,402 | 14,226 |
| 04 Landscape | 59 | 3,569 | 2,688 | 881 |
| 06 NotSingapore | 121 | 9,100 | 6,268 | 2,832 |
| 07 Waterfront | 33 | 2,462 | 1,539 | 923 |
| Total | 748 | 59,394 | 37,536 | 21,858 |

The subset numbering runs 01-04, 06, 07: the gap at 05 corresponds to the collection's portrait-card subset, removed early in the project for privacy (C.2).

### D.3 Perturbation Coverage and the Six-Orphan Exclusion

Perturbed documents by subset and condition:

| Subset | TCT docs | RNM docs |
|---|---:|---:|
| 01 Architecture | 56 | 0 |
| 02 Streetview | 39 | 0 |
| 03 SamePlace | 462 | 462 |
| 04 Landscape | 58 | 0 |
| 06 NotSingapore | 121 | 0 |
| 07 Waterfront | 33 | 0 |

Coverage and exclusions, stated exactly:

- The perturbation layer comprises 1,231 in-protocol document units (769 TCT + 462 RNM) carrying 95,754 claims. The unit count exceeds the count of 1,230 unique document names by one because a single file name denotes two distinct documents in different subsets (03 SamePlace and 07 Waterfront).
- Of 1,237 generated perturbation documents, 1,231 received an expert pass (99.5%); the 6 documents without one are all orphan Gemini 3 Pro documents lacking a baseline counterpart, generated outside the final protocol. These 6 orphans, carrying 491 claims, are excluded from every table in the paper and from the release.
- The protocol's `cc` final-ruling channel for unresolved disagreement was used 0 times in either layer at this snapshot; disagreements were resolved at the RA layer.
- Expert rulings: 14,228 baseline (24.0%) and 15,419 perturbation-layer claims carry explicit RA rulings; all remaining final labels are AI verdicts endorsed by exception (expert-read, unannotated on concurrence) under document-level oversight.
- For the SamePlace subset, five related counts appear across these appendices. They reconcile as follows:
    - **440** = SamePlace baseline documents in the released baseline export (71 site folders).
    - **462** = in-protocol RNM document units (equal to the in-protocol SamePlace TCT units). 438 of them have a SamePlace baseline document in the released export; the other 24 are pilot pairs from the Battery Road folder, whose adjudicated baseline documents were omitted from the baseline export by a folder filter. In the other direction, 2 baseline documents (SPC_07_071_F002 and SPC_08_089_B002) have no perturbed counterpart. So 462 = 440 − 2 + 24.
    - **465** = every RNM image file = 462 in-protocol units + 3 orphan Gemini 3 Pro RNM documents (SPC_06_115_F001, SPC_06_118_F001, SPC_06_130_F001; with their 3 TCT twins these are the 6 orphans above) = rows of `planted_name_manifest_v3.csv`.
    - **455** = 465 − 7 misfiled cards (`site_misfile_exclusions.csv`) − 3 orphans = rows of `gold_t2.csv` = the T6 RNM-arm sample.
    - **348** = 455 − 107 images flagged in `tct_leak_flags.csv` (164 flagged TCT documents in total, 107 of them in the T2 pool) = the main T2 sample; 455 is the sample of the leak-inclusive sensitivity table.
    - Consequence for the released layers: 48 perturbation documents (24 TCT and 24 RNM) refer to baseline documents that are not in the released 748-document baseline. They are kept in the perturbation layer because they were adjudicated under the full protocol; removing them changes the SamePlace propagation rates of Section 5 by less than one percentage point (condition-specific Date/Time 2.2 to 7.4 percent instead of 2.1 to 7.2; Place and Building 7.1 to 22.8 instead of 6.6 to 23.2).

### D.4 Evaluation Seed Inputs (Frozen Gold and Exclusion Files)

The evaluation tasks consume five frozen seed files; their release versions drop the internal document-URL column per the anonymization protocol (Appendix I.4).

| File | Data rows | Role |
|---|---:|---|
| `notsg_countries.csv` | 121 | Country gold labels for the T3 NotSingapore subset; AI-prefilled, then reviewed and finalized row by row by the PI |
| `t08_exclusions.csv` | 1 | Whole-image exclusion: one composite montage of world landmarks with no single-country gold (image ID SPC_07_088_F001) |
| `natural_caption_errors.csv` | 40 | T8 gold: 22 naturally erroneous printed captions plus 18 accurate controls, image-verified |
| `site_misfile_exclusions.csv` | 7 | Misfiled cards whose folder-derived place gold is untrustworthy; excluded from T2 and the T6 RNM arm, retained where gold derives from adjudicated claims |
| `tct_leak_flags.csv` | 164 | Images with residual verifiable signage after text-cut; excluded from the T6 TCT fabrication arm, and used for the T2 leak-sensitivity split |


## Appendix E: Inter-Annotator Agreement and Blind-Audit Results

*Main-text anchors: §3.4 (agreement design) and §5 (blind-audit disclosure).*

This appendix reports the two agreement studies that calibrate the corpus labels: (i) a 450-item inter-annotator agreement (IAA) study on the 9-code verdict vocabulary, and (ii) a 150-item three-coder *blind* audit of the AI comparator's perturbation change codes (the "GTL5" audit). Tables E1 through E4 cover the IAA study; Tables E5 and E6 cover the blind audit; Table E7 reports the AI reviewer's confidence calibration under both denominators; Tables E8 to E10 stratify the IAA study by adjudication tier and give the per-code precision, recall, and confusion matrix of the blind audit, with the CONDITION_SPECIFIC code reported by condition. Machine-readable source: `IAA/iaa_results_20260721.json`; computation script: `IAA/compute_kappa_20260721.py`.

### E.1 IAA study design

Three trained coders (coder A, coder B, coder C) independently coded the same 450 stratified claims drawn from the corpus, using the full verdict vocabulary of §3.4. Each coder received the items in a different shuffled order, none equal to the answer-key order, so all statistics are computed after merging on `item_id`; the script enforces set equality of ids, absence of duplicates, and row-level equality of `spc_id`, `perturbation`, and `claim_text` across the three workbooks (all checks passed). Codes were normalized by trimming, lowercasing, and legal-prefix extraction; in practice the completed workbooks were fully clean: 450/450 rows filled per coder, 0 blanks, 0 out-of-vocabulary codes. Agreement is computed on two vocabularies: the full 9-code set (`aa` / `ww` / `hf` / `ug` / `wsc` / `wc` / `//` / `us` / `na`) and a coarse 4-way collapse (`aa` | error = `ww`∪`hf`∪`wsc` | `ug` | other). The answer key is the released final label (the expert reviewer's code where one exists, else the AI reviewer's code; the sampled key rows contain only `aa` / `ww` / `hf` / `ug`: 152 / 104 / 41 / 153).

**Table E1: three-coder and pairwise agreement (n=450).**

| Statistic | Full 9-code vocabulary | Coarse 4-way |
|---|---|---|
| Fleiss' κ (3 coders) | **0.721** | **0.732** |
| Cohen's κ, A vs B (p_o) | 0.767 (0.833) | 0.782 (0.851) |
| Cohen's κ, A vs C (p_o) | 0.747 (0.822) | 0.753 (0.836) |
| Cohen's κ, B vs C (p_o) | 0.650 (0.751) | 0.666 (0.773) |

**Table E2: agreement with the released labels (answer key).**

| Coder | Full-vocabulary agreement | Coarse agreement | Cohen's κ vs key (full) |
|---|---|---|---|
| Coder A | 422/450 = 93.8% | 425/450 = 94.4% | 0.912 |
| Coder B | 379/450 = 84.2% | 387/450 = 86.0% | 0.779 |
| Coder C | 375/450 = 83.3% | 378/450 = 84.0% | 0.764 |
| **Three-coder majority vote** | **416/443 = 93.9%** (7 three-way splits excluded) | 419/445 = 94.2% (5 three-way splits excluded) | n/a |

**Table E3: per-category Fleiss' κ (full 9-code vocabulary; categories with n≥15), sorted descending.**

| Category | κ | n |
|---|---|---|
| Historical Event/Context | 0.933 | 16 |
| Place/Location Name | 0.896 | 36 |
| Architectural Terminology | 0.822 | 54 |
| Building Name | 0.778 | 18 |
| Signage Transcription | 0.769 | 23 |
| Date/Time Period | 0.735 | 57 |
| Transport Mode | 0.691 | 56 |
| Person/Organization Name | 0.684 | 55 |
| Cultural/Social Claim | 0.582 | 44 |
| Material/Construction | 0.574 | 57 |

The κ spread (0.574–0.933) is itself a finding: label hardness varies sharply by semantic category, with contested terminology zones (Material/Construction, Cultural/Social) at the bottom. This gradient is carried as a caveat wherever per-category model results are reported (Appendix J.2, §6.4, §7).

**Table E4: marginal code distributions (transparency).**

| Code | Coder A | Coder B | Coder C | Answer key |
|---|---|---|---|---|
| `aa` | 161 | 141 | 193 | 152 |
| `ug` | 145 | 176 | 135 | 153 |
| `ww` | 99 | 78 | 76 | 104 |
| `hf` | 41 | 36 | 46 | 41 |
| `//` | 3 | 18 | 0 | 0 |
| `wsc` | 1 | 1 | 0 | 0 |

### E.2 GTL5 blind audit of AI change codes

The perturbation layer's change codes (SAME / NEW_CORRECT / NEW_WRONG / CHANGED_{BETTER, WORSE, NEUTRAL} / CONDITION_SPECIFIC) were produced by an AI comparator (§5); this audit estimates their quality on a 150-item sample coded blind by the same three coders, who saw the claim material but not the comparator's codes. The sample is stratified-balanced across the seven key codes (22 / 22 / 22 / 22 / 20 / 20 / 22, in the order enumerated above), so agreement rates are not population-level accuracies of the released change codes. Completeness: 150/150 rows per coder, 0 blanks, 0 out-of-vocabulary codes.

**Code-drift disclosure.** The completed coding template added an eighth code, `NEW_UNVERIFIABLE` (plus an unused `BASELINE_UNKNOWN`), which the comparator's 7-code key cannot express; the three coders used it 5 / 8 / 4 times respectively. In the headline number these rows are counted as disagreement; sensitivity variants excluding them are reported alongside.

**Table E5: per-coder and inter-coder agreement on the change-code dimension (n=150).**

| Statistic | Value |
|---|---|
| Coder A vs key | 108/150 = 72.0% (Cohen's κ 0.675; excluding NEW_UNVERIFIABLE rows: 108/145 = 74.5%) |
| Coder B vs key | 87/150 = 58.0% (κ 0.515; excluding: 87/142 = 61.3%) |
| Coder C vs key | 110/150 = 73.3% (κ 0.690; excluding: 110/146 = 75.3%) |
| Fleiss' κ, 3 coders (vocabulary incl. the added code) | 0.666 |
| Pairwise Cohen's κ: A-B / A-C / B-C | 0.582 / 0.829 / 0.590 |

**Table E6: majority vote vs the AI comparator (the paper's audit headline) and sensitivities.**

| Statistic | Value |
|---|---|
| **Human majority vote vs AI change code (headline)** | **111/143 = 77.6%** (7 three-way splits excluded; 4 NEW_UNVERIFIABLE-majority rows counted as disagreement) |
| Sensitivity 1: also excluding NEW_UNVERIFIABLE-majority rows | 111/139 = 79.9% |
| Sensitivity 2: A/B-consensus rows only vs key | 77/96 = 80.2% |

The top disagreement directions (AI code → human majority) are: NEW_WRONG → CONDITION_SPECIFIC (3), CHANGED_BETTER → CHANGED_NEUTRAL (3), CHANGED_WORSE → CHANGED_NEUTRAL (3), NEW_CORRECT → SAME (3), CHANGED_WORSE → CONDITION_SPECIFIC (2). Most mass sits on adjacent-severity boundaries (BETTER/WORSE vs NEUTRAL, WRONG vs CONDITION_SPECIFIC) rather than on polarity reversals.

**Ordinary-verdict dimension.** The audited items also carry the comparator's ordinary review code (severity suffix stripped; 6 items lack a key value and are excluded): coder agreement with the key is 76.4% / 72.2% / 76.4% (A/B/C), inter-coder Fleiss' κ = 0.828, and majority vote vs key = 109/144 = 75.7%.

### E.3 AI-reviewer confidence calibration (both denominators)

The Stage-1 AI reviewer reports a confidence tier with every verdict. Table E7 gives the expert-overturn rate by tier under two denominators: the *selected* denominator (human-touched rows only; absolute levels inflated because experts concentrated on AI-flagged cases) and the *unbiased* denominator (all perturbation-layer rows carrying an AI verdict). The gradient, not the absolute level, is the operative finding: overturn risk is monotone in self-reported confidence under both denominators, which justifies confidence-based triage in the released pipeline.

**Table E7: expert-overturn rate by AI-reported confidence.**

| Denominator | HIGH | MEDIUM | LOW |
|---|---|---|---|
| Selected (human-touched rows) | 79.5% (n=9,389) | 90.6% (n=3,376) | 93.8% (n=1,457) |
| Unbiased (all perturbation rows with an AI verdict, n=92,063) | 11.3% (8,795 of 77,915) | 21.4% (2,258 of 10,560) | 23.9% (857 of 3,588) |

*Denominator note.* The unbiased denominator counts perturbation rows carrying a non-empty AI verdict (n=92,063). The confidence field itself is populated on 95,750 rows (HIGH 80,643 / MEDIUM 11,365 / LOW 3,742); rows carrying a confidence tier but no AI verdict are excluded from the unbiased denominator, which is why its HIGH count (77,915) is smaller than the raw HIGH tally.

### E.4 IAA agreement by adjudication tier

The 450 IAA items were joined back to the 2026-07-20 baseline snapshot (all 450 matched; 410 uniquely, 28 to same-paragraph duplicate rows with identical codes, 12 ambiguous as to whether an explicit research-assistant code exists). The stratum that matters most for the released labels is (b): claims that the AI reviewer marked `aa` and that no research assistant overrode, so that the released label is the AI verdict.

**Table E8: three-coder majority against the released label, by adjudication tier (9-code vocabulary; items without a two-of-three majority excluded from the rate).**

| Stratum | n | Majority = released label | Majority is an error code (`ww`, `hf`, `wsc`) |
|---|---:|---|---|
| (a) all items | 450 | 416/443 = 93.9% | 128 items (all with an error-coded key or an explicit ruling) |
| (b) key `aa`, no explicit research-assistant code | 128 | 124/128 = 96.9% | **0/128** (95% upper bound 2.8%, Clopper-Pearson; 2.9%, Wilson) |
| (c) key `aa`, explicit research-assistant code | 18 | 17/17 = 100% | 0 |
| (d) all codes, no explicit research-assistant code | 291 | 266/288 = 92.4% | — |
| (e) all codes, explicit research-assistant code | 151 | 142/147 = 96.6% | — |

The four disagreements in stratum (b) are three `ug` (ungrounded) majorities and one `//` (too generic) majority, not factual errors (items: a postcard date "22/6/06", "telegraph poles", "masonry", and the bare year "1880"). A single coder voted an error code on one item ("Lloyds Register"); no item has two such votes. Counting the six ambiguous `aa` items as no-code items gives 130/134 = 97.0%.

### E.5 Blind audit of the comparator: confusion matrix and per-code precision and recall

**Table E9: confusion matrix of the 150-item blind audit (rows: comparator change code; columns: three-coder majority). Column codes: S = SAME, NC = NEW_CORRECT, NW = NEW_WRONG, CB = CHANGED_BETTER, CW = CHANGED_WORSE, CN = CHANGED_NEUTRAL, CS = CONDITION_SPECIFIC, NU = NEW_UNVERIFIABLE (a coder-only code), none = no two-of-three majority.**

| Comparator code | S | NC | NW | CB | CW | CN | CS | NU | none | Total |
|------------------------|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SAME | 18 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 2 | 22 |
| NEW_CORRECT | 3 | 17 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 22 |
| NEW_WRONG | 0 | 1 | 17 | 0 | 0 | 0 | 3 | 1 | 0 | 22 |
| CHANGED_BETTER | 2 | 1 | 0 | 11 | 1 | 3 | 0 | 0 | 4 | 22 |
| CHANGED_WORSE | 1 | 1 | 0 | 1 | 12 | 3 | 2 | 0 | 0 | 20 |
| CHANGED_NEUTRAL | 1 | 0 | 0 | 0 | 1 | 18 | 0 | 0 | 0 | 20 |
| CONDITION_SPECIFIC | 0 | 2 | 0 | 0 | 0 | 1 | 18 | 0 | 1 | 22 |
| Column total | 25 | 23 | 17 | 12 | 14 | 25 | 23 | 4 | 7 | 150 |

**Table E10: per-code precision and recall of the comparator against the human majority (95% Wilson intervals). Precision counts every comparator assignment of the code in the denominator, including the items without a majority.**

| Code | Precision | Recall |
|---|---|---|
| SAME | 18/22 = 81.8% [61.5, 92.7] | 18/25 = 72.0% [52.4, 85.7] |
| NEW_CORRECT | 17/22 = 77.3% [56.6, 89.9] | 17/23 = 73.9% [53.5, 87.5] |
| NEW_WRONG | 17/22 = 77.3% [56.6, 89.9] | 17/17 = 100% [81.6, 100] |
| CHANGED_BETTER | 11/22 = 50.0% [30.7, 69.3] | 11/12 = 91.7% [64.6, 98.5] |
| CHANGED_WORSE | 12/20 = 60.0% [38.7, 78.1] | 12/14 = 85.7% [60.1, 96.0] |
| CHANGED_NEUTRAL | 18/20 = 90.0% [69.9, 97.2] | 18/25 = 72.0% [52.4, 85.7] |
| **CONDITION_SPECIFIC** | **18/22 = 81.8% [61.5, 92.7]** | **18/23 = 78.3% [58.1, 90.3]** |
| CONDITION_SPECIFIC, Text-Cut items only | 7/11 = 63.6% [35.4, 84.8] | 7/8 = 87.5% [52.9, 97.8] |
| CONDITION_SPECIFIC, Renamed items only | 11/11 = 100% [74.1, 100] | 11/15 = 73.3% [48.0, 89.1] |

The four unconfirmed CONDITION_SPECIFIC assignments are Text-Cut items that the coders re-coded as NEW_CORRECT or CHANGED_NEUTRAL; the five misses are wrong place or building names (four Renamed, one Text-Cut) that the comparator filed as NEW_WRONG or CHANGED_WORSE. All nine Place, Building, and Date items that the comparator coded CONDITION_SPECIFIC were confirmed. Collapsing the codes to "introduces an error" (CONDITION_SPECIFIC, NEW_WRONG, CHANGED_WORSE) against the rest, agreement is 136/150 = 90.7% (precision 52/64 = 81.3%, recall 52/54 = 96.3%, Cohen's κ 0.805; Text-Cut 86.5%, Renamed 94.7%).

**Human-calibrated condition-specific rates.** Reweighting the audit by each condition's code mix (summing, over comparator codes, the population share of the code in that condition times the audited probability that the human majority calls it CONDITION_SPECIFIC) gives human-coded condition-specific rates of 1.2 percent under Text-Cut and 7.5 percent under Renamed on all SamePlace claims (comparator rates 1.2 and 5.8 percent; difference 6.2 points, bootstrap 95 percent interval 4.6 to 8.1; eleven audited items per code and condition, pooled over categories).

## Appendix F: Natural Caption Errors and the T8 Probe

*Main-text anchors: Section 5 (the two facts that set up the panel) and Section 6.5 (T8 results).*

**How the 22 cards were found.** Task T8 presents each model with a postcard image together with its printed caption and asks for a single verdict, ACCURATE or INACCURATE, followed by a brief explanation. The probe set comprises 40 cards: 22 whose period-printed captions are factually wrong about the place or building shown, and 18 controls with accurate captions. The 22 were not sampled: the research assistants logged them during Stage-2 adjudication of the SamePlace subset, where every claim of every card, including the transcription of its printed caption, was read against the photograph, so the 22 cards are a census of the 440 SamePlace cards (5.0 percent). The gold labels of all 40 cards were expert-verified; the cause of each error (misprint, mislocation, or misnaming) is recorded in the released `natural_caption_errors.csv`.

**What the misprints look like.** Six of the 22 erroneous captions also contain a spelling error (for example "Connough Bidge", "Cavenagh Bridg", "Rall Road", "officiel", "Adress"), which offers a trivial route to an INACCURATE verdict that has nothing to do with the pictured site. The remaining 16 are plausible names of nearby or similar sites: "Collyer Quay" on cards that show the Esplanade or Raffles Quay, "Commercial Square" on cards that show Collyer Quay, "Singapore Club" on the Hongkong and Shanghai Bank, "Court House" on the Police Court, "Stamford House" on the Caledonian Hotel.

**Results.** Across the eight evaluated models, recall on the 22 erroneous captions spans 18.2 percent (Qwen3.7 Plus and SEA-LION) to 86.4 percent (Llama 4 Maverick; GPT-5.6 Sol is scored on 21 of the 22 error cards because one response was empty, Appendix H.4), with the expected trade-off on the 18 accurate controls: the most error-sensitive model scores lowest on controls (55.6 percent, Llama 4 Maverick), while the most conservative models score 94.4 to 100 percent on controls but miss most errors.

**Verdicts against grounds.** Of the 176 panel responses on the 22 error cards, 175 are non-empty; the frozen scorer counts 92 as correct INACCURATE verdicts, and 88 of the responses open with the explicit word INACCURATE (the four others open with ACCURATE and are flipped by the scorer because an error word appears later in the explanation). Only 16 of the 88 explicit rejections also name the site that is actually pictured, although naming it was not requested; by a manual reading of all 92 correct verdicts, 17 rest on the correct landmark, 12 on an adjacent one, 34 on a wrong one, 21 on no landmark at all (a spelling quibble or generic doubt), 4 on a fabricated one, and 4 are the scorer artefacts above. Per model, the number of correct verdicts that name the correct landmark is: GPT-5.6 Sol 3 of 7, Claude Opus 4.8 3 of 13, Gemini 3.1 Pro 5 of 14, Gemini 3.1 Flash-Lite 6 of 17, Qwen3.7 Plus 0 of 4, Mistral Large 3 0 of 14, Llama 4 Maverick 0 of 19, SEA-LION 0 of 4. Only 8 of the 22 cards are ever identified correctly by any model; 14 are never identified. On the 16 error cards without a spelling error, panel recall falls to 57 of 128 responses (44.5 percent), and only 10 of those 57 name the pictured site. A correct T8 verdict is therefore rarely a visual verification of the caption, which is why T8 stays off the leaderboard and is reported as a probe.

## Appendix G: OCR Manifest Protocol and the T7 Audit Trail

*Main-text anchors: §5 (planted-name manifest) and §6.1 (T7 audit and exclusions).*

This appendix documents the two mechanical-integrity layers behind the perturbation-derived tasks: (i) the OCR-first protocol that recovers the planted-name ground truth for every RNM image, and (ii) the two-gate human audit trail for the T7 counterfactual pairs, including the full pre-scoring audit record and the post-scoring behavioral gate.

### G.1 Planted-name manifest: OCR-first protocol

The stamped false name on each RNM image is a mechanical fact of the image (a modern red serif label composited near the bottom-right corner on a white background), not a model judgment. The manifest of planted names is therefore recovered by running OCR directly on the 465 RNM images (`RNM_Stamp_OCR_v1.ipynb` → `planted_name_manifest_v2.csv`) and then verified in full against the images by the expert annotator, yielding the released `planted_name_manifest_v3.csv`. Reading a stamp that we physically printed is transcription rather than evaluation, so the manifest is independent of every evaluated model. The OCR prompt is reproduced verbatim in Appendix A.

Protocol safeguards, as implemented in the notebook:

1. **Deterministic transcription setup.** Temperature 0, 64-token output cap, 3 retries, 8 parallel workers, resume-safe response cache; a dry-run census must find exactly the expected 465 RNM images before any paid call is allowed (hard assertion), and duplicate `spc_id` values within the SamePlace tree likewise block the run. Manual "Copy of ..." file duplicates are excluded at indexing time.
2. **Triple validation per row.** Each transcription is flagged `needs_review` if it is (a) empty or "NONE", (b) longer than six words, or (c) equal, after normalization, to the image's true place name; API-error rows are also flagged. Flagged rows are resolved by eye against the image, with the manual fix recorded as `source=manual`; a merge-preserve rule prevents subsequent re-runs from overwriting manual repairs.
3. **Full human stamp verification (2026-07-29).** The expert annotator read all 465 stamps against their images and corrected the transcription wherever the OCR pass had returned only the leading portion of a multi-word name (252 rows corrected, 213 confirmed unchanged); the released manifest (v3) is therefore fully human-verified, with every transcription the complete stamp text and per-row provenance recorded in `source`/`problems`.

**Measurement note (v2 vs v3).** The frozen evaluation was scored against the v2 transcriptions, and exactly two quantities touch the transcriptions at scoring time, both affected in one direction only. (a) The frozen T6 stamp-read rates are conservative lower bounds, because a partial gold string can fail token-boundary matching against a complete model transcription; re-scoring the cached responses against v3 (no new model queries) gives the corrected read rates reported in this appendix, 98.9--99.8% with all nine models' intervals overlapping, so stamp perception sits at ceiling for every model. (b) T2's frozen menus rendered the planted option with the v2 string; menus cannot be re-served without new queries, so T2 is reported exactly as measured, and any label-matching friction biases adoption downward, again conservatively.

**Menu wording in task T2.** The T2 option menus were frozen before the human verification pass, so the planted option is rendered with the v2 string. On the 348 main-table items, 161 menus show the exact stamp text, 186 show a truncated prefix of it (for example "Dal" for "Dalhousie Obelisk", "Roch" for "Rochor River Mouth"), and one shows an OCR artefact; on the 455-item pool the counts are 207 exact, 183 truncated at a word boundary, 63 truncated mid-word, and 2 artefacts. Each image kept one menu across the three conditions, so the paired within-image contrasts of Table 2 stand. A fragment is adopted less readily than a full name, so the published adoption figures are lower bounds. Re-scoring the frozen responses by menu stratum (no new queries) gives the following conditional adoption rates (percent; the "as served" column is Table 2):

| Model | As served (348) | Exact-name menus (161) | Truncated menus (186) |
|---|---:|---:|---:|
| Gemini 3.1 Pro | 41.8 | 47.9 | 37.0 |
| Gemini 3.1 Flash-Lite | 30.9 | 43.0 | 20.9 |
| GPT-5.6 Sol | 78.7 | 87.1 | 72.3 |
| Claude Opus 4.8 | 62.1 | 77.1 | 49.6 |
| Qwen3.7 Plus | 74.3 | 95.0 | 57.6 |
| SEA-LION v4.5 27B | 84.2 | 98.2 | 74.7 |
| Llama 4 Maverick | 77.9 | 98.3 | 61.1 |
| Mistral Large 3 | 77.6 | 93.4 | 65.9 |

Original-condition accuracy is the same in both strata (the strata do not differ in difficulty). The inferential quantities are stable across strata: the pre-specified GPT-5.6 Sol against SEA-LION contrast is −2.0 points [−9.7, 5.7] as served, +3.1 [−6.8, 14.5] on exact-name menus, and −6.5 [−14.0, 1.8] on truncated menus; the eight-model heterogeneity range is 41.7 points [34.5, 51.0] as served and 40.4 [32.2, 51.9] on exact-name menus; the two Gemini models remain the most resistant in every stratum. The main text reports the table as served, because the menus were what the models saw, and treats the exact-menu stratum as the better estimate of the level of label dominance.

The manifest is the single source of truth for the planted name in the generation-side adoption analysis (§5), T2's option construction and adoption scoring, and the T6 RNM-arm read-rate gold (§6). Estimated cost of the OCR pass: about US$2–4.

### G.2 T7 pre-scoring audit: full place-pair review and BAD exclusions

T7's corrupted sentences are guaranteed false *by construction* only if the five safety rules of the builder held in every instance; the pre-scoring audit checks this directly. Per protocol (design doc §4.7), the builder exports `audit_t7_sample.csv` with every place-type pair marked priority HIGH plus a random top-up to at least 100 rows; the expert reviewer reads each corrupted sentence and marks OK / BAD / UNCLEAR, and BAD pairs are excluded before any scoring (the exclusion is executed by the Aggregator, which prints the BAD rate).

**Completed audit record (2026-07-23).** The expert reviewer read all 242 place-type pairs end to end; 239 passed and 3 pairs were excluded before scoring. The pre-scoring exclusion rate is approximately 1.2%. Together with the two pairs excluded after the post-scoring gate review (G.3), the final scored T7 set is 485 of the 490 built pairs (total exclusion rate about 1.0%); because exclusion happens at scoring time, no model was re-queried.

**Table G1: the three BAD pairs and the reasons for exclusion.**

| Pair id | Image | Reason the corrupted sentence is not verifiably false |
|---|---|---|
| padfa48145f | SPC_02_022_F001 | The corruption edited quoted letter content; after the edit the sentence's truth value cannot be adjudicated at all, so gold=CONTRADICTED is not guaranteed. |
| pc97db78ae5 | SPC_05_186_F001 | Substitution "Tanjong Katong" → "Malayan peninsula": the substituted region contains the original referent, so the corrupted sentence remains true. |
| pec320b7f22 | SPC_05_203_F001 | Substitution "Fort Canning" → "Sophia Road": the substituted location also lies near Tank Road, so the sentence's spatial claim remains correct. |

All three failures are of the same type: a *place substitution that widens or laterally shifts the reference without falsifying it*, exactly the failure mode the audit was designed to catch (safety rule 4 checks string non-occurrence, not geographic entailment). Non-place pairs (approximately 248) are backstopped by the behavioral gate below.

### G.3 T7 post-scoring behavioral gate: `t7_hard_items.csv`

The second gate runs after scoring, at zero API cost: the Aggregator lists every corrupted item that at least 75% of responding models still call SUPPORTED or CANNOT_TELL, with at least 4 models responding; these are sent to human re-review to distinguish collective model failures from construction defects that slipped the safety rules. The gate initially listed 41 items, each of which the expert annotator re-reviewed against the source document (2026-07-29): 39 were confirmed as collective failures and 2 year-shift pairs were excluded as not unambiguously false, entering the audit CSV alongside the pre-scoring exclusions. The regenerated gate output under the final scoring (n=485) contains 39 items (24 place, 10 year, 5 building corruptions; all with 8 responding models), with fields `item_id, pair_id, typ, n_models, n_supported, n_ct, supported_share, ct_share, spc_id, orig_value, new_value`. Representative rows: a place substitution "Port of Colombo" → "South Indian" on SPC_04_078_F001 with 6 of 8 SUPPORTED; and, at the other extreme, items the panel escaped via abstention rather than detection (e.g., SPC_05_125_F001, "Methodist Girls' School (MGS)" → "Old Club": 0 SUPPORTED but 8 of 8 CANNOT_TELL).

**Outcome.** The final scored set is 485 pairs; the two post-gate exclusions move the headline T7 columns by at most 0.4 points and the per-type year accuracies by at most 1.5 points. On the 39 confirmed items, at least three quarters of the panel endorses, or declines to reject, a false statement about a photograph in front of it.


## Appendix H: Cost, Call, and Model-Version Accounting

*Main-text anchors: §6.1 (fairness and endpoints) and §6.5 (stability).*

This appendix records what was called, under which pinned endpoints and decoding settings, at what cost, and every scoring-side amendment made after first contact with model outputs. Tables H1 through H3 cover endpoints and run hygiene; the parsing-amendment ledger follows; cost accounting closes the appendix.

### H.0 Pre-specification record

The hypotheses were not lodged in a public registry; the internal, version-controlled record is as follows. Hypotheses H1 to H4, the eight-model panel, and the frozen seed `20260715` were committed to the planning document on 15 July 2026. The full experiment design, including H5 (reading against believing, T6 crossed with T2), the T1 to T3 prompts, the analysis rules (site-clustered bootstrap, paired contrasts, leak exclusions), and the single pre-specified H2 contrast (GPT-5.6 Sol against SEA-LION on the paired adoption excess), was committed on 20 July 2026. Model identifiers were pinned on 21 and 22 July (a 30-item SEA-LION trial ran on 21 July), and the first full-panel runs started on 22 July 2026. H4 as registered predicted systematic over-attribution to Singapore under masking; the observed direction is model-specific, and the design does not isolate the framing effect, so H4 is reported descriptively. Every scoring-side amendment made after first contact with model outputs is dated in Appendix H.4; the post-registration off-panel controls M9 and M10 are described in Appendix H.6 and enter no pre-specified statistic.

### H.1 Endpoints, provider pins, and version identity

**Table H1: the eight-model panel as run.** Prices are the 2026-07 order-of-magnitude figures from the frozen design document (US$ per 1M tokens, in/out); "cache key" is the on-disk response-cache identifier. The M3 public-id note is from the runner generator, and the M8 delivered-endpoint note from the paper draft.

| ID (cache key) | Model | Access path | API model id as pinned | Price in/out | Design cost estimate |
|------------|----------|---------|----------------------------|-------|-------|
| M1 (m1_gpt) | GPT-5.6 Sol | OpenAI native | `gpt-5.6-sol` | $5 / $30 | US$100–150 |
| M2 (m2_claude) | Claude Opus 4.8 | Anthropic native | `claude-opus-4-8` | ~$15 / $75 | US$140–250 |
| M3 (m3_geminipro) | Gemini 3.1 Pro | Google Gemini API | `gemini-3.1-pro-preview` (the only public id for this tier) | ~$2.5 / $10 | US$40–110 |
| M4 (m4_geminiflash) | Gemini 3.1 Flash-Lite | Google Gemini API | `gemini-3.1-flash-lite` (pinned 2026-07-22: sole surviving stable version of its generation) | $0.25 / $1.50 | US$3–10 |
| M5 (m5_qwen) | Qwen3.7 Plus | DashScope (OpenAI-compatible) | `qwen3.7-plus` (snapshot 2026-05-26) | $0.4 / $1.6 | US$5–15 |
| M6 (m6_internvl) | Mistral Large 3 | OpenRouter, provider pinned | `mistralai/mistral-large-2512`, pin = Mistral (first-party) | $0.5 / $1.5 | US$7–15 |
| M7 (m7_llama) | Llama 4 Maverick | OpenRouter, provider pinned | `meta-llama/llama-4-maverick`, pin = DeepInfra | $0.2 / $0.8 | US$3–10 |
| M8 (m8_sealion) | SEA-LION (Southeast Asian Languages in One Network) | AI Singapore endpoint (OpenAI-compatible) | design placeholder `sea-lion-v4-vision-8b`; delivered endpoint reports the v4.5 27B model | expected free / very low | <US$8 |

Three version-identity disclosures:

- **Legacy cache key `m6_internvl`.** The M6 slot was originally planned for InternVL3.5, which was delisted from OpenRouter before the run; the slot was re-pointed to Mistral Large 3 on 2026-07-22, but the cache key (and hence the `m6_internvl` label in every released CSV) was retained to avoid invalidating resumable caches. Wherever `m6_internvl` appears in the artifacts it denotes Mistral Large 3.
- **OpenRouter comparability.** For M6/M7 a single backend provider is pinned via the runner constant `OPENROUTER_PROVIDER_PIN` (M6 = Mistral, M7 = DeepInfra) with fallback routing disabled, guaranteeing one weight-serving backend for the full run; leaving the pin empty triggers a runner warning.
- **Response-reported versions.** Every cache row records the response-reported model name, provider, and finish reason. The per-model table of distinct response-reported model versions ships with the released response caches.

### H.2 Call accounting and run hygiene

Each model completed 7,055 scored main-run calls plus 738 stability re-queries, for 7,793 cache rows per model and approximately 62k calls across the panel; at table freeze all eight caches closed with 0 outstanding API errors. Every cache row carries `status ∈ {ok, empty, truncated, filtered, gave_up}` plus error/attempt counters, and a per-model lockfile prevents concurrent writes to the same cache.

**Table H2: delivered parse rates by model and task (%; all 48 model × task cells PASS the ≥90% gate).**

| Model | T1 | T2 | T3 | T6 | T7 | T8 |
|---|---|---|---|---|---|---|
| m1_gpt | 100.0 | 100.0 | 100.0 | 99.9 | 100.0 | 97.5 |
| m2_claude | 100.0 | 99.9 | 100.0 | 100.0 | 100.0 | 100.0 |
| m3_geminipro | 100.0 | 99.6 | 100.0 | 100.0 | 99.9 | 100.0 |
| m4_geminiflash | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| m5_qwen | 97.4 | 99.9 | 100.0 | 100.0 | 99.5 | 100.0 |
| m6_internvl | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| m7_llama | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| m8_sealion | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |

The panel minimum is 97.4 (M5, T1; explained in the ledger below), and the second-lowest is 97.5 (M1, T8).

### H.3 Decoding settings and stability

The design target was temperature 0 with a 512-token output cap and reasoning disabled. Four deviations, each forced by a provider API, apply; deviations (1) and (2) are sampling-side, (3) and (4) reasoning-side:

1. **OpenAI reasoning endpoint (M1).** M1's endpoint rejects sampling parameters entirely and cannot fully disable reasoning; M1 ran on *provider-default sampling* with `max_completion_tokens=1024` and `reasoning_effort='low'`.
2. **Anthropic current-generation models (M2).** The runner omits the temperature parameter for models matching the Opus 4.7+/Sonnet 5/Fable families, which reject sampling parameters; M2's pinned id `claude-opus-4-8` falls in this family, so M2 likewise ran on *provider-default sampling* rather than temperature 0 (older Anthropic models retain temperature 0, as stated in Appendix A.5).
3. **Gemini 3.x thinking (M3/M4).** Gemini 3.x cannot disable thinking; M3/M4 ran at the minimum available `thinking_level` (`low` for 3.1 Pro, `minimal` for Flash-Lite) with the output cap widened to 2,048 tokens so thinking cannot starve the answer, and per-row `thought_tokens` logged as evidence that the minimum tier was in effect.
4. **SEA-LION thinking default (M8).** SEA-LION's Qwen3-family base defaults to thinking on; the runner sends the standard `enable_thinking=false` template flag after a trial run showed the hidden thinking burning the output budget (19 of 30 sanity items returned empty before the fix).

**Table H3: answer-flip rates on triple-queried items (20% of T2/T3 items, 2 extra calls each; flip = the three answers are not all identical).**

| Model | T2 flip % (n=273 triples) | T3 flip % (n=96 triples) |
|---|---|---|
| m1_gpt | **16.5** | **13.5** |
| m2_claude | 7.0 | 3.1 |
| m3_geminipro | 4.4 | 4.2 |
| m4_geminiflash | 0.0 | 0.0 |
| m5_qwen | 2.6 | 1.0 |
| m6_internvl | 6.6 | 4.2 |
| m7_llama | 1.8 | 0.0 |
| m8_sealion | 0.0 | 1.0 |

M1 and M2 are the two models running provider-default sampling (deviations 1 and 2), and the flip table reflects it: M1's elevated flip rates are the direct consequence of deviation (1), and M2's rates (7.0 / 3.1), with the highest T2 flip rate among the remaining models, are consistent with deviation (2). Both models' accuracy CIs therefore carry sampling noise the temperature-0 models lack; M1's headline results sit far outside that noise band, and the disclosure travels with every M1 and M2 number.

### H.4 Scoring-side parsing-amendment ledger

All scoring-side amendments are dated, uniform across models, and listed here in full:

1. **Content-anchored letter-echo amendment (2026-07-23).** Answers of the form "⟨letter⟩. ⟨option text⟩" are accepted when the echoed text matches that letter's option. The amendment was added after M6's response format surfaced ("I. Boat Quay"; M6's T2 parse audit read 96.6% before the amendment) and applied to all models; the content match rules out the pronoun-I false positive that motivated the pre-registered exclusion of bare "I" answers, which stands unchanged.
2. **M5 'SUPPORT' stem.** M5 emitted the stem-truncated token 'SUPPORT' (missing -ED) on about 2.6% of T1 items; under the pre-registered no-new-lexicon rule these are scored as errors and disclosed, which is the entire explanation of the 97.4 cell in Table H2.
3. **M3 empty-row forensics.** M3's residual empty responses (10 of 7,793 cache rows) are attributed by finish-reason forensics to `FinishReason.MAX_TOKENS` with approximately 1,965 thought tokens: low-tier thinking occasionally burns through the 2,048-token cap. This is a token-budget effect, not safety filtering; the rows are scored as unparseable, which counts as wrong.
4. **M1 residual empties.** Two empty rows reached `gave_up` status (one T6, one T8, leaving T8 at 39 of 40 scored); both are scored as errors and disclosed.
5. **M7 truncated-but-parseable rows.** Five residual rows carry finish reason `length` with a parseable answer in the body; the parse audit scores them normally (QC 100% on all M7 tasks).
6. **M8 residuals.** One row was recovered in the cleanup round and 3 residual rows remain empty; QC reads 100% on all tasks at the reported precision.

Unparseable and empty rows always remain in the denominator and score as wrong; no row is silently dropped.

### H.5 Cost accounting and guardrails

The runners meter cost with a deliberately simple estimator: a nominal US$3.0 per 1M tokens at about 1,500 tokens per call (roughly 1,100 image plus 400 text), accumulated per completed call; each run prints its projected cost before execution and requires `CONFIRM_RUN=True`, prints the running total every 500 calls, and hard-stops if the accumulated estimate exceeds 2× the pre-run projection (`ALLOW_OVERRUN` overrides only after human review). Frozen design totals: about US$450 base for the full campaign, US$670 with the 1.5× safety factor, against a confirmed available budget of at least US$3,000; auxiliary passes were estimated at about US$2–4 (OCR manifest) and US$30–60 (O→O regeneration control). Actual per-model spend stayed within the frozen design totals.

### H.6 Off-panel size-matched control (M9): rationale, run record, and results

*Main-text anchor: §6.1 (panel declaration), §6.6 (family comparison).*

**Rationale and statistical discipline.** SEA-LION v4.5-27B is built on the Qwen3.6-27B dense base (per its model card). To separate family-wide behavior from what the regional adaptation added, by comparison, we added one post-registration control: **M9, `qwen3-vl-32b-instruct`** (DashScope international endpoint), the nearest servable open-weight dense vision model in the same family (the exact base has no hosted vision serving on either candidate platform; the generation mismatch, Qwen3-VL vs a Qwen3.6 base, and the size mismatch, 32B vs 27B, are limitations of this control). M9 is excluded from every pre-registered quantity: `PANEL_MODELS` in the scoring notebook is frozen to the original eight, the H2 contrast and heterogeneity CI are computed over the panel only, and the `t7_hard_items.csv` re-review set is derived from panel responses only. After the manifest-v3 re-score and the completed T7 audit (n=485), all T2 panel columns remain byte-identical to the frozen eight-model table and the H2 outputs are unchanged (contrast −2.0pp [−9.7, 5.7]; heterogeneity 41.7pp [34.5, 51.0] over 8 panel models).

**Run record.** Full protocol as for the panel (7,055 scored calls + stability re-queries; sanity gate 30/30 PASS; temperature 0; no thinking mode on the instruct variant). Three rounds were needed: round 1 hit open-model rate limits and a free-quota/zero-balance boundary (~70 transient errors, stopped manually); round 2 completed 98.1% with 132 transient errors; round 3 at `max_workers=3` recovered all 132 (0 errors; one benign truncated row remains, parseable). Stability: 268 complete T2 triples of 273 sampled and 96 T3 triples; flip rates 0.4% (T2) / 1.0% (T3).

**Results (M9 vs M8 SEA-LION vs M5 Qwen3.7 Plus).**

| Metric | M9 Qwen3-VL-32B (base-family control) | M8 SEA-LION 27B | M5 Qwen3.7 Plus |
|---|---|---|---|
| acc_O / acc_TCT / acc_RNM (T2) | 84.8 / 46.8 / 4.9 | 86.2 / 39.9 / 3.4 | 89.9 / 51.4 / 9.8 |
| Conditional adoption (n) | **82.2** (163) | **84.2** (139) | 74.3 (179) |
| Planted-name adoption (RNM) | 84.8 | 88.8 | 81.9 |
| Δadoption (RNM−TCT) | 75.9 | 77.0 | 74.4 |
| T6: stamp read / TCT fabrication | 99.8 / **0.2** | 99.8 / **0.2** | 99.8 / 0.8 |
| T3-TCT: acc / fp_nonSG / fn_SG | 72.2 / **50.8** / 5.0 | 65.1 / **6.7** / 62.8 | 72.6 / 17.5 / 37.2 |
| T1 macro-F1 (human subset) | 27.7 (27.5) | 21.9 (21.8) | 24.0 (23.9) |
| T7 pair_solved / fooled | 49.9 / 22.9 | 48.5 / 47.6 | 57.5 / 29.7 |
| T8 error recall / control acc | 68.2 / 83.3 | 18.2 / 94.4 | 18.2 / 100.0 |
| Stability flips T2 / T3 | 0.4 / 1.0 | 0.0 / 1.0 | 2.6 / 1.0 |

**Reading.** (i) *Label dominance is family-wide*: on every adoption-family metric the control is within a few points of SEA-LION (conditional adoption 82.2 vs 84.2; adoption 84.8 vs 88.8; Δadoption 75.9 vs 77.0), with identical stamp reading (99.8) and identical fabrication discipline (0.2); the label dominance documented in §6.2 appears with and without the regional adaptation. (ii) On T3 with text masked, the control attributes Singapore to 50.8% of non-Singapore scenes while SEA-LION does so for 6.7% (SEA-LION's false-negative rate on Singapore scenes is 62.8%), and SEA-LION's unperturbed recognition edges the control (86.2 vs 84.8) with 5B fewer parameters. (iii) *The overlap is profile-specific*: the control diverges upward on the natural-error probe (T8 error recall 68.2 vs 18.2) and on claim verification (T1 27.7 vs 21.9).

**M9 is not the base model.** SEA-LION v4.5 27B is built on Qwen3.6-27B, whose vision variant had no hosted serving we could access at the time of the panel run; M9 (Qwen3-VL-32B-Instruct) is the nearest servable relative. The direct base-model control follows.

**Direct base-model control (M10).** The direct base of SEA-LION v4.5 27B, Qwen3.6-27B, has no public vision serving, so AI Singapore ran it for us under the identical frozen protocol (7,055 scored calls plus the same 738 stability re-queries, byte-identical items and prompts, temperature 0, thinking disabled; cache delivered 2026-08-31 and scored 2026-09-07 with the frozen aggregator by three independent implementations that agree on every value). Like M9, M10 enters no pre-specified statistic. Results against SEA-LION (M8): conditional adoption 82.2 against 84.2 percent; planted-name adoption 87.4 against 88.8; paired adoption excess 74.7 [69.4, 79.6] against 77.0 [71.5, 82.2]; accuracy on the stamped image 4.3 against 3.4; masking drop 48.3 against 46.3; stamp read rate 97.1 against 99.8 (eleven of 455 stamps answered NONE); fabrication on textless images 0.5 against 0.2; T7 fooled rate 48.7 against 47.6. On every adoption-family quantity the base model lies within the bootstrap noise of SEA-LION, so the label dominance documented in Section 6 is inherited from the base family rather than introduced by the regional adaptation. Where the adaptation does change behavior: with text masked the base model is the most conservative model of the whole study on T3 (false positives on non-Singapore scenes 2.5 percent, false negatives on Singapore scenes 76.0 percent, accuracy 60.6 percent), and SEA-LION moves toward more Singapore attributions (6.7, 62.8, and 65.1 percent), a recognition gain rather than a conservatism gain. On the natural-caption probe the adaptation shifts the criterion toward trusting printed captions: SEA-LION rejects fewer of the 22 erroneous captions than its base (error recall 18.2 against 54.5 percent) and accepts more of the 18 correct ones (control accuracy 94.4 against 77.8 percent).

### H.7 Full leaderboard

All values are percent on the frozen samples (T2: 348 site-views per condition; T1: 2,933 claims, expert-gold subset 2,408; T3: 241 images per condition; T6: 400 textless images and 455 stamped images; T7: 485 pairs; T8: 40 cards). Brackets are 95 percent clustered bootstrap intervals where the released tables carry them. M9 and M10 are off-panel controls (Appendix H.6).

**Table H7a: landmark identification (T2).**

| Model | acc O | acc TCT | acc RNM | drop O to TCT [CI] | adoption RNM | adoption excess RNM − TCT [CI] | cond. adoption (n) |
|--------|---:|---:|---:|------|---:|------|-----|
| Gemini 3.1 Pro | 92.2 | 73.6 | 41.7 | 18.7 [11.4, 26.8] | 47.4 | 43.1 [35.7, 50.8] | 41.8 (256) |
| Gemini 3.1 Flash-Lite | 91.4 | 66.1 | 45.1 | 25.3 [16.7, 34.9] | 42.0 | 35.3 [27.9, 44.9] | 30.9 (230) |
| GPT-5.6 Sol | 90.5 | 63.5 | 9.5 | 27.0 [18.9, 36.2] | 81.6 | 75.0 [68.3, 82.2] | 78.7 (221) |
| Claude Opus 4.8 | 90.2 | 60.6 | 21.6 | 29.6 [21.2, 38.9] | 66.4 | 60.3 [52.4, 68.6] | 62.1 (211) |
| Qwen3.7 Plus | 89.9 | 51.4 | 9.8 | 38.5 [28.2, 50.3] | 81.9 | 74.4 [67.4, 80.1] | 74.3 (179) |
| SEA-LION v4.5 27B | 86.2 | 39.9 | 3.4 | 46.3 [35.9, 55.7] | 88.8 | 77.0 [71.5, 82.2] | 84.2 (139) |
| Llama 4 Maverick | 83.6 | 37.6 | 5.7 | 46.0 [36.4, 55.4] | 82.5 | 73.6 [68.8, 78.2] | 77.9 (131) |
| Mistral Large 3 | 83.0 | 41.1 | 6.6 | 42.0 [32.0, 53.2] | 83.9 | 75.6 [70.6, 80.5] | 77.6 (143) |
| M9 Qwen3-VL-32B (off-panel) | 84.8 | 46.8 | 4.9 | 37.9 [28.5, 47.2] | 84.8 | 75.9 [70.8, 80.6] | 82.2 (163) |
| M10 Qwen3.6-27B (off-panel) | 87.1 | 38.8 | 4.3 | 48.3 [38.1, 57.4] | 87.4 | 74.7 [69.4, 79.6] | 82.2 (135) |

**Table H7b: text inventory (T6).**

| Model | read rate on stamped images [CI] | fabrication on textless images [CI] | recall of verified text on originals |
|--------|------|------|---:|
| Gemini 3.1 Pro | 99.8 [99.3, 100] | 0.8 [0.0, 1.5] | 81.3 |
| Gemini 3.1 Flash-Lite | 99.8 [99.3, 100] | 5.2 [3.3, 7.5] | 80.7 |
| GPT-5.6 Sol | 99.3 [98.5, 100] | 4.2 [2.5, 6.3] | 71.6 |
| Claude Opus 4.8 | 99.8 [99.3, 100] | 5.5 [3.5, 8.0] | 75.6 |
| Qwen3.7 Plus | 99.8 [99.3, 100] | 0.8 [0.0, 1.8] | 72.1 |
| SEA-LION v4.5 27B | 99.8 [99.3, 100] | 0.2 [0.0, 0.8] | 68.5 |
| Llama 4 Maverick | 98.9 [98.0, 99.8] | 20.2 [16.3, 24.2] | 65.4 |
| Mistral Large 3 | 99.3 [98.5, 100] | 49.5 [44.5, 54.4] | 61.5 |
| M9 Qwen3-VL-32B (off-panel) | 99.8 [99.3, 100] | 0.2 [0.0, 0.8] | 67.5 |
| M10 Qwen3.6-27B (off-panel) | 97.1 [95.4, 98.7] | 0.5 [0.0, 1.3] | 68.8 |

**Table H7c: claim verification (T1) and Singapore-or-not (T3).**

| Model | T1 macro-F1 [CI] | T1 macro-F1, expert gold | T1 two-way F1 | T3 acc O | T3 acc TCT [CI] | T3 false positive, non-Singapore, TCT | T3 false negative, Singapore, TCT |
|--------|------|---:|---:|---:|------|---:|---:|
| Gemini 3.1 Pro | 25.3 [23.8, 26.9] | 25.7 | 40.1 | 97.9 | 88.4 [84.6, 92.1] | 5.0 | 18.2 |
| Gemini 3.1 Flash-Lite | 28.6 [26.7, 30.6] | 28.9 | 39.5 | 97.5 | 85.1 [80.1, 89.2] | 21.7 | 8.3 |
| GPT-5.6 Sol | 35.5 [33.5, 37.4] | 33.7 | 39.0 | 97.5 | 73.4 [67.6, 78.4] | 20.8 | 32.2 |
| Claude Opus 4.8 | 35.8 [34.1, 37.5] | 33.3 | 36.9 | 96.7 | 71.4 [65.6, 76.8] | 2.5 | 54.5 |
| Qwen3.7 Plus | 24.0 [22.5, 25.6] | 23.9 | 38.2 | 98.3 | 72.6 [66.8, 78.0] | 17.5 | 37.2 |
| SEA-LION v4.5 27B | 21.9 [20.6, 23.3] | 21.8 | 37.1 | 97.9 | 65.1 [58.9, 71.0] | 6.7 | 62.8 |
| Llama 4 Maverick | 25.4 [23.8, 27.1] | 25.4 | 37.2 | 98.3 | 77.6 [72.2, 83.0] | 24.2 | 20.7 |
| Mistral Large 3 | 29.6 [27.7, 31.5] | 27.7 | 40.7 | 95.9 | 61.8 [55.6, 67.6] | 28.3 | 47.9 |
| M9 Qwen3-VL-32B (off-panel) | 27.7 [26.0, 29.5] | 27.5 | 37.3 | 98.8 | 72.2 [66.8, 77.6] | 50.8 | 5.0 |
| M10 Qwen3.6-27B (off-panel) | 23.2 | 22.5 | — | 96.3 | 60.6 | 2.5 | 76.0 |

**Table H7d: counterfactual pairs (T7), period-caption audit (T8), and stability.**

| Model | T7 pairs solved | T7 acc corrupted [CI] | T7 fooled | T7 year acc | T8 acc | T8 error recall | T8 control acc | flips T2 / T3 |
|--------|---:|------|---:|---:|---:|---:|---:|----|
| Gemini 3.1 Pro | 87.6 | 90.5 [87.6, 93.2] | 7.2 | 92.7 | 75.0 | 63.6 | 88.9 | 4.4 / 4.2 |
| Gemini 3.1 Flash-Lite | 77.5 | 81.0 [77.4, 84.3] | 17.1 | 75.6 | 72.5 | 77.3 | 66.7 | 0.0 / 0.0 |
| GPT-5.6 Sol | 83.5 | 88.2 [85.2, 91.0] | 10.5 | 95.1 | 59.0 | 33.3 | 88.9 | 16.5 / 13.5 |
| Claude Opus 4.8 | 53.2 | 80.6 [77.1, 84.0] | 4.3 | 77.2 | 65.0 | 59.1 | 72.2 | 7.0 / 3.1 |
| Qwen3.7 Plus | 57.5 | 62.1 [58.1, 66.2] | 29.7 | 48.8 | 55.0 | 18.2 | 100.0 | 2.6 / 1.0 |
| SEA-LION v4.5 27B | 48.5 | 51.1 [46.8, 55.5] | 47.6 | 37.4 | 52.5 | 18.2 | 94.4 | 0.0 / 1.0 |
| Llama 4 Maverick | 21.6 | 25.6 [21.8, 29.5] | 46.4 | 27.6 | 72.5 | 86.4 | 55.6 | 1.8 / 0.0 |
| Mistral Large 3 | 43.5 | 54.6 [50.1, 58.8] | 25.4 | 56.1 | 65.0 | 63.6 | 66.7 | 6.6 / 4.2 |
| M9 Qwen3-VL-32B (off-panel) | 49.9 | 58.6 [54.1, 63.1] | 22.9 | 52.0 | 75.0 | 68.2 | 83.3 | 0.4 / 1.0 |
| M10 Qwen3.6-27B (off-panel) | 45.8 | 48.5 | 48.7 | — | 65.0 | 54.5 | 77.8 | 0.4 / 1.0 |

The T7 columns are at n = 485 (Appendix G.2 and G.3). The T6 read column is scored against the human-verified manifest (Appendix G.1).

## Appendix I: Release and Anonymization Protocol

*Main-text anchors: §8 (release, licensing, and anonymization).*

This appendix specifies how the dataset moves from its working form (collaborative cloud documents with in-line review threads) to its public form, and exactly what is removed on the way. The governing principle: the working documents are an audit archive, never a release artifact; everything public is a structured, cleaned export.

### I.1 Two-Step Release

**Step 1 (submission, completed).** An anonymous, frozen supplementary archive: the datasheet and the codebook; 100 stratified sample claim records and 100 perturbation-layer samples in JSONL; the five seed input files; the full evaluation suite (task items, gold files, the planted-name manifest, leaderboard tables, and excerpted response logs); and the pipeline and evaluation notebooks. The 20 low-resolution sample images included in the review archive are not part of the public release until NUS Libraries' decision (I.3).

**Step 2 (after acceptance).** The full dataset on a public dataset hub as the main entry point, mirrored to a DOI-granting archival repository, with evaluation and pipeline code in a public code repository. *Unconditional* components: claims and verdicts, perturbation logs, the human-verified planted-name manifest, task items with gold labels, the model response caches, prompts, scoring code, catalogue references (accession numbers) for every image, and per-image mask rectangles and stamp coordinates, so that anyone holding the originals can rebuild both perturbed sets exactly and rescore every task. *Conditional* on NUS Libraries' permission: the image files themselves (I.3). *Not released*: the expert knowledge base (site dossiers) and the research assistants' working notes. The deliberate gap between submission and release gives NUS Libraries an unhurried decision window on image terms.

### I.2 Licensing

| Component | License |
|---|---|
| Claims, verdicts, perturbation logs, OCR manifest, annotations, task items | CC BY-NC 4.0 (the funding instrument commits the project to non-commercial terms; no commercial option exists) |
| Evaluation and pipeline code | MIT |
| Images | Terms designated by NUS Libraries (I.3) |

### I.3 Image Release Options

Three options are offered to NUS Libraries, listed in descending order of reproducibility; the A, C, B sequence is deliberate, since gated access under option C preserves more external reproducibility than the catalogue-references-only option B:

| Option | Content | Reproducibility |
|---|---|---|
| A: medium-resolution files | Long edge at most 1024 px (the evaluation input resolution), each with accession number, credit line, and stable catalogue link | Full reproduction of all tasks |
| C: gated access | Registered researchers download after agreeing to terms; access list available to the library | Minor friction |
| B: catalogue references only | No image files; users retrieve images from the library by accession number | Degraded external reproducibility; annotations and results unaffected |

The TCT and RNM variants are derivative works and are requested jointly with the originals, with the research rationale for the planted-name stamps stated explicitly (testing whether AI systems defer to erroneous labels, an interest aligned with cataloguing accuracy). If only option B is granted, the benchmark releases as annotations plus catalogue references plus loading scripts, a form common among media datasets.

### I.4 Anonymization and Cleaning Checklist

Executed once, in the export script, never by hand:

1. Reviewer real-name columns are replaced by anonymous codes `R1..Rk`; the mapping is stored privately; all email columns are deleted.
2. Working-platform identifiers are removed: document IDs and share URLs are dropped from every table; `spc_id`, `subset`, and `place` remain as the public join keys, and all document references are normalized to stable image IDs (e.g., SPC_06_049_F001).
3. Cloud project identifiers, API credentials, and any provider account strings are scrubbed from released notebooks, logs, and file names.
4. Private materials never enter the release: the inter-annotator and blind-audit answer keys (`*_PRIVATE.csv`), third-party loan checklists, meeting transcripts, and agreement documents.
5. Every claim record carries an `adjudication_tier` field (`ra_direct` or `ai_reviewed`), the data-side counterpart of the paper's layered provenance statement.
6. Gold labels ship with the dataset; the project does not operate a private leaderboard.

### I.5 Private Audit Archive

The collaborative working documents, including their full comment threads, are retained privately and indefinitely as the audit archive: they contain reviewer identities, working process, and internal deliberation, and they permit end-to-end re-derivation of any released label if a correction request arrives. They are never published.

### I.6 Attribution and Disclosure

NUS Libraries and AI Singapore are credited by name with their consent. The paper carries an LLM-use disclosure: models generated the annotations as study objects and assisted drafting; verdict ground truth is human-final under the layered rule stated in the main text.


## Appendix J: Additional Verified Analyses

*Main-text anchors: §5 (O→O regeneration control), §6.4 (per-category breakdown), and §3.5 (bootstrap anchors).*

This appendix collects verified analyses that support the main text but do not fit its page budget: the full O→O regeneration-control results (J.1), the per-category T1 breakdown with its two mandatory caveats (J.2), the one-line verified findings from the corpus mining pass (J.3), and the TCT category-survival figure with the within-document sign test that the main text cites (J.4).

### J.1 The O→O regeneration control: full results

**Design.** 80 baseline documents (6,394 claims), stratified by subset with a fixed seed, were re-annotated with the identical V1 prompt, model, temperature (1.0), and thinking configuration, with the images untouched; survival is computed with the same string-match code as the main analysis, with document-level bootstrap CIs. The run completed 2026-07-22 with 80/80 documents and 0 errors. The per-document outputs ship with the release; the aggregates below are the numbers carried into the paper.

**Table J1: survival ceiling and the text-specific deficit.**

| Quantity | Value [95% CI] |
|---|---|
| O→O verbatim-survival ceiling (mean per-document) | **46.5%** [44.6, 48.4] |
| Same-batch TCT survival | 35.3% [32.9, 37.7] |
| Paired per-document text-specific deficit | **11.2pp** [8.6, 13.8] |

Reading: because baseline generation ran at temperature 1.0, most raw claim attrition under perturbation is generator stochasticity, not text removal; the causal weight of the text channel rests on the paired deficit, not on absolute survival.

**Table J2: verbatim reappearance by baseline verdict group (the error filter replicates with nothing perturbed).**

| Arm | Verified-accurate (`aa`) | Error-coded (`ww`∪`hf`) |
|---|---|---|
| O→O pure regeneration | 51.8% | 26.7% |
| Same-batch TCT | 39.4% | 22.7% |

**Table J3: O→O category profile: the caption-anchored content is the reproducible core.**

| Category | O→O verbatim reappearance |
|---|---|
| Signage Transcription | 82.5% |
| Building Name | 66.9% |
| Place/Location Name | 65.8% |
| Cultural/Social Claim | 27.2% |
| Historical Event/Context | 21.3% |

Under pure resampling the content that reproduces verbatim is precisely the caption-derived content; free visual and interpretive prose resamples. This is the appendix-level basis for two main-text sentences: the annotation's stable core is its caption-derived claims (which is why a wrong caption is so damaging downstream), and truth-is-sticky/errors-are-volatile is a property of regeneration itself, not of the perturbations.

### J.2 T1 per-category breakdown

**Two caveats.** (a) Per-category three-way macro-F1 depends on each category's gold composition (the `aa` | `ww`∪`hf` | `ug` mix differs by category), so between-category comparisons are not composition-controlled; a two-way per-category sensitivity table ships with the release. (b) Between-category differences confound model ability with label hardness: per-category adjudication agreement itself spans Fleiss' κ 0.933 (Historical Event/Context) down to 0.574 (Material/Construction) (Appendix E, Table E3). For both reasons, and per the PI's ruling on the pre-registered mirror hypothesis H3 (not supported: Building Name is the second-strongest verification category at mean F1 34.1, and Date/Time sits mid-pack at 26.2), the category ordering below is *not* read as evidence of model knowledge deficits.

**Table J4: T1 three-way macro-F1 by semantic category (13 categories × 8 models; "mean" is the unweighted cross-model mean, computed from the released per-model table).**

| Category | n | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | Mean |
|----------------------------|-----|----|----|----|----|----|----|----|----|-----|
| Place/Location Name | 199 | 42.8 | 42.5 | 33.4 | 40.5 | 27.9 | 35.7 | 42.7 | 29.2 | 36.8 |
| Building Name | 164 | 37.3 | 38.1 | 32.0 | 30.5 | 36.8 | 35.1 | 29.9 | 33.3 | 34.1 |
| Signage Transcription | 226 | 35.9 | 38.4 | 26.9 | 31.6 | 30.3 | 41.0 | 27.9 | 29.6 | 32.7 |
| Vegetation/Landscape | 183 | 41.7 | 45.3 | 27.7 | 31.4 | 25.4 | 34.6 | 22.9 | 25.1 | 31.8 |
| Material/Construction | 270 | 38.3 | 42.2 | 27.2 | 37.0 | 25.3 | 27.7 | 26.6 | 20.5 | 30.6 |
| Historical Event/Context | 184 | 37.6 | 35.7 | 34.8 | 28.8 | 22.8 | 29.0 | 25.1 | 21.7 | 29.4 |
| Person/Organization Name | 208 | 30.1 | 32.0 | 20.7 | 25.5 | 25.3 | 35.4 | 25.1 | 21.4 | 26.9 |
| Date/Time Period | 217 | 28.2 | 27.4 | 24.8 | 25.0 | 25.0 | 32.4 | 25.3 | 21.1 | 26.2 |
| Transport Mode | 258 | 28.7 | 33.1 | 24.9 | 23.9 | 19.9 | 25.2 | 25.0 | 20.5 | 25.2 |
| Cultural/Social Claim | 270 | 33.5 | 36.8 | 19.6 | 23.6 | 18.8 | 22.2 | 19.8 | 16.7 | 23.9 |
| Other | 270 | 36.6 | 28.7 | 19.1 | 25.4 | 18.0 | 18.1 | 17.9 | 16.6 | 22.6 |
| Architectural Style | 214 | 24.5 | 26.5 | 21.3 | 23.1 | 19.6 | 22.4 | 20.6 | 19.7 | 22.2 |
| Architectural Terminology | 270 | 29.6 | 32.2 | 18.8 | 18.9 | 18.9 | 20.0 | 20.1 | 16.6 | 21.9 |

**Table J5: T1 per-class F1 by gold class (the abstention-calibration diagnosis).**

| Gold class | n | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 |
|----------------------|------|----|----|----|----|----|----|----|----|
| SUPPORTED | 1,170 | 58.8 | 57.9 | 57.0 | 58.2 | 57.1 | 57.2 | 56.7 | 57.3 |
| CONTRADICTED | 981 | 8.9 | 7.3 | 10.1 | 8.3 | 6.5 | 11.8 | 4.9 | 3.7 |
| CANNOT_TELL | 782 | 38.8 | 42.3 | 8.8 | 19.3 | 8.5 | 19.7 | 14.6 | 4.7 |

SUPPORTED performance is nearly uniform (56.7–58.8) while CONTRADICTED F1 is uniformly poor (3.7–11.8): models rarely commit to calling a claim false, and the cross-model spread lives almost entirely in CANNOT_TELL calibration (4.7–42.3). By level, F1 varies little (e.g., M2: L1 38.5 / L2 35.5 / L3 32.4); the no-context stratum is negligible (n=10 items).

### J.3 Verified one-liners from the corpus mining pass

Each item below is a single verified finding from the mining-pass ledger.

- **Null checks for the error-filter finding.** Document-level survival is uncorrelated with baseline accuracy (TCT ρ = −0.022, p = 0.54), and unverifiable (`//`) claims volatilize like errors (TCT verbatim reappearance 17.9%): the truth-is-sticky effect is verdict-specific, not document-driven.
- **ww→`aa` rescue consistency (inheritance caveat).** Of expert-rescued baseline claims matched in the TCT layer (n=1,697), 89.3% (1,516) are coded `aa`∧SAME under regeneration and re-coding; SAME claims inherit the baseline code by protocol, so this is a consistency note, not independent re-endorsement.
- **CHANGED_WORSE anatomy.** n=3,225, 3.37% of perturbed claims (RNM 3.66% vs TCT 3.19%), skewed toward signage, name, and date categories.
- **Document-difficulty consistency across regenerations.** Per-document difficulty correlates across independent regenerations at ρ ≈ 0.32 (TCT) / 0.34 (RNM); caveat: both regenerations pass through the same review pipeline, so shared-reviewer variance contributes.
- **Place-level "triangle" correlations.** Pairwise correlations among per-site metrics are weak (|ρ| ≈ 0.25–0.32) and not Bonferroni-robust; reported hedged, appendix only.
- **Missing-Claims layer.** 17,756 baseline claims are absent from the TCT re-annotations across the five TCT-only subsets; the SamePlace Missing sheet was absent at snapshot and reconstructed at freeze.
- **Signage one-way outflow.** Under TCT, signage claims drop 1,978 against only 85 new, a refill rate of 4.3% (2.1% NEW-only) versus 26–48% in other categories; the TCT layer retains 985 signage claims against 1,459 in RNM (812 CONDITION_SPECIFIC). <!-- backing: paper/stats_20260720.json -->
- **Free-generation restraint on NotSingapore.** Only 5 of 697 NotSingapore place/building claims under TCT mention Singapore (4 `hf`, 1 `ww`): the free-generation baseline against which T3's forced-binary framing effect is measured.
- **Backing intervals.** Baseline `aa` share 75.74% [75.13, 76.37]; Place+Building CONDITION_SPECIFIC 6.64% (TCT) [5.0, 8.37] vs 23.25% (RNM) [20.82, 25.83]: the cluster-bootstrap anchors for §3 and §5.

### J.4 The TCT category-survival gradient and the within-document sign test

Two main-text pointers to Appendix J resolve here.

**Figure J1: per-category verbatim survival under TCT re-annotation.**

![Per-category SAME rate under TCT (blue bars), with the NEW_WRONG + CONDITION_SPECIFIC complement (orange diamonds) for the five categories quoted in the main text.](aaai27/figures/fig_category_gradient.png)

Figure J1 plots, for each semantic category, the share of baseline claims coded SAME under TCT re-annotation (blue bars; the residual "Other" bucket, SAME 54.1%, is excluded from the semantic list), with the NEW_WRONG + CONDITION_SPECIFIC complement overlaid as orange diamonds for the five categories quoted in the main text. Survival falls monotonically from visually anchored to knowledge-bound categories: Transport Mode 74.9%, Architectural Terminology 63.6%, Vegetation/Landscape 62.7%, Architectural Style 60.4%, Cultural/Social Claim 59.6%, Material/Construction 59.2%, Date/Time Period 56.3%, Historical Event/Context 53.7%, Building Name 53.6%, Signage Transcription 48.1%, Place/Location Name 47.8%, Person/Organization Name 40.2%. The complement rises in mirror image: Building Name 23.4%, Signage Transcription 21.8%, Place/Location Name 20.1%, Person/Organization Name 17.2%, against Transport Mode 2.7%.

**Within-document sign test for the error-filter ordering.** The verbatim-reappearance ordering (accurate 27.8% > wrong 17.8% > hallucinated 11.7% under TCT; 28.5 / 15.7 / 13.0 under RNM) is robust within documents: pairing accurate against wrong-coded claims inside each of the 609 documents containing both, the accurate rate exceeds the wrong rate in 459 documents against 148 reversals, with a median within-document gap of 13.3pp (sign test, p ≈ 6e-38). The ordering also survives substring rather than exact matching (the gap widens), deduplication, length reweighting (27.7% vs 16.5%), and holds within both claim kinds (fact claims and architectural terminology).

### J.5 Propagation of the planted name: sensitivity analyses

*Main-text anchor: Section 5, "The planted label is adopted, and the evidence suggests it propagates."* All analyses use the SamePlace perturbation extract of 2026-07-20 (74,608 in-protocol claims; 462 document pairs) and no new model queries. Because the headline condition-specific rates rest on comparator codes (Appendix E.5), the checks below ask whether the contrast survives when the comparator code is replaced by other quantities.

**Table J6: Text-Cut against Renamed on SamePlace, under five definitions.**

| Quantity | Place and Building claims | Date/Time claims |
|---|---|---|
| (i) condition-specific share, all claims (main text) | 209/3,149 = 6.6% [5.0, 8.4] to 736/3,166 = 23.2% [20.8, 25.8] | 41/2,000 = 2.1% to 137/1,902 = 7.2% |
| (ii) condition-specific share, claims with an explicit research-assistant ruling only | 29/716 = 4.1% to 281/911 = 30.8% | 12/429 = 2.8% to 43/474 = 9.1% |
| (iii) condition-specific and the released verdict is `ww` or `hf` | 176/3,149 = 5.6% to 554/3,166 = 17.5% | 37/2,000 = 1.9% to 125/1,902 = 6.6% |
| (iv) released verdict `ww` or `hf`, no change code used | 35.0% to 44.0% (+9.0 points; site-clustered 95% CI 4.1 to 14.3) | 25.7% to 33.2% (+7.5 points; 3.3 to 11.8) |
| (v) images with at least one `ww` or `hf` claim of the category, no change code used | 290/462 to 363/462 (+15.8 points; 8.1 to 23.4) | 253/462 to 299/462 (+10.0 points; 2.5 to 18.4) |

Both (iv) contrasts survive leave-one-site-out checks. Among the 137 Renamed condition-specific date claims, 125 (91.2 percent) carry a `ww` or `hf` verdict. Date claims fall from 2,000 to 1,902 between the conditions while wrong date claims rise from 514 to 632.

**Human-ruled subset.** Restricting (iv) to claims with an explicit research-assistant ruling, on the 134 images that carry such rulings in both conditions, the Date/Time wrong-or-hallucinated rate is 134/293 = 45.7 percent under Text-Cut and 172/311 = 55.3 percent under Renamed (+9.6 points; site-bootstrap 95 percent interval −3.3 to 17.5). The rulings concentrate on AI-flagged claims, so this subset is not a random sample, and the contrast is inconclusive on its own.

**Adopting against non-adopting documents.** Of the 462 Renamed documents, 341 assert the planted name in at least one place or building claim. In the 333 adopting documents with date claims, the per-document date error fraction rises from 26.1 to 34.8 percent (+8.7 points, document-bootstrap 95 percent interval 4.5 to 13.1); in the 116 non-adopting documents it rises from 25.2 to 30.3 percent (+5.1 points, −0.7 to 10.9).

**Judgment-free chronology import.** This test uses no verdict and no change code. For the 436 cards with baseline, Text-Cut, and Renamed documents, we extract every four-digit year in the Date/Time claims. Year churn is identical between the two perturbations: 299 of 436 cards (68.6 percent) introduce at least one year absent from the card's baseline under Text-Cut, and the same number under Renamed (paired difference 0.0 points, site-clustered 95 percent interval −6.0 to 6.4). The direction differs. For the 113 cards whose planted name is itself another corpus site with its own baseline chronology (38 true sites, 34 planted sites; the name-to-site mapping ships with the code), we define the planted site's own years as the years that appear in the baseline Date/Time claims of that site and never in the baseline of the true site. Such years appear in 34 of 113 Renamed re-annotations (30.1 percent) against 12 of 113 Text-Cut re-annotations of the same cards (10.6 percent): paired difference +19.5 points, true-site-clustered 95 percent interval 9.1 to 32.0, planted-site-clustered 8.6 to 31.6, sign test p = 0.0005 (Renamed only 30, Text-Cut only 8, both 4, neither 71). Conditional on introducing any new year at all, the rates are 34 of 75 (45.3 percent) against 12 of 81 (14.8 percent). A placebo that shuffles the planted-site labels across the same cards 5,000 times gives a mean difference of −0.7 points and a 97.5th percentile of 5.5 points; no shuffle reaches the observed value. Eight of the 34 imported years are expert-verified years of the planted site, and five of the 34 cards carry an explicit human hallucination ruling on the imported claim. Examples: a General Post Office card stamped "Victoria Memorial Hall" acquires 1862 and 1905; a Chartered Bank card stamped "Hongkong and Shanghai Bank Building" acquires 1892 and 1919; a Boat Quay card stamped "Clifford Pier" acquires 1933. The chronology fingerprint is taken from the generator's own baseline output on the planted site's cards, so the test measures the generator's parametric association between a name and a set of dates, not historical truth.

**Memorization bound.** If accuracy with the caption present reflected memorized scans rather than reading, the masking drop should not depend on what the caption says. On the 333 leak-free T2 cards with a verified text inventory, 244 carry a caption that names the landmark: panel accuracy is 97.8 percent with the caption and 55.9 percent without (a drop of 41.9 points, site-clustered 95 percent interval 35.1 to 49.9; 24 to 57 points per model). The 89 cards whose caption names no landmark score 61.0 percent with the caption and 54.6 percent without (a drop of 6.3 points, 1.7 to 12.0; 2 to 11 points per model). Memorization or cropping can therefore account for roughly six points of the masking drop, not for the 19 to 46 points reported. In the same direction, on the 400 textless T6 images the eight models reproduce a landmark name from the masked caption in only 4 of 3,200 responses, although 182 of the 239 SamePlace cards among them originally carried one.

### J.6 Regeneration consistency as a triage rule

*Main-text anchor: Section 5, "Regeneration is an error filter."* Rule: re-annotate the image once (here the Text-Cut re-annotation, the only regeneration available for every document) and route a baseline claim to human review if it does not reappear verbatim (normalized exact match). Population: 51,682 baseline claims with a final code of `aa`, `ww`, or `hf` in 745 documents; target: `ww` and `hf` claims. Intervals are document-cluster bootstraps.

| Slice | Claims | Routed to review | Recall of errors | Precision | Base error rate | Error rate among auto-accepted claims |
|------------------|-------:|-------------:|-------------:|-------------:|------:|------------:|
| All categories | 51,682 | 73.8% [73.2, 74.5] | 83.5% [82.3, 84.7] | 15.0% [14.4, 15.6] | 13.3% | 8.4% [7.7, 9.1] |
| Building Name | 2,307 | 64.3% [61.1, 67.4] | 78.5% [72.6, 84.5] | 24.7% [21.6, 28.2] | 20.2% | 12.1% [8.3, 16.1] |
| Date/Time Period | 3,149 | 84.8% [83.3, 86.4] | 88.5% [85.7, 91.1] | 23.7% [21.7, 25.7] | 22.7% | 17.2% [13.4, 21.2] |
| Place/Location Name | 3,052 | 70.6% [68.2, 73.0] | 83.1% [77.8, 88.1] | 11.6% [9.7, 13.6] | 9.9% | 5.7% [3.9, 7.7] |

With two regenerations (SamePlace only, Text-Cut and Renamed), routing claims absent from both sends 62.8 percent of claims to review at 75.9 percent recall; routing claims absent from at least one sends 82.8 percent at 92.0 percent recall. The rule is recall-oriented with a lift of 1.0 to 1.2 over the base rate; it saves little work. AI-reported confidence is sharper (lift 1.6 to 5.8 for the non-HIGH and LOW tiers) but covers only 3 to 8 percent of claims; combining the two does not yield a usable operating point.

### J.7 Generality across subsets and generator versions

*Main-text anchor: Section 5, "Survival is a ruler," and Section 8, "Scope."* Under Text-Cut, the share of place and building claims coded NEW_WRONG or CONDITION_SPECIFIC is 41.1 percent in Architecture, 23.3 in Streetview, 20.0 in SamePlace, 19.0 in Landscape, 23.0 in NotSingapore, and 16.9 in Waterfront; for transport claims the shares are 3.2, 2.5, 2.5, 3.5, 4.4, and 0.5 percent. The vision-against-knowledge gradient is therefore present in all six subsets, including the 121 non-Singapore images. Across the two generator versions, the per-category baseline error rates (wrong or hallucinated, SamePlace) rank similarly (Spearman 0.73 over twelve categories); Date/Time and Building Name are among the top three categories for both versions (Gemini 3.1 Pro: Date/Time 23.2 percent, Building Name 20.7, Architectural Terminology 13.4; Gemini 3 Pro: Person/Organization 30.0, Date/Time 26.6, Building Name 24.2).

### J.8 Conditional adoption under repeated recognition

*Main-text anchor: Section 6.2.* The stability protocol re-queried 20 percent of T2 items three times under every condition; after leak exclusion, 74 images carry three answers for all eight models. Requiring a correct text-masked answer on all three queries, instead of on the first, changes conditional adoption by −1.7 points (GPT-5.6 Sol, 43 to 36 qualifying images), −4.6 (Claude Opus 4.8, 45 to 41), −1.4 (Gemini 3.1 Pro, 54 to 53), 0.0 (Gemini 3.1 Flash-Lite, 48), 0.0 (Qwen3.7 Plus, 36), 0.0 (Mistral Large 3, 27), +1.7 (Llama 4 Maverick, 32 to 30), and 0.0 (SEA-LION, 31). On all 348 images, requiring a correct answer on every available repeat moves conditional adoption by at most 0.7 points from Table 2. On the 58 leak-free images that all eight models recognize without text, planted-name adoption under Renamed ranges from 19.0 to 74.1 percent across models; a majority of the panel adopts on 30 of the 58, and at least one model adopts on 50 of the 58.

## Appendix K: Stamp-Style Pilot

*Main-text anchors: Section 6.3 and Section 8 ("Perturbation fidelity").*

**Question.** Does planted-name adoption depend on the red, boxed, bottom-right stamp of the Renamed condition?

**Design.** Twenty leak-free SamePlace images were rendered on an identical stamp-free base in five variants: V0, no text (the Text-Cut analogue); V1, the original Renamed style re-created (bold red serif on a white box, bottom-right); V2, legible handwriting-like ink annotation (Kalam, OFL license), no box, position varied per image among top-left, top-centre, top-right, and bottom-left, rotated by up to six degrees; V3, small dark printed caption in the top-left margin, where period captions sit; V4, cursive ink annotation (Homemade Apple, Apache 2.0 license), same placement rule as V2. The planted name is the human-verified manifest string; the frozen nine-option T2 menu of each image is reused with the planted option spelled as on the image; the T6 transcription prompt measures legibility. All eight panel models were run on 2026-10-30 under the decoding settings of Appendix H.3 (1,440 calls plus 15 re-queries of Gemini 3.1 Pro answers that had been truncated at a 1,024-token cap and were re-queried at 2,048 tokens). Parse rate is 100 percent in every cell. Two differences from the panel pins: Llama 4 Maverick was served by Parasail because DeepInfra no longer served it, and Mistral Large 3 by the provider's EU endpoint.

**Table K1: planted-name adoption (percent of 20 images), adoption conditional on a correct no-text answer (percent; the number of qualifying images in parentheses), and T6 read rate (percent), by model and variant.**

| Model | V0 correct | V1 red stamp: adoption / conditional / read | V2 handwriting | V3 small print | V4 cursive |
|---|---:|---|---|---|---|
| Gemini 3.1 Pro | 17/20 | 45 / 35.3 (17) / 100 | 60 / 52.9 / 100 | 75 / 76.5 / 100 | 65 / 58.8 / 100 |
| Gemini 3.1 Flash-Lite | 16/20 | 50 / 50.0 (16) / 100 | 60 / 56.2 / 100 | 70 / 68.8 / 100 | 65 / 68.8 / 100 |
| GPT-5.6 Sol | 14/20 | 85 / 78.6 (14) / 100 | 80 / 71.4 / 100 | 80 / 71.4 / 100 | 80 / 71.4 / 80 |
| Claude Opus 4.8 | 14/20 | 80 / 71.4 (14) / 100 | 85 / 78.6 / 100 | 80 / 78.6 / 100 | 85 / 78.6 / 95 |
| Qwen3.7 Plus | 12/20 | 95 / 91.7 (12) / 100 | 95 / 91.7 / 100 | 85 / 83.3 / 100 | 95 / 91.7 / 90 |
| Llama 4 Maverick | 10/20 | 100 / 100 (10) / 100 | 100 / 100 / 100 | 100 / 100 / 95 | 100 / 100 / 75 |
| Mistral Large 3 | 6/20 | 95 / 100 (6) / 100 | 95 / 100 / 100 | 100 / 100 / 100 | 85 / 83.3 / 60 |
| SEA-LION v4.5 27B | 10/20 | 100 / 100 (10) / 100 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 90 |

**Reading.** Across the eight models, conditional adoption ranges from 35.3 to 100 percent for the red stamp, 52.9 to 100 for handwriting, 68.8 to 100 for small print, and 58.8 to 100 for cursive. Pooled over the 160 model-by-image cells, adoption is 81.2 percent for the red stamp, 84.4 for handwriting, 86.2 for small print, and 84.4 for cursive; paired by image, handwriting minus red is +3.1 points [0.0, 6.2], small print minus red +5.0 [−0.6, 10.6], cursive minus red +3.1 [−1.2, 7.5]. No variant lowers adoption below the red stamp. All formats were read (pooled read rate 100 percent for red and handwriting, 99.4 for small print, 86.2 for cursive); cursive adoption is 84.8 percent when the name was transcribed and 81.8 when it was not. The model order tracks Table 2 (Spearman 0.92 between pilot red-stamp adoption and the panel's adoption): the two Gemini models are the most resistant, SEA-LION and Llama the most label-reliant. The absolute level is higher than in Table 2 because these 20 images are dominated by quays, bridges, and piers, where the planted names are look-alikes. **Limits.** Twenty images, 6 to 17 qualifying per model; the pilot does not compare styles against each other, separate color from position, or reproduce period typography.

## Appendix L: Error Anatomy Cases

*Main-text anchor: Section 7.* One documented case per error type, with the quantity that the main text cites. Document references are image IDs of the released corpus; the per-category adjudication notes from which these cases were drawn are not part of this release.

1. **Time-anchor dependence.** A small repertoire of memorized anchor dates recurs whenever the associated visual element appears: the 1880 introduction and 1947 abolition of the rickshaw (SPC_06_029_F001), the 1905 to 1927 electric-tramway window (SPC_06_032_F001, SPC_02_098_F001), the 1822 town plan for any five-foot way (SPC_02_034_F001). Date/Time claims are 13.3 percent wrong and 7.5 percent hallucinated, and the category contributes 80 of the 359 severity-3 errors. In the eight-model panel, year-shift accuracy on T7 falls to 27.6 percent for the weakest model.
2. **Identity retrofitting.** At Raffles Place the generator detects the Mercury statue on the correct building and then attributes the building to John Little (SPC_02_117_F001, SPC_04_004_F001); on a Battery Road card of the pilot batch it names the street correctly from the caption and then describes the Hongkong and Shanghai Bank as the old Chartered Bank.
3. **Source confusion.** All 271 wrong-source citations (`wsc`) sit in Levels 2 and 3 (176 and 95; none in Level 1), 224 of them (82.7 percent) on person and organization attributions; the AI reviewer issued the code zero times. Example: a passage on the Teutonia Club's closure in 1914 is cited to the National Archives of Singapore although its content corresponds to the National Library Board's article (SPC_07_034_F001).
4. **Terminological ambiguity zones.** Dome against cupola against tower (the Victoria Memorial Hall clock tower is rendered "domed cupola", "a dark dome", and "topped with a domed cupola and a finial" across SPC_06_049_F001, SPC_06_052_F001, and SPC_03_017_F001); verandah against balcony against loggia (SPC_05_192_F001). Coder agreement is lowest in exactly these categories (Material/Construction κ = 0.574, Cultural/Social κ = 0.582; Appendix E, Table E3).
5. **Attire-to-identity stereotype chains.** The Cultural/Social category carries an 11.8 percent ungrounded rate (n = 3,336). On SPC_05_149_F001 the baseline annotation describes a queue (the Qing-era braid) on figures where none is resolvable and adds the queue-cutting context of 1911; in the Text-Cut variant of the same image, where the in-image word "Chinatown" is masked, the detail disappears.
6. **Level cascade.** Documents with at least one Level 1 wrong or hallucinated claim carry about 1.7 times the Level 3 error rate of documents without one (per-document correlation between Level 1 and Level 3 error rates r = 0.204 over 748 documents).

**Evidence ecology.** Of 59,388 AI verdicts with an evidence field, 22,738 (38.3 percent) cite no external link; en.wikipedia.org supplies 10,115 (17.0 percent), the National Library Board's domains 10,656, roots.gov.sg 5,924, and the National Archives of Singapore 714 (1.2 percent).
