# SafetyLens

**Retrospective pharmacovigilance literature prioritization** · supervised machine learning · reproducible research

[Research manuscript](research/experiment-008/manuscript.md) · [Research dashboard](dashboard/README.md) · [Evidence and protocols](#research-record) · [Release review](research/release-review.md)

SafetyLens investigates whether lightweight supervised text classifiers can surface publications linked to serious historical drug-safety reports earlier in a review queue. It combines a real biomedical corpus, grouped temporal evaluation, an independent integrity audit, cross-engine SQL reconciliation, probability calibration and an interactive evidence application.

> **Research only.** All publications require qualified human review. This is not a clinical screening tool, a causal inference system or an autonomous article exclusion system. No independent external validation or measured labor savings. No affiliation with Klick, regulators or the BioDEX authors.

## Results at a glance

| Original retrospective benchmark | Result |
|---|---:|
| Publications processed | 65,648 |
| Historical safety report links | 256,240 |
| Original held-out publications (2020–2022) | 19,377 |
| Serious-linked prevalence, full cohort | 94.46% |
| Held-out ROC-AUC | 0.7565 |
| Held-out average precision | 0.9719 |
| Prevalence-only average precision | 0.9300 |

![Original frozen test recall and queue share](research/figures/figure-02-frozen-test.svg)

**Main finding:** the classifier discriminates above baseline, but high prevalence constrains review prioritization. The validation-selected 95% and 99% recall cutoffs achieved 94.92% and 98.89% recall on the original test, respectively. Neither met its target. Queue fractions were 93.39% and 98.23%; these are not measured time savings. The original test is frozen.

![Development model comparison](research/figures/figure-03-model-comparison.svg)

Later comparisons use development data only. The calibrated ordinary logistic model reached 0.8151 AUROC on the exploratory 2019 evaluation, not on a new held-out test. The paired uncertainty analysis does not establish a benefit from class weighting. See the [calibration figures](research/figures/figure-04-calibration.svg) and [cohort composition](research/figures/figure-01-cohort.svg).

## New FDA temporal-cohort feasibility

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

This new cohort is **provisional**, not independently verified or externally evaluated. The [blinded review protocol](research/experiment-014/README.md) and [research handover](docs/research-handover.md) describe the next gates. No model was scored on the new FDA candidates.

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

**Stack:** Python, pandas, NumPy, scikit-learn, SQLite, DuckDB, Parquet, FastAPI, JavaScript, pytest, Playwright and GitHub Actions. BigQuery integration is implemented but not authenticated or executed.

## Explore the application

No dataset download or cloud account is required to explore the archived research outputs. From the cloned repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r dashboard/requirements.txt
python -m uvicorn dashboard.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ for the application and http://127.0.0.1:8000/docs for the API reference. Features include annual cohort charts, model comparisons, calibration and recall selectors, reliability diagrams, conditional confidence intervals, provenance, Markdown reports and JSON export. The API accepts no patient data or individual prediction requests.

## Research record

| Stage | Evidence | Status |
|---|---|---|
| 001 · Original benchmark | [Protocol and results](research/experiment-001/README.md) | Verified; frozen |
| 002 · Data integrity and timing | [Audit findings](research/experiment-002/findings.md) | Verified |
| 003 · Comparative modelling | [Findings](research/experiment-003/findings.md) | Exploratory; small numerical repeat differences |
| 004 · Calibration and uncertainty | [Findings](research/experiment-004/findings.md) | Exploratory |
| 005 · External evidence | [Eligibility criteria](research/experiment-005/README.md) | Compatible independent data not verified |
| 006 · SQL warehouse | [Verification](research/experiment-006/README.md) | Local cross-engine reconciliation passed |
| 007 · Dashboard/API | [Application guide](dashboard/README.md) | API and Chromium tests passed |
| 008 · Research report | [Manuscript](research/experiment-008/manuscript.md) | Unpublished draft |
| 009 · Post-BioDEX temporal cohort feasibility | [Pilot protocol](research/experiment-009/README.md) | Verified: 79 unique explicit PMID candidates |
| 010 · Citation identifier feasibility | [Protocol](research/experiment-010/README.md) | Verified: 2,620 DOI candidates; 65 date-compatible PMID candidates with abstracts |
| 011 · Exact DOI resolution pilot | [Protocol](research/experiment-011/README.md) | Verified: 129/200 exact matches; 85 date-compatible with title and abstract |
| 012 · Full DOI and overlap audit | [Protocol](research/experiment-012/README.md) | Verified: 1,238 candidates pass specified overlap checks |
| 013 · Provisional case-version labels | [Protocol](research/experiment-013/README.md) | Verified: 1,087 positive / 151 negative provisional labels; no external validation |
| 014 · Blinded citation review | [Protocol](research/experiment-014/README.md) | Human review pending; local-only tool implemented |
| Release safeguards | [Audit](research/release-review.md) | Owner review pending |

## Data and reproducibility

The source is [BioDEX raw](https://huggingface.co/datasets/BioDEX/raw_dataset), pinned to the revision in [the original audit](research/experiment-001/audit.json). A positive article has at least one serious latest linked report; a negative article requires all latest linked reports to be explicitly non-serious. Unknown labels are not negatives. Features use title and abstract only, never report counts or dates. This endpoint is a historical report-set property rather than adjudicated drug causality or clinical severity.

The original benchmark uses grouped five-fold training CV and publication-year separation. The audit uncovered three exact-abstract groups and nine heuristic near-duplicate pairs crossing periods; subsequent exploratory models use stricter grouping. Report dates can lag publication; this design is retrospective, not a prospective simulation.

### Reproduce software checks and figures

Python 3.11 and Node.js recommended. From the repository root:

```bash
python -m pip install -r requirements-calibration.txt -r warehouse/requirements.txt -r dashboard/requirements-tested.txt
python tools/check_release.py
python -m pytest -q
node tools/build_figures.cjs --check
```

The [integrated release workflow](https://github.com/SundusA0/safetylens/actions/runs/49629271118) passed 27 tests, Chromium validation, dependency consistency and a known-vulnerability scan of the pinned environment on 15 December 2026. The optional BigQuery dependency is outside that scan. The [follow-up workflow](https://github.com/SundusA0/safetylens/actions/runs/49629991594) also passed figure reproducibility, SVG validation and browser checks.

### Reproduce research experiments

The [original protocol](research/experiment-001/README.md) and follow-up protocols record the actual runs. For the original frozen benchmark, install `requirements.txt`, run `python safetylens.py --audit-only` to audit the original source, or deliberately run `python safetylens.py` to fit and evaluate. The benchmark is manual-dispatch only in CI; do not use repeated test scoring for model selection. The full source requires internet access and disk space (approximately 305 MB compressed plus working files). For the local SQL warehouse follow [warehouse instructions](warehouse/README.md). No paid cloud service is needed.

## Responsible release

This repository remains private. No public license grant or clinical deployment is authorized. See [data usage](DATA_USAGE.md), [security](SECURITY.md), [release review](research/release-review.md), [supplemental log review](docs/release-log-review.md) and [manuscript evidence map](research/experiment-008/evidence-map.md). Do not redistribute raw articles, report records, identifiers or learned weights. Independent validation, prospective utility, code licensing and full historical log/privacy review remain open.

AI assistance was used in research planning, implementation, analysis summaries and manuscript drafting; the project owner must verify and take responsibility for disseminated work. Courtesy of the U.S. National Library of Medicine; no endorsement is implied and the historical resource does not reflect its most current or accurate data.

## Source citation

D’Oosterlinck et al. (2023). *BioDEX: Large-Scale Biomedical Adverse Drug Event Extraction for Real-World Pharmacovigilance*. Findings of EMNLP. https://aclanthology.org/2023.findings-emnlp.896/
