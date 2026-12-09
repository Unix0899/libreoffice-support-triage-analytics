-- @name: q01_overview
-- How many reports, how many still open, how many incidents vs enhancement requests?
SELECT COUNT(*)                                          AS reports,
       SUM(is_open)                                      AS open_reports,
       ROUND(100.0 * SUM(is_open) / COUNT(*), 1)         AS open_pct,
       SUM(CASE WHEN request_type = 'Incident' THEN 1 ELSE 0 END)    AS incidents,
       SUM(CASE WHEN request_type = 'Enhancement' THEN 1 ELSE 0 END) AS enhancements,
       ROUND(1.0 * COUNT(*) / COUNT(DISTINCT created_month), 0)      AS reports_per_month
FROM fact_report;

-- @name: q02_monthly_volume
-- Monthly intake, with the share still open today
SELECT created_month,
       COUNT(*) AS reports,
       SUM(CASE WHEN request_type = 'Incident' THEN 1 ELSE 0 END) AS incidents,
       SUM(is_open) AS still_open
FROM fact_report
GROUP BY created_month
ORDER BY created_month;

-- @name: q03_status_mix
-- Where each report stands on the snapshot date
SELECT status, COUNT(*) AS reports,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM fact_report
GROUP BY status
ORDER BY reports DESC;

-- @name: q04_closed_outcomes
-- How closed reports ended: fixed, duplicate, not a defect, missing information...
SELECT outcome, COUNT(*) AS reports,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_closed
FROM vw_closed
GROUP BY outcome
ORDER BY reports DESC;

-- @name: q05_first_line_share
-- Share of closed reports that never needed a code change
SELECT SUM(first_line_resolvable)                         AS first_line_resolvable,
       COUNT(*)                                           AS closed_reports,
       ROUND(100.0 * SUM(first_line_resolvable) / COUNT(*), 1) AS pct
FROM vw_closed;

-- @name: q06_component_ranking
-- Components ranked by volume, with triage and outcome rates (components with 50+ reports)
SELECT component, reports, open_reports, unconfirmed, duplicates, fixed, regressions,
       ROUND(100.0 * unconfirmed / reports, 1) AS unconfirmed_pct,
       ROUND(100.0 * duplicates / NULLIF(reports - open_reports, 0), 1) AS duplicate_pct_of_closed,
       RANK() OVER (ORDER BY reports DESC) AS volume_rank
FROM vw_component_kpi
WHERE reports >= 50
ORDER BY reports DESC;

-- @name: q07_backlog_age
-- Open reports by status and age band on the snapshot date
SELECT status, age_band, COUNT(*) AS reports
FROM vw_open_backlog
GROUP BY status, age_band
ORDER BY status, MIN(age_days);

-- @name: q08_unconfirmed_over_90_days
-- Reports nobody has confirmed after three months, by component
SELECT component, COUNT(*) AS unconfirmed_over_90_days
FROM vw_open_backlog
WHERE status = 'UNCONFIRMED' AND age_days > 90
GROUP BY component
ORDER BY unconfirmed_over_90_days DESC
LIMIT 10;

-- @name: q09_top_duplicate_targets
-- Known problems that attract the most duplicate reports
SELECT dupe_of AS original_report, COUNT(*) AS duplicate_reports,
       GROUP_CONCAT(DISTINCT component) AS components
FROM fact_report
WHERE dupe_of IS NOT NULL
GROUP BY dupe_of
HAVING COUNT(*) >= 3
ORDER BY duplicate_reports DESC, original_report;

-- @name: q10_duplicate_concentration
-- How concentrated are duplicates on a few known problems?
WITH t AS (
    SELECT dupe_of, COUNT(*) AS n FROM fact_report WHERE dupe_of IS NOT NULL GROUP BY dupe_of
)
SELECT COUNT(*) AS distinct_originals,
       SUM(n) AS duplicate_reports,
       SUM(CASE WHEN n >= 3 THEN n ELSE 0 END) AS duplicates_on_originals_with_3plus,
       SUM(CASE WHEN n >= 3 THEN 1 ELSE 0 END) AS originals_with_3plus
FROM t;

-- @name: q11_os_mix
-- Operating system declared in the report, and how often it ends as a duplicate or missing information
SELECT os, COUNT(*) AS reports,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct,
       SUM(CASE WHEN outcome = 'Insufficient information' THEN 1 ELSE 0 END) AS insufficient_info,
       SUM(CASE WHEN status = 'NEEDINFO' THEN 1 ELSE 0 END) AS waiting_for_user
FROM fact_report
GROUP BY os
ORDER BY reports DESC;

-- @name: q12_regressions
-- Regressions: reports where something that worked before stopped working
SELECT component, COUNT(*) AS regressions,
       SUM(CASE WHEN outcome = 'Fixed' THEN 1 ELSE 0 END) AS fixed,
       SUM(is_open) AS still_open
FROM fact_report
WHERE is_regression = 1
GROUP BY component
HAVING COUNT(*) >= 10
ORDER BY regressions DESC;

-- @name: q13_fix_rate_regression_vs_other
-- Are regressions fixed more often than other incidents?
SELECT CASE WHEN is_regression = 1 THEN 'Regression' ELSE 'Other incident' END AS kind,
       COUNT(*) AS incidents,
       ROUND(100.0 * SUM(CASE WHEN outcome = 'Fixed' THEN 1 ELSE 0 END) / COUNT(*), 1) AS fixed_pct,
       ROUND(100.0 * SUM(is_open) / COUNT(*), 1) AS open_pct
FROM fact_report
WHERE request_type = 'Incident'
GROUP BY kind;

-- @name: q14_days_to_last_change_by_outcome
-- Upper bound of the time to close: days between creation and last change, median by outcome
WITH ranked AS (
    SELECT outcome, days_to_last_change,
           ROW_NUMBER() OVER (PARTITION BY outcome ORDER BY days_to_last_change) AS rn,
           COUNT(*) OVER (PARTITION BY outcome) AS n
    FROM vw_closed
)
SELECT outcome, n AS closed_reports,
       ROUND(AVG(days_to_last_change), 1) AS median_days_upper_bound
FROM ranked
WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
GROUP BY outcome, n
ORDER BY median_days_upper_bound;

-- @name: q15_needinfo_by_component
-- Reports waiting for the user to answer, by component
SELECT component, COUNT(*) AS waiting_for_user,
       ROUND(AVG(age_days), 0) AS avg_age_days
FROM vw_open_backlog
WHERE status = 'NEEDINFO'
GROUP BY component
ORDER BY waiting_for_user DESC
LIMIT 8;

-- @name: q16_month_over_month
-- Month-over-month change in intake
SELECT created_month, reports,
       LAG(reports) OVER (ORDER BY created_month) AS previous_month,
       ROUND(100.0 * (reports - LAG(reports) OVER (ORDER BY created_month))
             / LAG(reports) OVER (ORDER BY created_month), 1) AS mom_pct
FROM (SELECT created_month, COUNT(*) AS reports FROM fact_report GROUP BY created_month)
ORDER BY created_month;
