-- Keep latest version per article/report ID. Never interpret missing as non-serious.
WITH ranked AS (
 SELECT *, ROW_NUMBER() OVER(PARTITION BY pmid, report_id ORDER BY version DESC) AS rn FROM reports
), summary AS (
 SELECT pmid, COUNT(*) AS n_reports, COUNT(serious) AS n_known,
 SUM(CASE WHEN serious=1 THEN 1 ELSE 0 END) AS n_serious
 FROM ranked WHERE rn=1 GROUP BY pmid
)
SELECT a.*, s.n_reports, s.n_known, s.n_serious,
 CASE WHEN s.n_serious>0 THEN 1 WHEN s.n_known=s.n_reports THEN 0 ELSE NULL END AS label
FROM articles a JOIN summary s USING(pmid)
ORDER BY a.pmid;
