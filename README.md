# SafetyLens

**Retrospective machine learning for pharmacovigilance literature prioritization**

[![Integrated software checks](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml/badge.svg?branch=main)](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml)

Can a lightweight text classifier surface publications linked to serious historical drug-safety reports earlier in a human review queue?

**Data:** 65,648 BioDEX publications and 256,240 historical safety-report links. **Method:** TF-IDF logistic regression, five-fold grouped cross-validation and a later publication-year test cohort (19,377 publications, 2020–2022).

**Core research scope:** [Experiment 001](research/experiment-001/README.md) provides the frozen retrospective benchmark; [Experiment 004](research/experiment-004/findings.md) explores probability calibration and conditional uncertainty on development data. Source audits, the SQL warehouse and dashboard support reproducibility; later FDA studies are feasibility extensions, not external model validation.

**Finding:** the original frozen test achieved 0.7565 ROC-AUC and 0.9719 average precision (prevalence-only baseline: 0.9300). High serious-linked prevalence (94.46% of the full cohort) substantially limits queue prioritization gains.

| Validation-selected recall target | Test recall | Test queue prioritized | Random-order expected recall at equal queue share |
|---|---:|---:|---:|
| 95% | 94.92% | 93.39% | 93.39% |
| 99% | 98.89% | 98.23% | 98.23% |

Neither cutoff met its nominal target on the original test. The queue shares are fractions of articles prioritized, **not measured labor savings**. The random-order comparator is analytical, not a separate tuned threshold.

> **Research only.** Historical linked-report seriousness is not drug causality, clinical severity or a validated clinical screening endpoint. All articles require qualified human review. External validation, prospective utility and safe article exclusion have not been demonstrated.

**[Watch the 62-second dashboard demo (MP4)](docs/dashboard-demo.mp4)** · [Original frozen results](research/experiment-001/metrics.json) · [Calibration and uncertainty](research/experiment-004/findings.md) · [Research report](research/experiment-008/manuscript.md) · [Reproducibility](#reproducibility)

**Software verification:** [49 tests passed, Chromium smoke check, figure checks and pinned dependency checks](https://github.com/SundusA0/safetylens/actions/runs/49692069308) on 15 December 2026 (one deprecation warning). The optional BigQuery environment was outside the advisory scan.

---

## Dashboard demonstration

[![SafetyLens dashboard preview](docs/dashboard-preview.png)](docs/dashboard-demo.mp4)

The captioned recording shows the running local API and archived aggregate evidence: the cohort, frozen test, exploratory calibration and integrity controls. It includes no individual data or new model evaluation.

## Architecture

```mermaid
flowchart TD
    A["BioDEX raw source • 7 verified hashes"] --> B["Python ingestion • SQLite"]
    B --> C["Article labels • duplicate groups"]
    C --> D["TF-IDF • grouped CV • temporal evaluation"]
    C --> E["DuckDB • Parquet • SQL reconciliation"]
    D --> F["Archived aggregate JSON"]
    E --> F
    F --> G["FastAPI • evidence API"]
    G --> H["Interactive dashboard • report exports"]
    E -. "Optional aggregate export; not executed" .-> I["BigQuery"]
```

**Stack:** Python, pandas, NumPy, scikit-learn, SQLite, DuckDB, Parquet, FastAPI, JavaScript, pytest, Playwright and GitHub Actions. BigQuery export is implemented but not authenticated or executed.

![Original test recall and queue share](research/figures/figure-02-frozen-test.svg)

## Research findings and limitations

The article-level label is positive when any latest linked report is serious; negative requires every latest linked report to be explicitly non-serious. Unknown is not negative. Features use only title and abstract.

- A source-integrity audit identified three exact-abstract groups and nine heuristic near-duplicate pairs crossing periods. Later development experiments use stricter grouping. The original test remains frozen; duplicate screening is incomplete.
- Report information may lag publication, so the publication-year split is retrospective rather than a prospective availability simulation.
- In exploratory 2019 development evaluation, calibrated ordinary logistic regression reached 0.8151 AUROC; paired group-bootstrap intervals did not establish a benefit from class weighting. The original test and exploratory results are distinct. Bootstrap intervals condition on fitted models and cutoffs; they are not original-test intervals or estimates of future shift.
- Two comparison runs produced small numerical differences with unresolved cause.

[Development comparison](research/experiment-003/findings.md) · [Calibration and uncertainty](research/experiment-004/findings.md) · [Research figures](research/figures/README.md)

### What would change the conclusion?

An independently verified, time-appropriate evaluation cohort and a locked prospective review protocol would be necessary to assess whether prioritization improves a real review workflow. The FDA Q2 2024 feasibility pipeline processed 397,119 report records and retained 1,238 provisional publication candidates after specified overlap screens (1,087 serious-linked, 151 non-serious-linked). These labels and citation matches are not independently verified; no model was scored on them. Human citation review, observation-window and version reconciliation, governance review and evaluation criteria must precede any external scoring. See the [handover](docs/research-handover.md) and [blinded review protocol](research/experiment-014/README.md).

## Reproducibility

BioDEX raw is pinned to the dataset revision and seven file SHA-256 hashes in the [original audit](research/experiment-001/audit.json). The [original benchmark protocol](research/experiment-001/README.md) documents the archived run. Independent DuckDB label reconstruction, row reconciliation and Parquet count round trips were verified locally; see [warehouse instructions](warehouse/README.md).

### Run the evidence dashboard locally

From a fresh clone, create and activate a Python 3.11 virtual environment, then install the tested dashboard dependencies and launch:

```bash
python -m pip install -r dashboard/requirements-tested.txt && python -m uvicorn dashboard.api:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. No raw dataset download, model training or cloud account is required. The read-only application serves archived aggregate evidence; it accepts no patient records or individual prediction requests.

### Software verification (does not download research data or fit a model)

With Python 3.11 and Node.js, from the repository root:

```bash
python -m pip install -r requirements-calibration.txt -r warehouse/requirements.txt -r dashboard/requirements-tested.txt
python -m pip check && python tools/check_release.py && python -m pytest -q && node tools/build_figures.cjs --check
```

For the browser check, install Chromium with Playwright and run `python -m dashboard.browser_check`. See the [integrated workflow](.github/workflows/release-check.yml) for the complete pinned CI checks.

To reproduce the original dataset audit, use the recorded revision and run `python safetylens.py --audit-only` after installing the model requirements. The full source requires internet access and disk space (approximately 305 MB compressed plus working files). Do not repeatedly score the frozen test for model selection.

## Research record

**Core evidence:** [Frozen benchmark (001)](research/experiment-001/README.md) and [exploratory calibration and uncertainty (004)](research/experiment-004/findings.md).

**Supporting evidence:** [Data integrity audit (002)](research/experiment-002/findings.md), [development model comparison (003)](research/experiment-003/findings.md), [SQL reconciliation (006)](research/experiment-006/README.md) and [dashboard/API (007)](dashboard/README.md).

<details>
<summary>Full research history, further feasibility experiments and safeguards</summary>

| Stage | Evidence | Status |
|---|---|---|
| 001 · Original benchmark | [Protocol and results](research/experiment-001/README.md) | Verified; frozen |
| 002 · Data integrity and timing | [Audit findings](research/experiment-002/findings.md) | Verified |
| 003 · Comparative modelling | [Findings](research/experiment-003/findings.md) | Exploratory; small repeat differences |
| 004 · Calibration and uncertainty | [Findings](research/experiment-004/findings.md) | Exploratory |
| 005 · External evidence | [Eligibility criteria](research/experiment-005/README.md) | Independent data not verified |
| 006 · SQL warehouse | [Verification](research/experiment-006/README.md) | Local reconciliation passed |
| 007 · Dashboard/API | [Application guide](dashboard/README.md) | API and Chromium tests passed |
| 008 · Research report | [Manuscript](research/experiment-008/manuscript.md) | Unpublished draft |
| 009 · FDA temporal pilot | [Protocol](research/experiment-009/README.md) | 79 unique explicit PMID candidates |
| 010 · Citation identifier feasibility | [Protocol](research/experiment-010/README.md) | 2,620 DOI candidates |
| 011 · Exact DOI resolution pilot | [Protocol](research/experiment-011/README.md) | 129/200 exact matches |
| 012 · Full DOI and overlap audit | [Protocol](research/experiment-012/README.md) | 1,238 candidates pass specified screens |
| 013 · Provisional case-version labels | [Protocol](research/experiment-013/README.md) | 1,087 positive / 151 negative; no external scoring |
| 014 · Blinded citation review | [Protocol](research/experiment-014/README.md) | Human review pending; local-only tool |
| Release safeguards | [Review](research/release-review.md) | Rights and release review pending |

</details>

## Data provenance and responsible use

Source: [BioDEX raw](https://huggingface.co/datasets/BioDEX/raw_dataset), with mixed upstream MEDLINE, FDA FAERS and PubMed Central provenance. Upstream licensing and terms vary; see [data usage and source terms](DATA_USAGE.md). Do not redistribute raw publications, report records, identifiers or learned weights.

The repository is publicly viewable for technical inspection. A source-code reuse license has intentionally not yet been selected while code licensing and the separate upstream data terms are reviewed. Repository visibility does not establish clearance for redistribution, commercial use or clinical deployment. See the [release review](research/release-review.md), [supplemental log review](docs/release-log-review.md) and [security boundaries](SECURITY.md) for the associated safeguards.

AI tools assisted with research planning, implementation, analysis summaries and manuscript drafting. No affiliation with Klick, regulators or the BioDEX authors is implied. Courtesy of the U.S. National Library of Medicine; no endorsement is implied and the historical resource does not reflect its most current or accurate data.

D'Oosterlinck et al. (2023). *BioDEX: Large-Scale Biomedical Adverse Drug Event Extraction for Real-World Pharmacovigilance*. Findings of EMNLP. [Paper](https://aclanthology.org/2023.findings-emnlp.896/).
