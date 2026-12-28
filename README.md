# SafetyLens

**Core contribution:** [frozen benchmark (Exp. 001)](research/experiment-001/README.md) and [calibration/uncertainty analysis (Exp. 004)](research/experiment-004/findings.md). Later experiments are exploratory or supporting extensions, not external validation.

**Retrospective machine learning for pharmacovigilance literature prioritization**

**[Watch the 62-second dashboard demo (MP4)](docs/dashboard-demo.mp4)** · [![Integrated software checks](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml/badge.svg?branch=main)](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml)

Can a lightweight text classifier surface publications linked to serious historical drug-safety reports earlier in a human review queue?

**65,648 BioDEX publications · 256,240 historical safety-report links · 19,377 held-out publications**

**Provenance:** [BioDEX raw](https://huggingface.co/datasets/BioDEX/raw_dataset), revision `eedf569` ([seven SHA-256 pins and full revision](research/experiment-001/audit.json)); [upstream data terms](DATA_USAGE.md); [D’Oosterlinck et al., 2023](https://aclanthology.org/2023.findings-emnlp.896/).

## Method

TF-IDF logistic regression with five-fold grouped cross-validation and a publication-year holdout (2020–2022). Exploratory probability calibration and group-bootstrap uncertainty use separate development data. SQL label reconstruction, duplicate auditing and DuckDB reconciliation support reproducibility.

## Findings

**BioDEX seriousness benchmark — original held-out test:** ROC-AUC **0.7565**; average precision **0.9719** versus a prevalence-only baseline of **0.9300**.

| Validation-selected recall target | Observed test recall | Queue prioritized | Random-order expected recall at equal queue share |
|---|---:|---:|---:|
| 95% | 94.92% | 93.39% | 93.39% |
| 99% | 98.89% | 98.23% | 98.23% |

High serious-linked prevalence (94.46% of the full cohort) limits prioritization gains. Neither cutoff met its nominal target on the frozen test; queue share is not measured labor savings. The random-order comparator is analytical, not a separate tuned threshold.

**[Frozen test metrics](research/experiment-001/metrics.json)** · [Calibration analysis](research/experiment-004/findings.md)

**Separate literature-screening study (1,120 citations; 442 held-out).** Using the published Cohen et al. abstract-inclusion labels, the study compares TF-IDF with frozen BiomedBERT (formerly PubMedBERT) embeddings plus logistic regression.

| Model | AUROC | Recall at 95% nominal cutoff | Queue prioritized |
|---|---:|---:|---:|
| TF-IDF logistic | 0.7529 | 97.30% | 87.78% |
| BiomedBERT + logistic | 0.7596 | 92.57% | 83.71% |

The transformer marginally improved AUROC but missed both recall targets. This is a distinct retrospective screening endpoint, **not external validation of BioDEX seriousness**. [Comparison, error analysis and workload scenarios](research/experiment-015/findings.md).

> **Research only.** Historical linked-report seriousness is not clinical severity, drug causality or a validated screening endpoint. Duplicate screening is incomplete and report information may lag publication. All articles require qualified human review; independent external validation, prospective utility and safe exclusion have not been demonstrated.

## Dashboard

[![SafetyLens dashboard preview](docs/dashboard-preview.png)](docs/dashboard-demo.mp4)

The [captioned MP4](docs/dashboard-demo.mp4) shows the original BioDEX evidence, calibration, cohort characteristics and integrity controls. The separate screening study is documented in its results rather than the recording.

**Stack:** Python, pandas, scikit-learn, PyTorch, Transformers, SQLite, DuckDB, Parquet, FastAPI, JavaScript, pytest and Playwright.

**Verification:** [automated software and archive-integrity checks](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml), including the screening study tests and Chromium smoke check.

### Dashboard reliability

The [Docker and Prometheus drill](ops/README.md) distinguishes an unreachable API from a running service that cannot load its evidence. It verifies alert firing and recovery for both cases. A separate [Azure Blob Storage SDK check](ops/azure/README.md) exercises conditional updates in Azurite and an optional live read of public Microsoft metadata. All research outputs stay local.

## Reproducibility and supporting research

- [Original benchmark and data audit](research/experiment-001/README.md): pinned source revision and seven source-file hashes.
- [Local dashboard instructions](dashboard/README.md): run the read-only application without downloading the research corpus or training a model.
- [SQL reconciliation](warehouse/README.md): independent label and count verification.
- [Literature-screening comparison instructions](research/experiment-015/README.md): pinned source and transformer checkpoint.
- [Research record](docs/research-record.md) and [scope and European regulatory relevance](docs/research-scope.md).

## What would change the conclusion?

A verified, time-appropriate cohort with lower real-world prevalence and locked evaluation criteria could establish whether ranking improves prioritization at the required recall. The 1,238 provisional FDA candidates were not independently validated or scored; no prospective workload benefit has been demonstrated.

## Data and licensing

Sources: [BioDEX raw](https://huggingface.co/datasets/BioDEX/raw_dataset), with MEDLINE, FDA FAERS and PubMed Central provenance; [Cohen et al. review screening labels](https://dmice.ohsu.edu/cohenaa/systematic-drug-class-review-data.html). Code is provided for review and reproducibility. A reuse license is intentionally deferred pending review of code rights and the separate upstream BioDEX data terms. This is a data-governance decision, not a restriction on inspection. Raw publications, individual report records, identifiers and learned weights must not be redistributed. See [data usage and source terms](DATA_USAGE.md).

AI tools assisted with research planning, implementation, analysis summaries and documentation. Courtesy of the U.S. National Library of Medicine; no endorsement is implied and the historical resource does not reflect its most current or accurate data.

D'Oosterlinck et al. (2023). *BioDEX: Large-Scale Biomedical Adverse Drug Event Extraction for Real-World Pharmacovigilance*. Findings of EMNLP. [Paper](https://aclanthology.org/2023.findings-emnlp.896/).
