# Experiment 005 — external evidence feasibility and endpoint alignment

## Search and decision record (2026-12-15)
The original target is article-level *any serious historical linked safety report* among known safety-linked publications. External confirmation needs independent article sampling, appropriate labels, and disjoint publications/cases. Do not call an unrelated adverse-event detection or sentence classification corpus a validated replacement.

| Candidate | Published source | Target compatibility / decision |
|---|---|---|
| LiSA/SADR | https://doi.org/10.1186/s12911-022-02085-0 | 1,231 selected sentences in 988 documents, medical reviewers checked model predictions. Closest candidate for exploratory transfer to explicit serious ADR mentions, not equivalent to article-level historical report seriousness. Paper states Excel supplement exists; a directly retrievable file and schema were not verified. |
| Nationwide French pharmacovigilance | https://doi.org/10.1007/s40264-022-01153-8 | Seriousness assessment includes 404 external-validation patient reports. Different input domain (patient narratives), and access to original individual records not established. |
| PHEE | https://aclanthology.org/2022.emnlp-main.376/ | >5,000 annotated events, event extraction rather than regulatory seriousness classification. Not a direct external test. |
| PHAEDRA | https://icinga.nactem.ac.uk/PHAEDRA/ | 597 MEDLINE abstracts with expert event annotations; equivalent seriousness labels not established. |
| BioDEX full-text subset | https://aclanthology.org/2023.findings-emnlp.896/ | Same underlying resource and overlapping publications; not independent. |

## Acceptance gates before any external scoring
1. Obtain actual labeled files lawfully and record source URL, revision/hash, license, annotator provenance, sampling design and data dictionary.
2. Establish exact label meaning, evaluation unit, eligible negatives and missing-label handling without viewing model results. Do not turn unlabeled publications into negative examples. Distinguish article/report/mention labels and seriousness from causality/severity.
3. Check overlap against all BioDEX source records by PMID, normalized DOI, exact text and heuristic near-duplicates. A missing identifier is not proof of independence. For a sentence corpus, additionally screen normalized sentence containment in original abstracts. Keep all related rows in the same group.
4. For a genuinely comparable corpus, freeze the model and calibration before scoring; report coverage, prevalence, discrimination, fixed-threshold recall and group uncertainty, with limitations. For different endpoints, report only a named exploratory transfer task, not validation of the original target. Never use external outcomes to retune and re-score the same evaluation as confirmatory.
5. Record blockers if no corpus qualifies. An independently expert-labeled representative sample of literature or newly linked safety reports may be necessary. Do not invent human annotations or substitute an LLM-generated label as clinical ground truth.

Status: literature-based feasibility review completed; no external dataset downloaded, overlap audit run, or external scores obtained. External validation is blocked on a compatible independent labeled dataset. Next useful engineering step is a clearly research-only evidence dashboard for aggregate results; reviewer-level scoring remains a separate, gated task. No deployment claims.
