> Extracted verbatim from the technical appendix of the anonymous AAAI-27 submission MERLION-Bench (build supp_20260731_ce3ac90).

## Appendix B: Codebook

*Main-text anchors: §3.4 (verdict vocabulary) and §5 (perturbation change codes).*

This appendix gives the full coding vocabulary in tabular form: nine verdict codes with a three-point severity scale for the baseline layer (B.1), and the change-code vocabulary for the perturbation layer (B.2); the thirteen semantic categories are defined verbatim inside the decomposition prompt (Appendix A.2). The coder manuals were authored in Chinese as working documents; the tables below are faithful English renderings, with the code glosses matching the vocabulary sentence in the main text <!-- src: IAA/IAA_instructions_zh.md; paper/PAPER_DRAFT_v3.md §3.4 -->. The released `codebook.md` will carry both languages [to complete at release].

### B.1 Verdict Codes (Nine Codes + Severity)

Coders judge each claim against the photograph first, then against authoritative sources (NLB Infopedia, the National Archives, Roots.gov.sg), with a two-minute lookup cap per claim; a claim that can be neither confirmed nor falsified within that budget receives `ug`. <!-- src: IAA/IAA_instructions_zh.md -->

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

<!-- src: IAA/IAA_instructions_zh.md (9-code table, translated); paper/PAPER_DRAFT_v3.md §3.4 (English glosses) -->

**Severity (attached only to `ww` and `hf`).** 1 = minor or contestable (imprecise terminological choice); 2 = noteworthy, an interesting error; 3 = severe (a date or identity error that would mislead researchers) <!-- src: IAA/IAA_instructions_zh.md -->. In the released baseline corpus, 4,871 ww/hf claims carry expert severity: 3,419 severity-1, 1,093 severity-2, 359 severity-3 <!-- src: paper/stats_report_20260720.md (T-D) -->.

### B.2 Change Codes (Perturbation Layer: Seven Comparator Codes + One Audit-Only Code)

The perturbation layer classifies each regenerated claim relative to the verified baseline annotation of the same image. Coders (and the AI comparator) apply the codes in a fixed decision order <!-- src: IAA/GTL5_audit_instructions_zh.md -->:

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

<!-- src: IAA/GTL5_audit_instructions_zh.md (codes, decision order, worked examples, translated); paper/PAPER_DRAFT_v3.md §5 (NEW_UNVERIFIABLE usage counts) -->

In the blind audit, coders additionally assigned each perturbed claim an ordinary verdict code from the B.1 vocabulary, so change codes and verdicts are jointly auditable. Coder identities are anonymized throughout as coders A, B, and C.
