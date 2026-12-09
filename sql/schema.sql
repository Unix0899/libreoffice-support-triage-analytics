-- One row per user report (LibreOffice Bugzilla, public fields only)
CREATE TABLE fact_report (
    id                    INTEGER PRIMARY KEY,
    created_at            TEXT NOT NULL,
    created_month         TEXT NOT NULL,
    last_change_at        TEXT NOT NULL,
    component             TEXT NOT NULL,
    version               TEXT,
    version_family        TEXT,
    severity              TEXT NOT NULL,
    request_type          TEXT NOT NULL CHECK (request_type IN ('Incident','Enhancement')),
    priority              TEXT,
    status                TEXT NOT NULL,
    resolution            TEXT,
    outcome               TEXT NOT NULL,
    is_open               INTEGER NOT NULL CHECK (is_open IN (0,1)),
    first_line_resolvable INTEGER NOT NULL CHECK (first_line_resolvable IN (0,1)),
    is_confirmed          INTEGER NOT NULL CHECK (is_confirmed IN (0,1)),
    is_regression         INTEGER NOT NULL CHECK (is_regression IN (0,1)),
    os                    TEXT NOT NULL,
    dupe_of               INTEGER,
    age_days              REAL NOT NULL,
    days_to_last_change   REAL NOT NULL CHECK (days_to_last_change >= 0),
    summary               TEXT,
    CHECK ((resolution = 'DUPLICATE') = (dupe_of IS NOT NULL))
);
CREATE TABLE report_keyword (
    report_id INTEGER NOT NULL REFERENCES fact_report(id),
    keyword   TEXT NOT NULL
);
CREATE INDEX ix_report_component ON fact_report(component);
CREATE INDEX ix_report_status ON fact_report(status);
