# Evidence traceability and publication readiness

> **Historical draft.** This map and checklist track the Experiment 008 manuscript. See the [research index](../../docs/research-record.md#research-record) for experiment status and the [release scope](../../docs/research-scope.md#scope) for what the public repository covers.

| Manuscript section | Source archive | Verification |
|---|---|---|
| Original cohort and test | [Audit](../experiment-001/audit.json), [metrics](../experiment-001/metrics.json), [protocol](../experiment-001/README.md) | Two original runs matched |
| Integrity and timing | [Audit](../experiment-002/integrity_audit.json), [findings](../experiment-002/findings.md) | Two runs matched; heuristic duplicate detection |
| Comparative models | [Manual](../experiment-003/manual.json), [push](../experiment-003/push.json), [findings](../experiment-003/findings.md) | Both passed; numerical variation disclosed |
| Calibration and bootstrap | [Results](../experiment-004/calibration.json), [findings](../experiment-004/findings.md) | One verified run; exploratory |
| External evidence | [Feasibility](../experiment-005/README.md) | Not externally validated |
| Warehouse | [Audit](../experiment-006/warehouse_audit.json), [record](../experiment-006/README.md) | Real-data reconciliation passed |
| Research dashboard | [Initial CI](https://github.com/SundusA0/safetylens/actions/runs/49626433475), [refined CI](https://github.com/SundusA0/safetylens/actions/runs/49627913880) | Four refined API tests and Chromium smoke check passed |
| FDA identifier and temporal cohort feasibility | [009](../experiment-009/pilot.json), [010](../experiment-010/results.json), [011](../experiment-011/results.json), [012](../experiment-012/results.json), [013](../experiment-013/results.json) | Verified aggregate outputs; provisional links/labels only |
| Human citation verification | [014 protocol](../experiment-014/README.md) | Archived without execution. No human decisions or external scores. |

## Release checklist

- [x] Preserve original test and separate development findings.
- [x] Archive real-data results, negative findings and source provenance.
- [x] Reconcile cohort totals and primary manuscript tables with JSON.
- [x] Verify cited BioDEX, LiSA, EMA and FDA source references.
- [ ] Project owner reviews manuscript and verifies every interpretation and calculation.
- [ ] Audit full source licensing and dependencies; decide whether public code/data redistribution is permitted.
- [ ] Complete full-history, log/artifact, security and rights review. Initial bounded review and remediation: [release review](../release-review.md).
- [ ] Confirm authorship, affiliations, contributions, funding, competing interests, AI disclosure and ethics requirements.
- [x] Generate four vector figures from archived JSON.
- [ ] Confirm target-venue figure formatting, visual proofing and reporting checklist.
- [ ] Investigate Experiment 003 numerical variation; repeat calibration if making repeatability claims.
- [ ] Obtain independent compatible labels and prospective workflow evidence before external-validity or utility claims.

At the draft stage, no journal had been selected and no manuscript had been submitted. The checklist called for keeping the repository private until the owner approved release. See the [current data and licensing terms](../../README.md#data-and-licensing).
