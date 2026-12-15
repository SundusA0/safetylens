# Verified full-frame results — 2026-12-15

Implementation `5185d8a7146a8576da44cd29604e35e18274bee4`; [successful workflow](https://github.com/SundusA0/safetylens/actions/runs/49636997784), three tests passed. [Aggregate output](results.json).

All 2,557 identifiers processed, zero failed batches. 1,779 single exact matches (69.57%), 778 without an exact PubMed match. Of resolved candidates, 1,474 met the publication-year criterion and 1,240 had title and abstract. The seven original BioDEX hashes and 65,648 original articles / 256,240 report links reconciled. There were zero detected PMID, DOI, report-ID, title, exact-abstract or qualifying heuristic near-abstract matches across sources. The cross-source heuristic checked 5,205 pairs; 99 short original abstracts could not be screened. Two candidate abstracts were too short; 1,238 passed these specific checks. Within-candidate heuristic: 62 candidate pairs, zero qualifying pairs. The report-ID check covered only single-DOI-only frame records. These are candidate counts, not adjudicated links or proof of independence.

Next: verify within-quarter case-version and identifier consistency across **all** quarterly records, including updates lacking the original reference. Calculate provisional label counts only. Independent human linkage review and a fixed observation window remain mandatory before any model evaluation.
