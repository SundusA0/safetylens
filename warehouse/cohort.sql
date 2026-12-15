-- DuckDB reconstruction from normalized local tables, independent of SQLite cohort query.
WITH ranked AS (
  SELECT pmid, report_id, version, serious,
         ROW_NUMBER() OVER (PARTITION BY pmid, report_id ORDER BY version DESC) AS rn
  FROM reports
), latest AS (
  SELECT pmid, COUNT(*) AS n_reports, COUNT(serious) AS n_known,
         COUNT(*) FILTER (WHERE serious = 1) AS n_serious
  FROM ranked WHERE rn = 1 GROUP BY pmid
)
SELECT a.pmid, a.year, l.n_reports, l.n_known, l.n_serious,
       CASE WHEN l.n_serious > 0 THEN 1
            WHEN l.n_known = l.n_reports THEN 0 ELSE NULL END AS label,
       CASE WHEN a.year <= 2017 THEN 'train'
            WHEN a.year <= 2019 THEN 'validation'
            WHEN a.year >= 2020 THEN 'test' ELSE 'unknown' END AS period
FROM articles a JOIN latest l ON a.pmid = l.pmid
