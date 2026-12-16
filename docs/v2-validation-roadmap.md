# v2 evidence gates and human validation plan

This branch preserves the main v1 research portfolio and its original frozen tests. The new review-screening study is a separately annotated **source and task** (BioDEX publication overlap not assessed), not proof that the original seriousness classifier generalizes. No expert has evaluated SafetyLens or approved deployment.

## External FDA evaluation — blocked pending human review
The original FDA Q2 2024 pipeline retained 1,238 provisional publications. Use the existing [blinded citation protocol](../research/experiment-014/README.md) first; require owner approval for local data handling, two independent human reviewers, and the prespecified linkage gate. A successful sample verifies linkage quality, not every outcome label. Before scoring:
- Fix the eligible article sampling frame, search dates, and observation/label maturation window before observing predictions; reconcile case revisions, duplicate/merged cases and deletion flags across quarters.
- Separately verify article-level report seriousness using explicit documented labels. Distinguish serious-linked, explicitly non-serious-linked and unknown; never assign non-serious to unlabeled/no-link articles. Measure source coverage and adjudication agreement.
- To study real-world screening, draw a consecutive search-result cohort using an approved drug/topic strategy and independently label article eligibility/relevance. Do not merge relevance and seriousness into a single label. Estimate prevalence from that sampling frame, not from an arbitrarily balanced benchmark.
- Audit PMID, DOI, exact title/abstract and near-duplicate/case overlap against all original BioDEX records. Resolve ambiguous matches locally.
- Establish a locked model, thresholds, evaluation metrics, group-aware uncertainty and acceptance criteria before scoring. Check precision design based on required positive counts rather than assuming 1,238 is sufficient.
- Report discrepancies and exclusions without publishing private references, IDs, texts, reviewer identity or scores. Original frozen test remains untouched.

The Cohen review dataset in Experiment 015 has historical human screening labels and real excluded publications. It is useful for testing prioritization methods on a separate, lower-prevalence task. It is not a replacement for these FDA gates.

## Independent expert review package

Request two pharmacovigilance/medical-literature reviewers for separate tasks: blinded citation linkage, label adjudication, analysis of missed relevant articles and workflow design. Provide the research question, label definition, aggregate confusion counts, limitations and the local review instructions. Ask each reviewer to assess eligibility criteria, error categories, applicability, missing evidence and workflow safeguards. Record dates, expertise, conflict disclosures, and decisions with consent; report disagreement and unresolved cases. Do not claim expert review from this checklist or from AI-generated feedback. No outreach has been sent and no reviewer has been recruited.

## Workload and human evaluation

The new study records the number of prioritized records, false negatives, observed recall, comparison to random ordering at equal queue share, and measured model compute time. Its two-minutes-per-record example is a scenario, not observed human timing. All records remain in the queue, so total review count and assumed total review time are unchanged.

Propose a randomized, counterbalanced crossover study with qualified reviewers on distinct, comparable frozen batches. Compare chronological/randomized ordering with prioritized ordering, with standardized instructions, no exclusion or deferral that violates applicable procedures, and a separately adjudicated reference set. Prespecify time to find a target share of eligible records, total active human review time, errors, disagreements, carryover and workload. Record phase durations automatically or with approved logs and evaluate paired effects, uncertainty and safety-related missed items. Require ethics/privacy/workflow approval. Do not infer actual productivity from inference latency or retrospective queue share.

## European relevance (research mapping, not compliance assessment)

Official sources: [EMA GVP index](https://www.ema.europa.eu/en/human-regulatory-overview/post-authorisation/pharmacovigilance-post-authorisation/good-pharmacovigilance-practices-gvp), [GVP Module VI Rev. 2](https://www.ema.europa.eu/system/files/documents/scientific-guideline/wc500211714_en.pdf) (sections VI.B.1.1.2 and VI.C.2.2.3), [GDPR official text](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/). Consult the current versions and any applicable binding or product/territory-specific requirements with qualified regulatory/privacy personnel before use.

| Topic | Current research evidence | Gap / necessary control |
|---|---|---|
| Literature surveillance | Retrospective title/abstract ranking only | No operational search or reporting process; qualified teams must ensure coverage, frequency, full-text review, and applicable reporting timelines regardless of rank. |
| Suspected adverse-reaction reports | Historical linked-label proxy | Not an ICSR validity, seriousness, causality or reportability adjudicator. Require human case assessment and appropriate documentation. |
| Duplicate management and traceability | Source hashes, SQL reconciliation and heuristic grouping | Document live case version/merge handling, review traceability, quality procedures and independent acceptance prior to any operational use. |
| GDPR Article 5 | Public repo releases aggregates, with local analysis artefacts excluded | Data minimization, purpose limitation, retention, security and accountability require a documented data inventory and controls; public records are not necessarily anonymous. |
| GDPR Articles 6 and 9; Article 89 as applicable | No legal basis determination or approved processing of identifiable health data asserted | Establish applicable territorial scope, controller/processor roles, lawful basis and additional condition for special-category processing where relevant; evaluate safeguards, rights, transfers and any required impact assessment with privacy counsel. |

The repository is an independent research prototype. No EU authorization, conformity, GDPR compliance or suitability for operational pharmacovigilance is claimed. Keep the dashboard aggregate-only rather than offering an unvalidated public prediction service.
