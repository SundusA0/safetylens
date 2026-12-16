# v2 research scope and limitations

This branch preserves the main v1 research portfolio and its original frozen tests. Experiment 015 evaluates a separately annotated literature-screening task; BioDEX publication overlap was not assessed and the original seriousness classifier was not evaluated on this cohort.

## Scope

SafetyLens v2 is complete as a retrospective research extension: published screening labels, matched TF-IDF and BiomedBERT comparisons, fixed validation thresholds, error analysis, and aggregate prioritization and compute measurements. External FDA evaluation, clinical deployment and prospective workflow assessment are outside the scope of this release.

The FDA Q2 2024 pipeline retained 1,238 provisional publications. These are feasibility findings, not an independently verified evaluation cohort. No external model scores are claimed. Publication-to-report links and label ascertainment have not been independently validated.

## Operational interpretation

The study measures prioritized records, false negatives, observed recall, analytical random-order comparison at equal queue share, and model compute time. The two-minutes-per-record example is a scenario, not observed human timing. All records remain in the queue; total review count and assumed total review time are unchanged. No actual labor savings or prospective utility are established.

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
