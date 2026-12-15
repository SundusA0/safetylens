# Experiment 002 — cohort integrity and temporal leakage audit

Research first. Protocol recorded before inspecting new audit outputs. Experiment 001 remains fixed; this experiment fits no models and does not use test performance to select features or thresholds.

## Questions
1. Do independently parsed raw counts, hashes, labels, and year split counts reconcile with Experiment 001?
2. How complete are the identifiers, dates, and text? Do repeated normalized titles, DOI aliases, shared safety report IDs, or near-identical abstracts cross time periods?
3. How does the article-level label depend on linked-report count and mixed seriousness? Does selecting latest versions globally rather than within an article change labels? Are report dates later than publication years?
4. Are labels and the distribution of report multiplicity changing over time?

## Protocol
- Use the full immutable BioDEX revision and verify seven SHA-256 hashes against the archived Experiment 001 audit before parsing. Source schema: https://github.com/KarelDO/BioDEX ; FDA field reference: https://open.fda.gov/apis/drug/event/searchable-fields/
- Independent audit of raw article/report fields, including malformed dates, IDs, version and seriousness codes. Report no raw records, full text, patient details or identifiers in output.
- Compare strict article labels: any latest known serious link makes positive; all latest links explicitly non-serious makes negative; otherwise unknown. Invalid report ID/version is unresolved. Conflicting same-version codes are unknown. Global latest-version sensitivity analysis across shared safety IDs is descriptive, not a corrected ground truth.
- Check exact normalized title, title/abstract, abstract, DOI (strip resolver/prefix), PMID and report-ID collisions. Count groups and records crossing known publication periods. Near-duplicate screen uses four bands of deterministic 64-bit SimHash over word trigrams, verifying candidate abstract pairs at Jaccard >=0.85. Candidate buckets over 200 are skipped and counted. This heuristic is not exhaustive; short abstracts are excluded and counted. Report candidate and qualifying pairs and cross-period label disagreements, not examples.
- Record per-year prevalence, report multiplicity strata, and date relations using available report receivedate/receiptdate/transmissiondate separately. Year-only comparisons cannot resolve exact chronology. Missing dates and malformed dates distinguished. Publication date alone is not an as-of availability cutoff. Report data are retrospective labels; no prospective claim.
- Reconcile with original counts and explicitly flag discrepancies. All audit outcomes are descriptive. No inference of causation, clinical severity, or real-world workload savings.

## Execution
`python research_audit.py` writes only aggregate JSON to results/integrity_audit.json. Dedicated GitHub Actions workflow runs the real-data audit and software tests. No paid cloud account required. No raw data or patient-level output uploaded.

Status: both real-data audit runs completed; see [findings](findings.md) and [aggregate output](integrity_audit.json). Artificial fixtures test logic, not performance.
