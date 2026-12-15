# Experiment 009 — post-BioDEX temporal cohort feasibility

Protocol recorded before execution, 2026-12-15. No model fitting, tuning, prediction or external-performance claim.

## Research question
Can public post-BioDEX FDA quarterly XML reports provide enough unambiguous literature identifiers and explicit seriousness codes to justify constructing a temporally disjoint publication-level evaluation cohort? BioDEX's original articles extend through 2022. New reports are not necessarily new articles or cases, so a later report date alone is not an independence criterion.

## Stage 1 (this experiment)
Use the official April–June 2024 FDA quarterly XML archive (listed July 30, 2024, approximately 126 MB). This single fixed quarter is a feasibility pilot, not a representative sample chosen by model results. Source: https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html ; archive: https://fis.fda.gov/content/Exports/faers_xml_2024q2.zip ; field documentation: https://www.fda.gov/drugs/fda-adverse-event-monitoring-system-aems/faers-quarterly-data-files-documentation .

Stream each XML member, count safetyreport records and literature reference presence, count explicit PMID markers or PubMed URLs, and distinguish unambiguous single IDs from multiple IDs. Count explicit FDA seriousness codes 1 and 2 separately from missing/invalid codes. Count unique candidate PMIDs and report IDs only in local memory; no identifiers, citation strings or report data in logs/artifacts. Report counts are record/version counts, not unique cases. A single explicit ID is merely a candidate link, not an adjudicated match. If no safetyreport records are present, fail rather than interpret an empty output. Record SHA-256 of the downloaded archive, member counts and aggregate results. No full text or model scores.

## Stage 2 gates (not implemented)
- If pilot yield is adequate, retrieve bibliographic metadata/abstracts for candidates using NCBI E-utilities under their usage guidance, verify citation-to-PMID agreement and publication dates (2023 onward, including electronic and print dates). Missing or ambiguous publication dates cannot establish disjointness.
- Check all original BioDEX PMIDs, normalized DOIs, exact and heuristic near-duplicate text, and case/report identifiers. Reject overlapping components and unresolved ambiguous links. Multiple report versions and cross-quarter duplicates must be reconciled, not counted as independent observations.
- Specify a fixed multi-quarter observation window and label-maturation cutoff. The primary outcome remains any serious latest observed linked report; negative requires all eligible observed latest reports explicitly non-serious. Missing/unlinked papers are not negatives. A restricted citation-linked cohort can introduce selection bias and incomplete case ascertainment.
- Before scoring, lock model, preprocessing, calibration, thresholds, eligibility, sample-size/precision criteria and evaluation protocol; use original development data only for fitting. Evaluate once, report uncertainty and coverage. This is temporal transport within the same FDA reporting system, not independent clinical adjudication or cross-regulatory validation.
- If direct PMID yield is insufficient, investigate documented bibliographic citation matching with independently reviewed link precision before using any inferred links. Do not silently introduce fuzzy matches or synthetic labels.

## Related evidence
BioDEX: https://aclanthology.org/2023.findings-emnlp.896/ ; FDA reporting system guide: https://pmc.ncbi.nlm.nih.gov/articles/PMC12393772/ ; literature reference normalization and duplication: https://doi.org/10.1002/pds.5555 ; NCBI API usage: https://www.nlm.nih.gov/dataguide/eutilities/utilities.html .

## Run
`python -m pytest -q tests/test_external_pilot.py`; `python external_pilot.py`. Uses Python standard library and downloads the official XML archive into ignored data/. A local file may be provided using --archive (its hash is recorded; provenance is then caller-supplied). Only results/external_pilot.json is uploaded by the dedicated workflow. No API credentials or paid service required. Status: both runs passed with identical results; [findings](findings.md), [aggregate output](pilot.json). Follow-up [Experiment 010](../experiment-010/README.md) investigates DOI and publication metadata feasibility.
