"""Clean the raw LibreOffice Bugzilla export and build the SQLite model.

Input : data/raw/*.json  (one file per creation month, public fields only)
Output: data/clean/reports.csv, data/support_triage.sqlite
Snapshot date: the day the data was collected (status 'as of' that day).
"""
import glob, json, sqlite3, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SNAPSHOT = pd.Timestamp("2026-12-02", tz="UTC")

OPEN = {"UNCONFIRMED", "NEW", "NEEDINFO", "ASSIGNED", "REOPENED"}
# How a closed report ended, grouped the way a support team reads it
OUTCOME = {
    "FIXED": "Fixed",
    "DUPLICATE": "Duplicate",
    "WORKSFORME": "Not a defect",
    "NOTABUG": "Not a defect",
    "INVALID": "Not a defect",
    "INSUFFICIENTDATA": "Insufficient information",
    "NOTOURBUG": "Outside scope",
    "MOVED": "Outside scope",
    "WONTFIX": "Declined",
}
# Outcomes that never needed a code change: candidates for first-line handling
FIRST_LINE = {"Duplicate", "Not a defect", "Insufficient information", "Outside scope"}


def load_raw():
    rows = []
    for f in sorted(glob.glob(str(ROOT / "data/raw/*.json"))):
        rows += json.load(open(f, encoding="utf-8"))
    return pd.DataFrame(rows)


def clean(df):
    log = {"raw_rows": len(df)}
    df = df.drop_duplicates("id")
    log["after_dedup"] = len(df)
    # account / data deletion requests are not product reports
    df = df[df.component != "deletionRequest"].copy()
    log["after_scope"] = len(df)

    df["created_at"] = pd.to_datetime(df.creation_time, utc=True)
    df["last_change_at"] = pd.to_datetime(df.last_change_time, utc=True)
    df["created_month"] = df.created_at.dt.strftime("%Y-%m")
    df["is_open"] = df.status.isin(OPEN)
    df["request_type"] = df.severity.map(lambda s: "Enhancement" if s == "enhancement" else "Incident")
    df["outcome"] = df.resolution.map(OUTCOME).where(~df.is_open, "Open")
    df["first_line_resolvable"] = df.outcome.isin(FIRST_LINE)
    df["is_regression"] = df.keywords.map(lambda k: "regression" in k)
    df["age_days"] = ((SNAPSHOT - df.created_at).dt.total_seconds() / 86400).round(1)
    # days until the last recorded change: an upper bound of the time to close
    df["days_to_last_change"] = ((df.last_change_at - df.created_at).dt.total_seconds() / 86400).round(1)
    df["os"] = df.op_sys.replace({"Windows (All)": "Windows", "Linux (All)": "Linux", "macOS (All)": "macOS",
                                  "All": "All / not specified"})
    df.loc[~df.os.isin(["Windows", "Linux", "macOS", "All / not specified"]), "os"] = "Other"
    df["version_family"] = df.version.str.extract(r"^(\d+\.\d+)")[0].fillna("unspecified")
    df["summary"] = df.summary.str.strip()
    df["dupe_of"] = df.dupe_of.astype("Int64")

    # quality checks: stop if something is wrong
    assert df.id.is_unique
    assert df.status.notna().all() and df.component.notna().all()
    assert (df.days_to_last_change >= 0).all()
    assert ((df.resolution == "") == df.is_open).all(), "open reports must have no resolution"
    assert ((df.resolution == "DUPLICATE") == df.dupe_of.notna()).all()
    log["clean_rows"] = len(df)
    return df, log


def build_sqlite(df):
    db = ROOT / "data/support_triage.sqlite"
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    cols = ["id", "created_at", "created_month", "last_change_at", "component", "version", "version_family",
            "severity", "request_type", "priority", "status", "resolution", "outcome", "is_open",
            "first_line_resolvable", "is_confirmed", "is_regression", "os", "dupe_of", "age_days",
            "days_to_last_change", "summary"]
    out = df[cols].copy()
    for c in ["created_at", "last_change_at"]:
        out[c] = out[c].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    for c in ["is_open", "first_line_resolvable", "is_confirmed", "is_regression"]:
        out[c] = out[c].astype(int)
    con.executescript(open(ROOT / "sql/schema.sql").read())
    out.to_sql("fact_report", con, if_exists="append", index=False)
    kw = df[["id", "keywords"]].explode("keywords").dropna()
    kw.columns = ["report_id", "keyword"]
    kw.to_sql("report_keyword", con, if_exists="append", index=False)
    # titles of the original reports that attract the most duplicates (fetched once, public fields)
    kp = pd.read_json(ROOT / "data/known_problems.json").rename(columns={"id": "original_id"})
    kp.to_sql("dim_known_problem", con, index=False)
    con.executescript(open(ROOT / "sql/views.sql").read())
    con.commit()
    return con, out


if __name__ == "__main__":
    df, log = clean(load_raw())
    (ROOT / "data/clean").mkdir(exist_ok=True)
    con, out = build_sqlite(df)
    out.to_csv(ROOT / "data/clean/reports.csv", index=False)
    print(log)
