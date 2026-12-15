# Verified results — 15 December 2026

Implementation `bd83221fe90f37a3158553672fe21d93d3dbbebf`. [Push run](https://github.com/SundusA0/safetylens/actions/runs/49630614827) and [manual run](https://github.com/SundusA0/safetylens/actions/runs/49630717821) both passed three software tests and returned identical aggregate JSON and SHA-256. [Archived result](pilot.json).

Three XML members, 397,119 report records, 32,789 records with literature references (8.26% of all records). Only 107 (0.33% of literature-reference records) had one explicit PMID; zero had multiple explicit PMIDs. There were 79 distinct candidate PMIDs and 107 distinct report IDs among those records, including 101 serious and six non-serious records. These are not unique independent cases, verified citations or article-level labels. No model scoring took place.

Direct PMID yield is too limited to assume adequate statistical precision. Investigate DOI candidates and verify publication metadata before considering broader citation matching. Literature-reference normalization and duplicate records are documented in Hung et al. (2023), https://doi.org/10.1002/pds.5555. No evidence that fuzzy matching is valid for this sample yet.
