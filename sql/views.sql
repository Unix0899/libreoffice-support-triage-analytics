-- Closed reports only (status RESOLVED, VERIFIED or CLOSED)
CREATE VIEW vw_closed AS
SELECT * FROM fact_report WHERE is_open = 0;

-- Open reports with their age band on the snapshot date
CREATE VIEW vw_open_backlog AS
SELECT *,
       CASE WHEN age_days <= 30  THEN '0-30 days'
            WHEN age_days <= 90  THEN '31-90 days'
            WHEN age_days <= 180 THEN '91-180 days'
            ELSE 'over 180 days' END AS age_band
FROM fact_report WHERE is_open = 1;

-- One line per component: volume, triage and outcome indicators
CREATE VIEW vw_component_kpi AS
SELECT component,
       COUNT(*)                                             AS reports,
       SUM(is_open)                                         AS open_reports,
       SUM(CASE WHEN status = 'UNCONFIRMED' THEN 1 ELSE 0 END) AS unconfirmed,
       SUM(CASE WHEN status = 'NEEDINFO' THEN 1 ELSE 0 END)    AS waiting_for_user,
       SUM(CASE WHEN outcome = 'Duplicate' THEN 1 ELSE 0 END)  AS duplicates,
       SUM(CASE WHEN outcome = 'Fixed' THEN 1 ELSE 0 END)      AS fixed,
       SUM(first_line_resolvable)                           AS first_line_resolvable,
       SUM(is_regression)                                   AS regressions
FROM fact_report
GROUP BY component;
