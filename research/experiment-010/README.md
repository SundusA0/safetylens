# Experiment 010 — citation identifier and metadata feasibility

Protocol recorded before execution, 2026-12-15. Same fixed FDA quarter and SHA-256 as Experiment 009; no new model fit, label aggregation or scoring.

1. Reconcile total record count, literature reference count, and single PMID record/unique PMID counts against the archived pilot.
2. Count conservative DOI-shaped tokens in literature fields, distinguishing records with a single candidate DOI, multiple DOI candidates, PMID only, DOI only, both, neither. These are **syntactic candidates**, not resolved DOI links. Some valid DOI suffixes or citation formats will be missed and punctuation may be ambiguous.
3. Request PubMed metadata for the unique single-PMID candidates in batches of 50 via NCBI EFetch. Only explicit public bibliographic identifiers are sent; never FAERS citations, report IDs, narratives or seriousness codes. At most two requests for the observed 79 IDs, with spacing, bounded retries and no API key. No response records or identifiers written to disk or CI logs.
4. Classify retrieved PubMed journal articles by explicitly parseable publication years from journal PubDate, ArticleDate and electronic/print publication history. All observed publication-year fields must be interpretable for a date-compatible result (earliest year >=2023, no year after 2024). Missing dates or records, older publication years and future/inconsistent dates are separate categories. This is metadata feasibility, not citation-to-record verification, proof of all publication dates, or independence. Count presence of abstracts only; no abstract text exported.
5. If PubMed retrieval fails, retain the completed offline DOI inventory with metadata status unavailable; never represent a service failure as zero eligible publications. No actual DOI resolution, matching precision assessment, BioDEX overlap check or independent labels in this stage.

If the candidate yield warrants expansion, lock a new multi-quarter protocol, resolve DOI candidates against authoritative bibliographic metadata, independently review link precision, reconcile all report versions/duplicate cases, audit original dataset overlap and assess both classes and sample size before frozen evaluation. A citation matcher is not ground truth.

References: [PubMed help](https://pubmed.ncbi.nlm.nih.gov/help/), [NCBI E-utilities parameters](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/), [Hung et al.](https://doi.org/10.1002/pds.5555). Original quarter provenance: [Experiment 009](../experiment-009/README.md).

Run `python -m pytest -q tests/test_citation_feasibility.py` and `python citation_feasibility.py`. Only aggregate JSON under results/ is uploaded. Status: verified run; [findings](findings.md) and [aggregate result](results.json). Follow-up [Experiment 011](../experiment-011/README.md) evaluates exact DOI resolution in a fixed sample.
