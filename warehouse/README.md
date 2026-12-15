# Experiment 006 — reproducible analytics warehouse

Purpose: verify that the historical cohort and report-label aggregations are reproducible across SQL engines, independently of model scores. No new model fitting, test scoring or clinical claims.

## Local warehouse (real source data)
Run:
```bash
python -m pip install -r requirements-calibration.txt -r warehouse/requirements.txt
python -m pytest -q
python -m warehouse.build
```
Seven source SHA-256s must match Experiment 001. The original SQLite ingestion is reused to normalize inputs; DuckDB independently reconstructs article-level labels from latest reports using a window function, joins, CTEs and grouped aggregation. Compare row-level results locally against SQLite, then reconcile period counts and per-year/multiplicity distributions with the independently parsed Experiment 002 audit. Any mismatch stops the run. Local warehouse Parquet contains article/report identifiers and labels but no abstract text, patient details or report narratives. It is stored under ignored results/warehouse/ and is never uploaded to GitHub artifacts. This is not a de-identification claim.

The only shareable output is a three-row period aggregate (training, validation, original test) containing counts of articles, positive/negative/unknown labels and latest linked reports. This is descriptive source-cohort reporting, not new model evaluation. The workflow uploads only aggregate CSV and JSON with provenance and reconciliation results. Do not upload row-level data.

## Optional actual BigQuery run
After successful local reconciliation, install google-cloud-bigquery in your local environment, configure Application Default Credentials using your own authorized Google Cloud project, and create a dedicated empty dataset with a location you choose. Review data license, permissions and potential charges first. See https://cloud.google.com/docs/authentication/provide-credentials-adc and https://cloud.google.com/bigquery/docs/loading-data-cloud-storage-csv.

```bash
python -m pip install -r warehouse/requirements-cloud.txt
python -m warehouse.bigquery_export --project YOUR_PROJECT --dataset YOUR_DATASET --location YOUR_LOCATION
```
Without --execute this only validates the local export and prints the intended operation. With explicit --execute, the adapter creates a new uniquely named table using WRITE_EMPTY, with a 24-hour expiration; loads exactly three aggregate rows; dry-runs the window query and caps bytes billed; verifies returned aggregate counts against the local CSV. It refuses a pre-existing table, does not alter datasets or IAM, and never transmits row-level data. The table may persist for up to 24 hours even if a later query fails. Query caps are not a guarantee of zero cost. Do not put credentials in GitHub.

Status: local real-data reconciliation passed; see [verified results](../research/experiment-006/README.md). Authenticated BigQuery execution remains pending. BigQuery exposure cannot be claimed as executed until a real cloud job is verified. External validation remains blocked. This engineering work does not change any original experiment.
