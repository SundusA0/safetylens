# Verified citation feasibility results — 2026-12-15

Implementation `e94c59264195739ae3b22d33efee26b3b106521d`; [successful run](https://github.com/SundusA0/safetylens/actions/runs/49632382973). Three tests passed. The fixed FDA archive hash and PMID inventory reconcile with Experiment 009.

Of 32,789 literature-referencing records, 4,273 contained DOI-shaped tokens but no explicit PMID; 4,268 contained exactly one such DOI. The latter records contained 3,819 serious and 449 non-serious codes, and 2,557 unique syntactic DOI candidates. Across all records, 2,620 unique DOI candidates were found. These are identifier/record counts, not independent article counts or article labels.

PubMed metadata was retrieved for all 79 explicit PMID candidates. Sixty-nine met the year criterion, 65 of those had nonempty abstracts; nine had at least one pre-2023 publication year, and one had a publication year after 2024. Date consistency does not verify citation correspondence, report linkage or independence.

Next: exact DOI resolution against PubMed in a fixed label-blind sample. No model scores, fuzzy links or external validation claims.
