# Experiment 007 — research evidence dashboard and API

An interactive, local-first dashboard for the verified aggregate outputs of Experiments 001–004 and 006. No raw report records, patient data, live inference, clinical decision or article exclusion endpoints. No new model fitting. External validation remains blocked (Experiment 005).

## Run locally
From repository root, with Python 3.11:
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r dashboard/requirements-tested.txt && python -m uvicorn dashboard.api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/ ; API reference at /docs and JSON at /api/v1/evidence. The default bind is local; do not expose this research server as a clinical or public service. No cloud account required. No third-party frontend/CDN assets.

The API explicitly projects only selected aggregate fields from six archived JSON files. It checks cohort consistency and reports source hashes (computed on load, not independently signed manifests). Frontend offers year filtering, comparison table, model/recall-target selector, conditional confidence intervals, reliability diagram with bin-count table, data integrity warnings and provenance. Original frozen test and exploratory development metrics are separated. No adjustable prediction threshold or estimated time savings.

## Verification
`python -m pytest -q tests/test_dashboard.py`; `node --check dashboard/static/app.js`.
The dedicated CI workflow additionally runs a Chromium browser smoke test using Playwright against the local server; it checks both selectors, rendered values and absence of browser errors. The browser is only used for software verification, not clinical evidence.

Initial dashboard: [successful API and Chromium CI](https://github.com/SundusA0/safetylens/actions/runs/49626433475), three API tests passed; also confirmed running locally on macOS. UI refinement adds sidebar, annual cohort and comparison charts, downloadable Markdown and JSON reports, and favicon. Refined version passed [CI](https://github.com/SundusA0/safetylens/actions/runs/49627913880): four API tests, JavaScript syntax check and Chromium smoke test. The downloads contain only archived aggregate evidence and limitations, not new research or raw records.

For an integrated CI reproduction, `requirements-tested.txt` records the versions installed in the successful refined dashboard run (including the browser test dependency). Use the tested pinned list above for reproducibility; the smaller `requirements.txt` is a compatibility range for development.
