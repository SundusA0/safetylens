# Research record and reproducibility

This historical index preserves supporting research, implementation and feasibility notes. The portfolio overview is in the [main README](../README.md); the core results are the frozen Experiment 001 and exploratory Experiment 004, with a separate completed literature-screening study in Experiment 015.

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

![Original test recall and queue share](../research/figures/figure-02-frozen-test.svg)

## Research findings and limitations

The article-level label is positive when any latest linked report is serious; negative requires every latest linked report to be explicitly non-serious. Unknown is not negative. Features use only title and abstract.

- A source-integrity audit identified three exact-abstract groups and nine heuristic near-duplicate pairs crossing periods. Later development experiments use stricter grouping. The original test remains frozen; duplicate screening is incomplete.
- Report information may lag publication, so the publication-year split is retrospective rather than a prospective availability simulation.
- In exploratory 2019 development evaluation, calibrated ordinary logistic regression reached 0.8151 AUROC; paired group-bootstrap intervals did not establish a benefit from class weighting. The original test and exploratory results are distinct. Bootstrap intervals condition on fitted models and cutoffs; they are not original-test intervals or estimates of future shift.
- Two comparison runs produced small numerical differences with unresolved cause.

[Development comparison](../research/experiment-003/findings.md) · [Calibration and uncertainty](../research/experiment-004/findings.md) · [Research figures](../research/figures/README.md)

### What would change the conclusion?

An independently verified, time-appropriate evaluation cohort and a locked prospective review protocol would be necessary to assess whether prioritization improves a real review workflow. The FDA Q2 2024 feasibility pipeline processed 397,119 report records and retained 1,238 provisional publication candidates after specified overlap screens (1,087 serious-linked, 151 non-serious-linked). These labels and citation matches are not independently verified; no model was scored on them. External model scoring is outside the scope of this release. See the [handover](research-handover.md) for the historical feasibility record.

## Reproducibility

BioDEX raw is pinned to the dataset revision and seven file SHA-256 hashes in the [original audit](../research/experiment-001/audit.json). The [original benchmark protocol](../research/experiment-001/README.md) documents the archived run. Independent DuckDB label reconstruction, row reconciliation and Parquet count round trips were verified locally; see [warehouse instructions](../warehouse/README.md).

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

For the browser check, install Chromium with Playwright and run `python -m dashboard.browser_check`. See the [integrated workflow](../.github/workflows/release-check.yml) for the complete pinned CI checks.

**Clean-clone verification (15 Dec 2026):** a fresh GitHub clone with a newly created Python 3.12 environment and the three pinned requirements files passed 57 tests (one dependency deprecation warning), `pip check`, all 14 archive-integrity checks, four figure checks and the Chromium dashboard smoke check. The separate screening baseline reproduced its archived cohort, source hashes, discrimination and operating/error-slice metrics exactly. The BioDEX audit reproduced its entire archived JSON exactly. The transformer comparison remains the archived completed run. A repeat of the unchanged original benchmark fitting protocol on the exactly reproduced cohort completed in approximately 140 seconds (Python 3.12, scikit-learn 1.8.0, one BLAS/OpenMP thread per worker; two grid-search workers). The archived test AUROC/AP were 0.756531/0.971900; the fresh run produced 0.756650/0.971883. At the 95% nominal cutoff, recall was 94.906% versus 94.917% archived, with identical 93.394% queue share; at the 99% cutoff, recall remained 98.890% and queue share was 98.240% versus 98.230% archived. These small numeric differences do not change the finding that neither target was reached; their cause is unresolved and exact model-metric repeatability across environments is not claimed. The original results remain frozen.

After installing the pinned requirements above, reproduce the original dataset audit with one command:

```bash
python safetylens.py --audit-only --revision eedf5696a3f909f91f9fdb60e1b0e3343fce1b0b
```

Compare `results/audit.json` with the archived [audit](../research/experiment-001/audit.json), including all source hashes and split counts. The full source requires internet access and disk space (approximately 305 MB compressed plus working files).

The historical benchmark can be deliberately rerun with fixed random seed 42, pinned dependencies and the original source revision using the command below. This repeats the fixed protocol for verification, not model selection; never replace the archived metrics or tune on the held-out data.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python safetylens.py --revision eedf5696a3f909f91f9fdb60e1b0e3343fce1b0b
```

The [manual benchmark workflow](../.github/workflows/benchmark.yml) uses the same pinned environment; no corpus or model download runs in the ordinary software checks.

## Research record

**Core evidence:** [Frozen benchmark (001)](../research/experiment-001/README.md) and [exploratory calibration and uncertainty (004)](../research/experiment-004/findings.md).

**Separate screening evidence:** [Experiment 015](../research/experiment-015/findings.md) compares TF-IDF and BiomedBERT on separately annotated drug-class review screening labels; see [the study protocol](../research/experiment-015/README.md).

**Supporting evidence:** [Data integrity audit (002)](../research/experiment-002/findings.md), [development model comparison (003)](../research/experiment-003/findings.md), [SQL reconciliation (006)](../research/experiment-006/README.md) and [dashboard/API (007)](../dashboard/README.md).

| Stage | Evidence | Status |
|---|---|---|
| 001 · Original benchmark | [Protocol and results](../research/experiment-001/README.md) | Verified; frozen |
| 002 · Data integrity and timing | [Audit findings](../research/experiment-002/findings.md) | Verified |
| 003 · Comparative modelling | [Findings](../research/experiment-003/findings.md) | Exploratory; small repeat differences |
| 004 · Calibration and uncertainty | [Findings](../research/experiment-004/findings.md) | Exploratory |
| 005 · External evidence | [Eligibility criteria](../research/experiment-005/README.md) | Independent data not verified |
| 006 · SQL warehouse | [Verification](../research/experiment-006/README.md) | Local reconciliation passed |
| 007 · Dashboard/API | [Application guide](../dashboard/README.md) | API and Chromium tests passed |
| 008 · Research report | [Manuscript](../research/experiment-008/manuscript.md) | Unpublished draft |
| 009 · FDA temporal pilot | [Protocol](../research/experiment-009/README.md) | 79 unique explicit PMID candidates |
| 010 · Citation identifier feasibility | [Protocol](../research/experiment-010/README.md) | 2,620 DOI candidates |
| 011 · Exact DOI resolution pilot | [Protocol](../research/experiment-011/README.md) | 129/200 exact matches |
| 012 · Full DOI and overlap audit | [Protocol](../research/experiment-012/README.md) | 1,238 candidates pass specified screens |
| 013 · Provisional case-version labels | [Protocol](../research/experiment-013/README.md) | 1,087 positive / 151 negative; no external scoring |
| 014 · Citation review protocol | [Archived protocol](../research/experiment-014/README.md) | Historical design; not pursued |
| 015 · Separate literature-screening benchmark | [Findings and comparison](../research/experiment-015/findings.md) | Completed; distinct endpoint |
| Release safeguards | [Review](../research/release-review.md) | Rights and release review pending |


