# SafetyLens: Retrospective evaluation of supervised learning for pharmacovigilance literature prioritization

**Unpublished research report — draft v0.3, 15 December 2026.**  
Prepared for the SafetyLens project. Authorship, affiliations, contribution statements and any submission declarations require human review and confirmation. No affiliation with Klick, the dataset authors or regulatory agencies is implied.

## Abstract

**Background:** Literature surveillance contributes to post-marketing medicine safety monitoring. Prioritization may help reviewers locate consequential reports earlier, but discrimination alone does not demonstrate operational benefit.

**Objective:** Evaluate whether computationally inexpensive supervised text classifiers can prioritize biomedical publications linked to serious historical safety reports, and examine the effects of data integrity, class imbalance, temporal separation and probability calibration.

**Methods:** The BioDEX raw corpus was analyzed at publication level. A positive label indicated at least one linked report with a serious classification; a negative label required all latest linked reports to be explicitly non-serious. A TF-IDF logistic-regression model was selected by five-fold grouped cross-validation and evaluated on a later publication-period test cohort. Validation-derived cutoffs targeted 95% and 99% serious-linked recall. Subsequent exploratory studies audited duplicate relationships and reporting dates, compared alternative models on development data, and assessed sigmoid calibration with 1,000 paired group-bootstrap replicates.

**Results:** The corpus comprised 65,648 publications and 256,240 report links; 94.46% of articles were serious-linked. On the original 19,377-publication test cohort, logistic regression achieved AUROC 0.7565 and average precision 0.9719 versus 0.9300 for a prevalence baseline. The fixed 95% and 99% cutoffs achieved 94.92% and 98.89% recall while prioritizing 93.39% and 98.23% of articles, respectively. A subsequent audit identified three exact-abstract groups and nine heuristic near-duplicate pairs spanning periods. In exploratory 2019 evaluation, sigmoid calibration improved probability scores, but the conditional lower confidence bounds for recall did not reach either nominal target. A separate FDA Q2 2024 feasibility study identified 1,238 provisional publication candidates (1,087 serious-linked and 151 non-serious-linked) after specified overlap checks. Human linkage verification remains pending; no external model evaluation occurred.

**Conclusions:** Lightweight supervised learning shows retrospective ranking signal, but high label prevalence constrains early-queue gains. Neither nominal recall target was attained on the initial held-out cohort. The findings motivate stricter temporal and duplicate controls and independent workflow validation, rather than automatic exclusion or clinical deployment.

**Keywords:** pharmacovigilance; literature surveillance; text classification; calibration; temporal validation; class imbalance; reproducibility

## 1. Introduction

Medical literature is one source of suspected adverse-reaction information. In the European Economic Area, marketing authorisation holders generally monitor relevant literature and report suspected reactions, subject to coverage exceptions for the European Medicines Agency's monitoring service [1]. BioDEX links biomedical publications with historical US drug-safety reports and provides a resource for studying adverse-event extraction [2]. LiSA demonstrates prior work on literature screening, serious-event detection and reviewer-facing interfaces [3]. SafetyLens is therefore not proposed as the first automated pharmacovigilance system.

The present question is narrower than extracting drug–reaction relationships, establishing causation, or screening all newly indexed PubMed records. Within publications already linked to safety reports, can a lightweight supervised ranker identify serious-linked articles earlier in a retrospective queue? We examine the fraction of the queue required to attain high recall, not just global classification discrimination. All records remain eligible for qualified human review.

The study contributes an explicitly bounded retrospective benchmark, an independent reconstruction of historical labels, a duplicate and reporting-date audit, exploratory comparative modelling and calibration, and a reproducible aggregate evidence interface. This is an empirical evaluation, not a claim of algorithmic novelty or superiority over published deep learning systems.

## 2. Materials and methods

### 2.1 Data and outcome

The raw BioDEX dataset [2,4] was obtained at revision `eedf5696a3f909f91f9fdb60e1b0e3343fce1b0b`. All seven compressed source files were verified against archived SHA-256 values in subsequent experiments. Safety report field names follow the openFDA adverse-event data reference [5]. The report links are observational records; they do not establish that a product caused an event [6].

The primary outcome is article-level binary classification using linked safety-report seriousness codes. Within each article/report-ID pair, the highest available report version was retained; conflicting codes at the same version were treated as unknown. A known serious latest report makes the article positive; an article is negative only when all latest linked reports are explicitly non-serious. Otherwise its label is unknown. Missing abstracts or publication identifiers and deleted records were excluded during initial ingestion. Unknown years or labels were excluded from temporal model cohorts. The initial parser assigned an unparseable report version zero; the independent audit used a stricter unknown-version rule and reconciled counts.

Only title and abstract were model features. Report counts, identifiers, report dates and label-derived variables were not features. The endpoint reflects a historical linked-report set, not independent medical adjudication of the article or the severity of a particular drug–reaction association. The underlying sampling conditions preclude inference about general literature prevalence.

### 2.2 Original retrospective benchmark (Experiment 001)

Articles were grouped by normalized title-plus-abstract hashes, DOI and shared report identifiers. Connected components crossing periods were excluded. Training publications were dated through 2017, validation publications 2018–2019 and test publications 2020–2022. Five-fold stratified grouped cross-validation was used within training. A TF-IDF vectorizer (unigrams and bigrams, minimum document frequency two, maximum 100,000 features, sublinear term frequency) was fitted inside each training fold. Logistic regression regularization parameter C was selected from 0.1, 1 and 10 by mean cross-validated average precision. The selected model was refitted on training data. A constant training-prevalence classifier was the statistical baseline.

The primary ranking summaries were AUROC and average precision (AP); Brier score measured squared probability error. Validation score cutoffs were selected to reach nominal recall of 95% and 99%, including ties. For a threshold t, with n publications, labels y and scores s:

- Recall(t) = number of positives with score ≥ t / total positives.
- Queue(t) = number of publications with score ≥ t / n.
- Precision(t) = positives with score ≥ t / number prioritized.

Both fixed thresholds were assessed on the original test. Retrospective test-specific queue fractions at target recall were also calculated descriptively, not presented as prospective operating points. For uniform random ordering, expected recall at a given fixed reviewed fraction equals that fraction. No review-time or labor data were measured.

### 2.3 Integrity audit (Experiment 002)

An independent parser reconstructed source counts, label distributions and period counts. Exact collisions were checked for identifiers, normalized DOI aliases, titles, abstracts and combined text. Near-duplicate abstract screening used 64-bit SimHash of word trigrams with four candidate bands and verified Jaccard similarity ≥0.85. Short abstracts were excluded from that heuristic, and candidate buckets exceeding 200 records would be skipped and counted. This procedure is approximate and cannot rule out all textual overlap. A separate sensitivity analysis compared latest report versions globally versus within article. Report dates were compared with publication years, separately for receivedate, receiptdate and transmissiondate.

### 2.4 Exploratory comparative modelling (Experiment 003)

After inspecting the initial test, that evaluation was frozen. Exact-abstract and near-duplicate edges were added to the connected components, and components crossing periods were excluded. Original test text and metadata were used for duplicate grouping only; original test labels and predictions were not used for later model comparisons. A separate benchmark CI rerun occurred but its metrics were not used for method selection.

Prespecified alternatives were constant prevalence, a fixed serious-event keyword count, unweighted logistic regression (C=1), class-weighted logistic regression (C=1), and Complement Naive Bayes (alpha=1). Learned TF-IDF features were fitted within the relevant training subset only. Chronological development folds evaluated 2016 and 2017 separately, followed by development validation in 2018–2019. Metrics included AP for each class and Brier score for probability-producing models. The fixed keyword score was not interpreted as a probability.

A sensitivity analysis restricted training to articles for which all raw linked reports had valid years no later than 2017 across the three selected date fields. This is a conservative retrospective restriction, not reconstruction of historical information availability.

### 2.5 Calibration and conditional uncertainty (Experiment 004)

Ordinary and class-weighted logistic regression were fitted on publications through 2017. Sigmoid calibration was fitted on 2018 probabilities, with fixed 95% and 99% nominal recall cutoffs chosen there. Evaluation was on 2019 publications; groups crossing any stage were excluded. The 2019 data had already been examined in Experiment 003, so this analysis is exploratory.

Calibration assessment used Brier score, log loss, and fixed ten-bin reliability summaries with expected calibration error (ECE). ECE is sensitive to binning and sample size. A paired group bootstrap resampled 2019 connected components 1,000 times, using the same draws across models. Percentile 95% intervals quantify sampling variation conditional on fitted models and fixed cutoffs. They omit refitting, threshold estimation uncertainty and distribution shift; no multiplicity adjustment was applied.

### 2.6 Reproducibility and research software

Source checksums, aggregate JSON results and dated protocol records are archived in the repository. An independent DuckDB SQL query reconstructs the article-level label from normalized SQLite inputs using window functions and aggregates. It reconciles per-row outcomes with SQLite and year/multiplicity counts with the raw audit. Local Parquet round trips were checked by row counts. The FastAPI dashboard reads a restricted projection of archived aggregate results, with no clinical scoring endpoint. It separates original test results from exploratory development results and displays provenance and limitations. Software tests verify code behavior, not model validity.

### 2.7 Temporal cohort feasibility (Experiments 009–014)

The follow-up feasibility study used the FDA April–June 2024 quarterly XML archive [7] (SHA-256 recorded in Experiment 009), not a new clinical reference standard. The fixed DOI-only frame was defined from explicit identifiers in the literature-reference field. Batched PubMed searches were followed by exact DOI verification in returned metadata. Candidate publication years had to be interpretable and fall within 2023–2024, and title and abstract had to be available. The full frame was screened against all original BioDEX records for PMID, DOI, normalized title/abstract, report ID and heuristic near-abstract overlap. Two passes through the full quarterly archive reconciled all recognized candidate-associated case IDs and their observed versions. The provisional endpoint uses any serious latest observed case, or all explicitly non-serious cases, subject to conservative exclusion flags. These methods do not establish correctness of the source reference, complete ascertainment, or global case-version status. No model was fitted or scored on these records.

## 3. Results

### 3.1 Cohort and original held-out evaluation

The original cohort included 65,648 publications dated 1968–2022 and 256,240 linked report records. 62,012 publications were positive and 3,636 negative. The original split counts were:

| Period | Years | Publications | Serious-linked | Prevalence |
|---|---|---:|---:|---:|
| train | 1968–2017 | 31,574 | 30,125 | 95.41% |
| validation | 2018–2019 | 14,697 | 13,867 | 94.35% |
| test | 2020–2022 | 19,377 | 18,020 | 93.00% |

![Original cohort composition](../figures/figure-01-cohort.svg)

**Figure 1.** Publication counts and historical seriousness-label prevalence by original split. The cohort contains only known safety-linked literature.

The selected regularization parameter was C=1. Mean grouped cross-validated AP was 0.9875; validation AUROC was 0.8003. Test AUROC was 0.7565 and test AP 0.9719, compared with AUROC 0.5000 and AP 0.9300 for prevalence alone. Test Brier scores were 0.0620 and 0.0657, respectively. High AP partly reflects the strongly positive-enriched cohort and should be interpreted alongside its baseline.

| Nominal recall | Fixed-cutoff test recall | Fixed-cutoff priority queue | Precision | Retrospective queue at target |
|---|---:|---:|---:|---:|
| 95.00% | 94.92% | 93.39% | 94.51% | 93.51% |
| 99.00% | 98.89% | 98.23% | 93.62% | 98.38% |

![Original held-out fixed threshold results](../figures/figure-02-frozen-test.svg)

**Figure 2.** Observed recall and priority queue share at validation-selected cutoffs. Horizontal axis starts at 85%; all articles remain subject to review.

Neither nominal target was reached by the corresponding fixed threshold. The 95% cutoff prioritized 93.39% of the test cohort for 94.92% observed recall, versus 93.39% expected under random ordering at that fraction. This is a descriptive difference, not a measured reduction in total review work. Two original runs produced identical aggregate JSON.

### 3.2 Integrity and temporal findings

All seven source hashes and original article/report counts reconciled with the independent parser. Global latest-version handling changed no labels. DOI was absent for 7,742 publications; 2,683 publications had both serious and non-serious latest report labels. Prevalence increased with report multiplicity: 28,030/30,859 (90.83%) among publications with one report versus 1,105/1,122 (98.48%) among those with at least 21. This is consistent with an any-positive set-level outcome and does not establish a causal relationship.

Twelve exact-abstract groups contained 38 rows, including three groups and 12 rows crossing time periods. The heuristic screen verified 54 pairs, of which nine crossed periods and all nine had discordant labels. Exact and near-duplicate findings can overlap. Discordance may reflect different linked reports or other ambiguity; it is not proof that a label is wrong. The audit excluded 99 short abstracts from near-duplicate screening.

There were 103,236 links with receivedate years after publication, 114,090 for receiptdate and 163,378 for transmissiondate. These dates describe different report events, not interchangeable availability timestamps. Publication-year separation alone cannot simulate prospective review.

### 3.3 Model comparison and reporting-date sensitivity

Stricter components excluded 19 publications across the original periods. In the manual-run development validation cohort of 14,694 publications:

| Model | AUROC | Serious AP | Non-serious AP | Brier | Retrospective 95% queue |
|---|---:|---:|---:|---:|---:|
| Prevalence | 0.5000 | 0.9436 | 0.0564 | 0.0533 | 100.00% |
| Keyword count | 0.5566 | 0.9501 | 0.0635 | N/A | 100.00% |
| Complement NB | 0.7144 | 0.9740 | 0.1312 | 0.0556 | 94.27% |
| Logistic | 0.8007 | 0.9834 | 0.2468 | 0.0496 | 93.51% |
| Weighted logistic | 0.8021 | 0.9837 | 0.2408 | 0.0867 | 93.48% |

![Development model comparison](../figures/figure-03-model-comparison.svg)

**Figure 3.** AUROC and non-serious average precision in the exploratory 2018–2019 development cohort. The two panels have different explicitly labeled axis ranges.

Class weighting did not meaningfully improve the retrospective queue fraction over ordinary logistic regression, and its raw Brier score was worse. The two chronological development folds were retained in the aggregate outputs. The restricted-date training analysis excluded 11,783 of 31,563 training publications; AUROC for ordinary logistic regression declined to 0.7784. This difference may reflect sample restriction and composition as well as timing; it does not isolate a causal effect of reporting delay.

Two comparison runs agreed on cohort counts but not exactly on numerical outputs. The largest observed AUROC discrepancy was approximately 0.00136 and the largest threshold discrepancy was approximately 0.01016. The recorded package versions matched. The cause remains unresolved; both outputs are archived separately.

### 3.4 Calibration and fixed operating points

The calibration experiment used 31,563 training, 7,222 calibration and 7,467 exploratory evaluation publications.

| Model | AUROC | Raw Brier | Calibrated Brier | Raw ECE | Calibrated ECE |
|---|---:|---:|---:|---:|---:|
| Logistic | 0.8151 | 0.0578 | 0.0554 | 2.15% | 1.92% |
| Weighted logistic | 0.8137 | 0.0893 | 0.0556 | 16.30% | 1.90% |

Sigmoid calibration reduced Brier score for both models, notably for the weighted model, and preserved rankings and queue selections. The paired balanced-minus-ordinary AUROC 95% interval was [−0.00599, 0.00308]. The calibrated Brier difference interval was [−0.000070, 0.000546]. Both include zero. These conditional intervals do not establish equivalence.

| Calibrated model | Nominal recall | Observed recall (95% CI) | Priority queue (95% CI) |
|---|---:|---:|---:|
| Logistic | 95.00% | 95.38% (94.86%–95.86%) | 93.42% (92.84%–93.97%) |
| Logistic | 99.00% | 99.05% (98.82%–99.27%) | 98.22% (97.94%–98.51%) |
| Weighted logistic | 95.00% | 94.89% (94.36%–95.39%) | 92.88% (92.26%–93.42%) |
| Weighted logistic | 99.00% | 99.02% (98.80%–99.26%) | 98.29% (98.00%–98.58%) |

![Calibration and conditional uncertainty](../figures/figure-04-calibration.svg)

**Figure 4.** Raw and sigmoid-calibrated Brier scores and paired-group-bootstrap-derived marginal recall intervals at fixed thresholds. The right panel starts at 94% recall. Intervals condition on fitted models and cutoffs.

No conditional lower recall bound clears the corresponding nominal target. The ordinary model is a provisional simpler candidate for independent study, not a validated clinical model. One completed calibration run was verified; exact repeatability has not been established.

### 3.5 Engineering and external evidence

All 65,648 publications and 256,240 normalized links reconciled across the verified local warehouse and earlier archived results. Source hashes and Parquet row-count checks passed. The research dashboard passed API, JavaScript and Chromium checks. The BigQuery adapter was implemented but not executed with authenticated cloud credentials.

Candidate external datasets included LiSA, PHEE and PHAEDRA; their sentence- or event-level labels do not establish equivalence to article-level historical linked-report seriousness. No existing compatible independent labeled cohort was obtained or evaluated. A subsequent FDA-based candidate construction study is reported separately below. The feasibility review was targeted, not a systematic literature review.

### 3.6 Post-BioDEX temporal cohort feasibility (Experiments 009–013)

| Stage | Count | Interpretation |
|---|---:|---|
| Q2 2024 FDA XML report records | 397,119 | Records, not a population of independent patients |
| Records containing literature references | 32,789 | Includes unresolved citation strings |
| Single-DOI-only candidate identifiers | 2,557 | Syntactic candidates |
| Exact PubMed matches | 1,779 | Metadata resolution, not citation adjudication |
| Date-compatible distinct PMIDs | 1,474 | Observed publication years in 2023–2024 |
| Distinct candidates with title and abstract | 1,240 | Potential feature records |
| Candidates passing specified overlap screens | 1,238 | Two short candidate abstracts excluded |
| Associated within-quarter case IDs | 2,333 | One observed record per case ID |
| Provisional serious-linked articles | 1,087 | 87.80% |
| Provisional non-serious-linked articles | 151 | 12.20% |

The fixed 200-identifier pilot returned 129 exact matches (64.50%; descriptive Wilson 95% interval 57.65%–70.80%). Full-frame resolution succeeded without failed batches. All seven original source hashes and original counts reconciled. The specified cross-source screen identified no exact identifier or text overlap and no qualifying near-abstract pair among 5,205 screened cross-source pairs. 99 short original abstracts could not undergo the heuristic screen. A subsequent rerun reproduced the aggregate resolution and overlap counts, not necessarily identical individual identities in live PubMed metadata. The within-quarter case-version audit identified no additional exclusion flags; the class counts pass a preliminary 100-per-class planning criterion, which is not a formal precision or power analysis. The provisional prevalence differs from the original cohort, but differences in selection and observation window preclude attributing it to temporal drift alone.

These are feasibility findings only. The proposed 150-publication blinded citation review requires two independent qualified humans and has not occurred. A fixed observation window, case deletion/merge and cross-quarter update handling, label ascertainment, publication availability, legal/ethics review and a locked statistical evaluation protocol remain necessary. No external discrimination, calibration or recall results are reported.

## 4. Discussion

The original model demonstrates ranking signal beyond a prevalence baseline. However, the operational objective is not equivalent to improving AUROC. With approximately 94.46% positive labels, high serious-linked recall requires reading most of the corpus even under an ideal ranking: for example, at test prevalence around 93%, the theoretical minimum queue fraction for 95% recall is approximately 88.4% (0.95 × prevalence), assuming every selected item is positive. The observed retrospective queue requirement is about 93.5%. This ceiling illustrates why a high positive-class AP need not imply a substantial workflow improvement. It is an arithmetic bound on article counts, not measured labor.

A fixed high-recall threshold missed both targets on the initial test. Calibration improved probability scores but not rankings in the exploratory study, and the paired intervals provide no clear basis for preferring class weighting. Reporting cutoff sensitivity and duplicate discordance emphasize that historically linked labels are not necessarily available, stable or interpretable as prospective outcomes.

The FDA feasibility study provides a provisional frame for a later same-regulatory-system temporal evaluation. The immediate scientific priority is independent human linkage verification and a locked, appropriately sampled cohort with documented annotation provenance and an aligned endpoint. A prospective study should define article availability, report availability, review ordering, adverse-event relevance and a qualified reviewer's adjudication process. It should compare actual review time, time to first relevant serious case, missed or delayed reports and reviewer agreement. Those measures are proposed, not observed.

### 4.1 Limitations

The retrospective corpus is selected on known safety linkage; its prevalence and performance cannot be transported to arbitrary medical literature. The article-level any-serious label conflates report multiplicity and potentially differing clinical contexts. The original test was viewed before improved duplicate handling, and further model selection was confined to development evidence. Near-duplicate screening is heuristic, and original test metadata/text was used in later grouping. Report-date restriction is not a prospective information cutoff. Calibration evaluation reused a previously examined period, and bootstrap intervals do not include all sources of uncertainty. The comparison run-to-run variation is unresolved. No independent clinical labels, prospective workflow trial, time-saving measurements or clinical deployment were obtained. No claim of superiority to BioDEX or LiSA is made because their tasks and evaluation differ.

## 5. Conclusion

SafetyLens provides a reproducible research prototype for retrospective prioritization of already safety-linked literature. Ordinary logistic regression offers useful ranking signal, but high prevalence limits queue gains, and neither original fixed cutoff met its nominal recall target. Calibration and careful data auditing strengthen interpretation without establishing clinical readiness. Every publication remains subject to qualified review. Independent evaluation is necessary before proposing operational use.

## Data, code and declarations

- Source data: BioDEX raw dataset [4]; revision and hashes are in Experiment 001. Raw records and model weights are not redistributed here. Courtesy of the U.S. National Library of Medicine. No NLM endorsement is implied, and the historical resource does not reflect the most current or accurate data available from NLM. See repository DATA_USAGE.md for mixed upstream licensing boundaries.
- Code and aggregate evidence: private SafetyLens repository, at the experiment paths listed in the accompanying evidence map. Public release is not yet authorized. The data license and dependencies require review before redistribution.
- Human participants: no new participant recruitment or patient intervention was performed in the implemented retrospective analysis. Institutional ethics determination, if applicable, has not been obtained or documented; do not infer exemption.
- Funding, competing interests, author contributions and affiliations: to be confirmed by the project owner before dissemination.
- AI assistance: ChatGPT assisted with research planning, code implementation, debugging, analysis summaries and preparation of this draft. The project owner must review, verify and take responsibility for any disseminated work. No AI system is listed as an author.

## References

1. European Medicines Agency. Medical literature monitoring. https://www.ema.europa.eu/en/human-regulatory-overview/post-authorisation/pharmacovigilance-post-authorisation/medical-literature-monitoring (accessed 15 December 2026).
2. D'Oosterlinck K, Remy F, Deleu J, et al. BioDEX: Large-Scale Biomedical Adverse Drug Event Extraction for Real-World Pharmacovigilance. Findings of the Association for Computational Linguistics: EMNLP 2023. 13425–13454. https://doi.org/10.18653/v1/2023.findings-emnlp.896.
3. Martenot V, Masdeu V, Cupe J, et al. LiSA: an assisted literature search pipeline for detecting serious adverse drug events with deep learning. BMC Med Inform Decis Mak. 2022;22:338. https://doi.org/10.1186/s12911-022-02085-0.
4. BioDEX authors. Raw dataset and source code. https://huggingface.co/datasets/BioDEX/raw_dataset ; https://github.com/KarelDO/BioDEX.
5. US Food and Drug Administration. openFDA drug adverse event searchable fields. https://open.fda.gov/apis/drug/event/searchable-fields/.
6. US Food and Drug Administration. openFDA drug adverse event overview. https://open.fda.gov/apis/drug/event/.
7. US Food and Drug Administration. FAERS quarterly data files, April–June 2024 XML. https://fis.fda.gov/content/Exports/faers_xml_2024q2.zip ; https://www.fda.gov/drugs/fda-adverse-event-monitoring-system-aems/faers-quarterly-data-files-documentation.

*Draft only: not submitted, peer reviewed, or approved for clinical use. Vector figures are included; target-venue formatting, final visual review, reporting-checklist review and author approval remain publication-readiness work.*
