SELECT period, COUNT(*) AS articles,
 COUNT(*) FILTER (WHERE label=1) AS positive,
 COUNT(*) FILTER (WHERE label=0) AS negative,
 COUNT(*) FILTER (WHERE label IS NULL) AS unknown,
 CAST(SUM(n_reports) AS BIGINT) AS latest_links
FROM cohort GROUP BY period ORDER BY period
