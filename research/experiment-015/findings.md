# Experiment 015 — observed separate review-screening findings

Human labels came from Cohen et al.'s historical drug-class systematic review, not SafetyLens-generated labels. Both abstract and final-review labels in the bibliographic table matched all 1,120 original keys and decisions. Abstract screening had 363 positives and 757 exclusions; 34 references lacked usable bibliographic text/year (4 positives, 30 exclusions) and were not scored. These would need manual handling in a real workflow. The eligible split was 472 training (142 included), 172 validation (69 included), and 442 later-year evaluation (148 included, 294 excluded). The specified duplicate screen detected no cross-stage groups; it does not prove absence of all duplicates.

[Aggregate baseline results](baseline.json).

| Model | AUROC | Average precision | 95% nominal cutoff recall | Early queue | 99% nominal cutoff recall | Early queue |
|---|---:|---:|---:|---:|---:|---:|
| Prior-only DummyClassifier | 0.5000 | 0.3348 | 100% (148/148) | 442/442 | 100% | 442/442 |
| TF-IDF logistic | 0.7529 | 0.6163 | 97.30% (144/148) | 388/442 (87.78%) | 100% (148/148) | 427/442 (96.61%) |

At 95% target, the fixed TF-IDF threshold prioritized 54 fewer records than the tied prior baseline, but missed four included references in the early queue. At 99% target it prioritized 15 fewer and missed none in this sample. The lower descriptive Wilson recall bounds are 93.26% and 97.47%, respectively; neither meets its nominal threshold. All records still require review, and no safe exclusion is justified by these results. The 2-minutes-per-record assumed early queue takes 776 or 854 minutes vs 884 minutes for the full eligible set. These are scenario calculations, not observed review time or total time savings.

### Error analysis

At the 95% cutoff, 244 of 294 excluded references were placed in the early queue; 88 of 117 references excluded by the original reviewers for wrong publication type were prioritized, 48/52 for wrong drug, 41/44 for wrong population, and 20/21 for wrong study design. This indicates the ranker does not reliably distinguish several review-specific eligibility criteria. Those are observed reviewer exclusion categories, not proof of the classifier's causal reasoning. Three of the four missed inclusions had abstracts of 150–299 words, and one had a shorter abstract; title-only references (35) had no missed inclusions, but that slice is small. A qualified review of individual failures would be needed before a feature or protocol change.

The interval and queue metrics are conditional on this retrospective fitted model, and the test contains only one drug class, one historical dataset, and 148 positives. No external validation of BioDEX classification, generalized operational impact, expert endorsement, or FDA/EMA readiness is established.
