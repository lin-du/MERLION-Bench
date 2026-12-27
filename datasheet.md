# MERLION-Bench datasheet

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

**How and when will the dataset be distributed?** Two steps: at submission, an anonymous supplementary archive (datasheet, codebook, 100 sample claims in JSONL, the evaluation suite, and the pipeline notebooks); after acceptance, a public dataset repository with a DOI-carrying archival mirror and a code repository. The archival mirror is Zenodo (concept DOI 10.5281/zenodo.25684119, resolving to the latest snapshot; the v1.0.0 snapshot is 10.5281/zenodo.25684120), the code repository is https://github.com/lin-du/MERLION-Bench, and the tables are also mirrored on the Hugging Face Hub at https://huggingface.co/datasets/lin-du/MERLION-Bench. The unconditional and conditional parts of the release are listed in Appendix I.1.

**Under what license?** Annotations and claims under CC BY-NC 4.0; code under MIT; images under terms designated by NUS Libraries (Appendix I.3).

### C.7 Maintenance

Maintainer of record: the corresponding author (Lin Du). Corrections are accepted through the public code repository's issue tracker; each released snapshot is versioned, and frozen snapshots are guaranteed by the DOI-carrying archival mirror (Zenodo, concept DOI 10.5281/zenodo.25684119; each GitHub release receives its own version DOI).
