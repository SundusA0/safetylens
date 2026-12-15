# Experiment 006 — verified warehouse results

Implementation commit `58a5a76bb86df47de98bb67ef5f7261ba8ed661c`; [successful workflow](https://github.com/SundusA0/safetylens/actions/runs/49625666947). All 23 software tests passed. [Aggregate audit](warehouse_audit.json) is copied from the real workflow log.

DuckDB 2.0.1 independently reconstructed labels for 65,648 publications and 256,240 normalized report links. All seven source hashes verified. Row-level reconciliation against SQLite and independent archived year/multiplicity counts passed. Three local Parquet files passed count round-trip checks (not a full byte-for-byte equivalence proof).

Earlier warehouse runs failed on DuckDB 2 relation/cursor API changes; the final patch exhausts count results and pins the version. No research outcomes changed. BigQuery adapter remains unexecuted; no cloud credentials or billing project were used. No individual records or model weights archived. External validation still blocked.
