# Observed results — 2026-12-15

Implementation: `cfb1a01adfbb2ffe55ed4159e7e99fa3e35f7939`. Two runs [push](https://github.com/SundusA0/safetylens/actions/runs/49618584452) and [manual](https://github.com/SundusA0/safetylens/actions/runs/49618697620) produced identical aggregate audit JSON, and 10 tests passed on each. [Aggregate output](integrity_audit.json).

- All seven source hashes, article/report-link counts, strict labels and raw period counts reconcile. Global latest version handling changes no labels.
- 7,742 articles lack DOI; 2,683 have both serious and non-serious latest reports. The any-serious label is a property of the linked set, not an adjudicated article-level clinical outcome.
- 12 exact-abstract groups contain 38 rows; three groups (12 rows) cross periods. One exact-abstract group has discordant known labels. Original combined title/abstract hash does not detect this.
- Heuristic SimHash screen verified 54 pairs at trigram Jaccard >=0.85, nine crossing periods, all nine with discordant labels. Exact and near counts may overlap. This is not a complete duplicate census; 99 short abstracts were excluded and no large buckets were skipped. No claim that discordant labels are necessarily erroneous.
- Serious prevalence by report count: 28,030/30,859 for one report, 24,629/25,286 for 2–5, 8,248/8,381 for 6–20, 1,105/1,122 for 21+. Report count is downstream information and must not be used as a predictive feature.
- 103,236 receipt-year (`receivedate`) links postdate publication year; 114,090 `receiptdate` links and 163,378 `transmissiondate` links also postdate it. Date fields have different semantics; year comparisons are not precise availability timestamps. A publication split is retrospective, not a simulation of historical regulatory knowledge.
- Training positive prevalence 95.41%, validation 94.35%, test 93.00%. This does not by itself explain the model's temporal degradation.

Decision: preserve Experiment 001 unchanged, add exact-abstract and heuristic near-duplicate components, remove components crossing periods, and compare prespecified models on development data only. Examine a conservative report-date-filtered training sensitivity, not a prospective efficacy claim. Previously viewed test data are excluded from method selection and new scoring. External validation remains necessary.
